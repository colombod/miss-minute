// Isolate SpeechGate under continuous acknowledged overlap. No provider.
import {SpeechGate} from '../backend/lib/vad.mjs'
import {policy} from '../backend/lib/voice-policy.mjs'
import {readFileSync} from 'node:fs'
const pcm=readFileSync(new URL('../.private/gate-c-voice/ask2.pcm',import.meta.url))
for(const mode of ['unpaired control','no local vote','held after one vote']){
  const gate=new SpeechGate(undefined,policy.duplexPreRoll)
  let firstRemote=null,firstOnset=null,firstAudio=null
  for(let i=0;i<180;i++){
    const frame=Buffer.alloc(960)
    if(i*960<pcm.length)pcm.copy(frame,0,i*960,(i+1)*960)
    const support=mode==='unpaired control'?undefined:mode==='held after one vote'&&i>=1&&i<=60
    const result=gate.push(frame,false,support,false)
    await gate.chain
    if(gate.failed)throw Error('Local inference failed')
    if(Number.isFinite(gate.remote))firstRemote??=20*(i+1)
    if(result.onset)firstOnset??=20*(i+1)
    if(result.pcm.some(Boolean))firstAudio??=20*(i+1)
  }
  console.log({mode,firstRemote,firstOnset,firstAudio})
}

// Run the actual conversation handler with a fake upstream, a continuous
// speaker and a virtual 20 ms clock. Feed the same clean input each time.
// No device VAD vote is asserted. The paired branches differ only in
// whether a speculative mute was triggered, as modeled by the C++ probe.
import {liveConversation} from '../backend/lib/live.mjs'
import {EventEmitter} from 'node:events'
import assert from 'node:assert/strict'
const clock=Date.now
try{
 for(const delay of [0,20])for(const mode of ['no local vote','one held vote','one fresh vote only']){
  let now=100000
  Date.now=()=>now
  const sockets=[],gate=new SpeechGate(undefined,policy.duplexPreRoll)
  let nonzero=0,frames=0,firstDecision=null,played=0
  function create(){
    const socket=new EventEmitter()
    Object.assign(socket,{socket:new EventEmitter(),close(){},send(e){
      if(e.type==='session.input_audio.append'){
        frames++
        if(Buffer.from(e.audio,'base64').some(Boolean))nonzero++
      }
    }})
    sockets.push(socket)
    return socket
  }
  const live=liveConversation({adaptive:true,duplex:true,lab:true,gate,create,
    box:{},send:async()=>({}),route:async()=>undefined,log:()=>{}})
  const emit=(type,delta)=>sockets[0].emit('event',{type:'session.'+type,delta})
  try{
    emit('started')
    emit('input_transcript.delta','start')
    for(let i=-12;i<160;i++){
      now+=20
      emit('output_audio.delta',Buffer.alloc(960,10).toString('base64'))
      const input=Buffer.alloc(961), j=i-delay
      if(j>=0&&j*960<pcm.length)for(let k=0;k<480&&j*960+2*k+1<pcm.length;k++)
        input.writeInt16LE(Math.round(pcm.readInt16LE(j*960+k*2)/policy.gain),1+2*k)
      const muted=mode!=='no local vote'&&i>=1&&i<=63
      const vote=muted&&(mode==='one held vote'?i<=60:i===1)
      const [flags]=live.step(input,undefined,played&&!muted?2:0,vote?10:8)
      played=flags&1
      await gate.chain
      assert.ok(!gate.failed)
      if(sockets.length>1){
        firstDecision=(i+1)*20
        sockets.at(-1).emit('event',{type:'session.started'})
        for(let n=0;n<20;n++){now+=20;live.step(Buffer.alloc(961),undefined,0,8)}
        break
      }
    }
    console.log(JSON.stringify({mode,speechAtMs:delay*20,firstDecision,frames,nonzero,sockets:sockets.length}))
  }finally{await live.close()}
 }
}finally{Date.now=clock}

// Counterexample search only. Test what a server-only onset would accept
// on older synthetic ESP-SR replays. The second pass applies the archived echo
// veto bit. Both omit the badge support requirement. This is not a proposed policy.
for(const veto of [false,true])for(const sample of ['echo','echo-room','echo-fan','noise','talk','talk-room','talk-fan']){
  const input=readFileSync(new URL('../.private/duplex-research/fd-'+sample+'.pcm',import.meta.url))
  const events=readFileSync(new URL('../.private/duplex-research/fd-'+sample+'.events',import.meta.url))
  assert.equal(events.length*960,input.length)
  const g=new SpeechGate(undefined,policy.duplexPreRoll)
  const onsets=[]
  for(let offset=0;offset+960<=input.length;offset+=960){
    const packet=Buffer.alloc(960)
    for(let k=0;k<960;k+=2)packet.writeInt16LE(Math.max(-32768,Math.min(32767,input.readInt16LE(offset+k)*policy.gain)),k)
    if(veto&&(events[offset/960]&4))packet.fill(0)
    const result=g.push(packet)
    await g.chain
    assert.ok(!g.failed)
    if(result.onset)onsets.push(offset/48+20)
  }
  console.log(JSON.stringify({sample,veto,unpairedOnsetsMs:onsets}))
}
