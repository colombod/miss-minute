// Run badge DSP captures through the actual IMA3 dispatch and live loop.
// Only the provider and authenticated store are simulated. No credentials.
import {readFileSync} from 'node:fs'
import {EventEmitter} from 'node:events'
import assert from 'node:assert/strict'
import {SpeechGate} from '../lib/vad.mjs'
import {policy} from '../lib/voice-policy.mjs'
import {liveConversation} from '../lib/live.mjs'
import {convert} from '../lib/ima.mjs'
import {unpack,downlink} from '../lib/wire.mjs'

const read=(name,ext)=>readFileSync(new URL('../../.private/duplex-research/fd-'+name+'.'+ext,import.meta.url))
const voice=Buffer.alloc(960,10).toString('base64')
const real=Date.now
let now=100000
Date.now=()=>now
async function scenario(name){
  const soak=name==='--echo-soak'||name==='--turn-soak'
  const cases=name==='--echo-soak'?Array(30).fill('echo'):
    name==='--turn-soak'?Array(2).fill(['talk','talk-soft','talk-room','talk-late','talk-fan']).flat():[name]
  const audio=Buffer.concat(cases.map(c=>read(c,'pcm')))
  const events=Buffer.concat(cases.map(c=>read(c,'events')))
  if(soak)assert.equal(events.length,500*cases.length)
  const expected=cases.flatMap((c,i)=>/talk|near/.test(c)?[10000*i+2000,10000*i+6400]:[])
  const cuts=[],soft=[],sockets=[]
  const create=()=>{
    const s=Object.assign(new EventEmitter(),{socket:new EventEmitter(),close(){},send(){}})
    s.delta=(kind,delta)=>s.emit('event',{type:'session.'+kind,delta})
    sockets.push(s)
    return s
  }
  const gate=new SpeechGate(undefined,policy.duplexPreRoll,process.env.TRIAL_SUSTAINED==="1")
  const diagnostics=Number(process.env.TRACE_ONSET_MS)
  if(Number.isFinite(diagnostics)){
    const predict=gate.classify
    const origin=now
    gate.classify=async(samples,state)=>{
      const result=await predict(samples,state)
      const elapsed=now-origin-diagnostics
      if(elapsed>=0&&elapsed<800)console.log(elapsed,result.toFixed(3),gate.tick,gate.local,gate.remote,gate.run)
      return result
    }
  }
  const live=liveConversation({adaptive:true,duplex:true,lab:true,create,gate,
    box:{},log:()=>{},send:async()=>({}),route:async()=>undefined})
  let last=-1000,age=0,voiced=0,run=0
  try{
    assert.equal(audio.length,events.length*960)
    for(let i=0;i<events.length;i+=3){
      const inputs=[]
      for(let j=0;j<3;j++){
        const k=i+j,e=events[k]??0
        if(e&2&&!(events[k-1]&2))soft.push((k+1)*20)
        const block=Buffer.alloc(961)
        audio.copy(block,1,960*k,960*(k+1))
        const b=convert(block,true)
        b[243]|=(8|(e&5)|(events[k-1]&2))<<4
        inputs.push(b)
      }
      const outputs=[]
      for(const {pcm,evidence} of unpack(Buffer.concat(inputs),true,true,true)){
        now+=20
        const k=i+outputs.length,ws=sockets.at(-1),elapsed=k-last
        if(k===0||elapsed===10)ws.delta('started')
        if(k===0||elapsed===130)ws.delta('input_transcript.delta','start another reply')
        if(elapsed>=130)ws.delta('output_audio.delta',voice)
        for(const old of sockets.slice(0,-1)){
          old.delta('output_audio.delta',voice)
          old.delta('input_transcript.delta','late')
        }
        const ctl=(evidence&2)?0:age*2
        const [flags,frame]=live.step(Buffer.concat([Buffer.of(ctl),pcm]),undefined,ctl,evidence)
        assert.equal(flags&4,0)
        if(elapsed<130)assert.equal(flags&1,0,'stale audio returned')
        if(flags&8){cuts.push(k*20);last=k}
        age=flags&1?1:0
        // The fake provider intentionally stays silent for 130 ticks after
        // each cut. Require active output at every scheduled interruption.
        run=age?run+1:0
        if(soak&&expected.includes(k*20))assert.ok(run>=10,'no overlap at '+k*20)
        voiced+=age
        outputs.push(convert(Buffer.concat([Buffer.of(flags),frame]),true))
      }
      assert.ok([3,246,489,732].includes(downlink(outputs,true).length))
      await live.classified()
    }
    const delay=expected.map(t=>cuts.find(x=>x>=t&&x<t+800)-t)
    const clean=cuts.length===expected.length&&delay.every(Number.isFinite)
    if(soak){
      console.log(name,JSON.stringify({delay,missed:expected.filter((_,i)=>!Number.isFinite(delay[i]))}))
      assert.equal(sockets.length,expected.length+1)
      assert.ok(voiced>=events.length-4-134*cuts.length)
      if(!expected.length)assert.equal(soft.length,0)
      console.log(name,{frames:events.length,voiced,cuts:cuts.length,clean})
    }else console.log(name,JSON.stringify({soft,cuts,delay,clean}))
    if(!clean)process.exitCode=1
  }finally{await live.close()}
}
try{for(const name of process.argv.slice(2))await scenario(name)}finally{Date.now=real}
