import {policy} from '../lib/voice-policy.mjs'
import {test} from 'node:test'
import assert from 'node:assert/strict'
import {EventEmitter} from 'node:events'
import {liveConversation} from '../lib/live.mjs'
import {SpeechGate} from '../lib/vad.mjs'

function harness(gate){
  const sockets=[]
  function create(){
    const s=Object.assign(new EventEmitter(),{socket:new EventEmitter(),close(){},sent:[],send(x){this.sent.push(x)}})
    s.emitDelta=(kind,delta)=>s.emit('event',{type:'session.'+kind,delta})
    s.voice=()=>s.emitDelta('output_audio.delta',Buffer.alloc(960*12,32).toString('base64'))
    s.start=()=>s.emitDelta('started')
    sockets.push(s)
    return s
  }
  const live=liveConversation({adaptive:true,duplex:true,gate,lab:true,create,
    send:async()=>({}),box:{},id:'test',log:()=>{}})
  const tick=(control=0,value=0)=>{
    const b=Buffer.alloc(961)
    b[0]=control&255
    for(let i=1;i<961;i+=2)b.writeInt16LE(i%10===1?value:-value,i)
    return live.step(b,undefined,control)[0]
  }
  sockets[0].start()
  return {sockets,live,tick}
}

test('retired speech cannot resume after delayed transcript or pause timeout',async()=>{
  let onset=false
  const {live,tick,sockets}=harness({reset(){},push:pcm=>({pcm,onset})})
  try{
    const old=sockets[0]
    old.emitDelta('input_transcript.delta','count to fifty')
    old.voice()
    assert.equal(tick(),3)
    onset=true
    assert.ok(tick(2,120)&8)
    onset=false
    old.emitDelta('input_transcript.delta','late')
    for(let i=0;i<160;i++)tick()
    old.voice()
    assert.equal(tick()&1,0,'old provider became audible')
    assert.equal(sockets.length,2)
  }finally{await live.close()}
})

test('two interruptions transfer each pre-roll once and allow the next question',async()=>{
  const gate=new SpeechGate(async()=>1)
  const {live,tick,sockets}=harness(gate)
  try{
    for(let turn=0;turn<2;turn++){
      const old=sockets[turn]
      old.emitDelta('input_transcript.delta',turn?'count again':'count to fifty')
      old.voice()
      assert.equal(tick(),3)
      const input=[]
      for(let j=1;j<=10;j++){
        input.push(j)
        const flags=tick(2,j)
        await live.classified()
        if(flags&8)break
      }
      assert.equal(sockets.length,turn+2)
      const next=sockets.at(-1)
      old.emitDelta('input_transcript.delta','delayed')
      old.voice()
      old.socket.emit('close')
      next.start()
      for(let i=0;i<30;i++){
        assert.equal(tick(i===0?20:0)&1,0)
        await new Promise(resolve=>setTimeout(resolve,10))
      }
      const values=next.sent.filter(x=>x.type==='session.input_audio.append')
        .map(x=>Buffer.from(x.audio,'base64').readInt16LE()).filter(Boolean)
      assert.deepEqual(values,input.map(x=>x*values[0]))
      assert.equal(gate.tick,0,'old receipt rearmed classifier')
    }
    const current=sockets.at(-1)
    current.emitDelta('input_transcript.delta','What is two plus two?')
    current.voice()
    assert.equal(tick(),3)
  }finally{await live.close()}
})

import {unpack} from '../lib/wire.mjs'
import {convert} from '../lib/ima.mjs'
test('feature metadata cannot change tap, age or a decoded sample',()=>{
  const input=Buffer.alloc(961,53)
  for(const control of [0,1,128,254,255])for(let flags=0;flags<16;flags++){
    input[0]=control
    const block=convert(input,true)
    const [old]=unpack(block,true,true)
    block[243]|=flags<<4
    const [actual]=unpack(block,true,true,true)
    assert.equal(actual.control,old.control)
    assert.equal(actual.evidence,flags)
    assert.deepEqual(actual.pcm,old.pcm)
  }
})

import {readFileSync} from 'node:fs'
test('Lean provider vectors agree with actual callbacks after repeated cuts',async()=>{
  const text=readFileSync(new URL('../../contracts/duplex-vectors.txt',import.meta.url),'utf8')
  for(const row of text.trim().split('\n')){
    const [tag,current,,allowed]=row.split(' ').map(Number)
    const {live,tick,sockets}=harness({reset(){},push:pcm=>({pcm,onset:true})})
    try{
      for(let k=0;k<current;k++){
        sockets[k].emitDelta('input_transcript.delta','play')
        sockets[k].voice()
        assert.equal(tick(),3)
        assert.ok(tick(2,7)&8)
        sockets[k+1].start()
      }
      // A future provider cannot have emitted a callback on this link.
      const source=sockets[tag]??new EventEmitter()
      source.emit('event',{type:'session.input_transcript.delta',delta:'new'})
      source.emit('event',{type:'session.output_audio.delta',delta:Buffer.alloc(3840,12).toString('base64')})
      assert.equal(tick()&1,allowed,row)
    }finally{await live.close()}
  }
})

import {duplexCheck} from '../lib/duplex-check.mjs'
test('isolated link check clocks a reply with no API credential',async t=>{
  let now=1000
  t.mock.method(Date,'now',()=>now)
  const agent=duplexCheck()
  await Promise.resolve()
  try{
    for(let i=0;i<20;i++){
      now+=20
      const flags=agent.step(Buffer.alloc(961))[0]
      if(i>=4)assert.equal(flags,3)
    }
  }finally{await agent.close()}
})

test('double-talk requires timely agreement in either order and rearms without an old vote',async()=>{
  const noisy=Buffer.from(Array.from({length:960},(_,i)=>(i*i)%253))
  for(const [remote,local,wanted] of [[1,-1,false],[0,2,false],[1,1,true],[1,9,true],[1,25,false]]){
    const g=new SpeechGate(async()=>remote,24)
    let cut=false
    for(let i=0;i<32;i++){
      const event=g.push(i<9?noisy:Buffer.alloc(960),false,i===local)
      await g.chain
      if(event.onset)cut=true
      if(!wanted)assert.ok(!event.pcm.some(Boolean))
    }
    assert.equal(cut,wanted)
    g.reset()
    for(let i=0;i<12;i++){
      assert.equal(g.push(noisy,false,false).onset,false)
      await g.chain
    }
    assert.deepEqual(g.release(),[])
  }
})

test('repeating a spent receipt cannot renew an expired echo tail',async()=>{
  let calls=0
  const {live,tick,sockets}=harness({reset(){},push(pcm){calls++;return {pcm}}})
  try{
    sockets[0].emitDelta('input_transcript.delta','start')
    sockets[0].voice()
    assert.equal(tick(),3)
    // All ages reference the first packet. Only the first is creditable.
    for(let i=1;i<=80;i++)tick(2*i)
    assert.equal(calls,30)
    assert.equal(sockets.length,1)
  }finally{await live.close()}
})

test('experimental sustained evidence requires pairing, local support and six clear windows',async()=>{
  for(const [enabled,support,windows,want] of [[false,true,9,false],[true,undefined,9,false],
      [true,false,9,false],[true,true,5,false],[true,true,6,true]]){
    let n=0
    const g=new SpeechGate(async()=>++n<=windows?.80:0,24,enabled)
    const input=Buffer.from(Array.from({length:960},(_,i)=>(i*i)%253))
    let triggered=false
    for(let i=0;i<20;i++){
      if(g.push(input,false,support).onset)triggered=true
      await g.chain
    }
    assert.equal(triggered,want)
  }
})

test('one missing playback receipt cannot turn VAD alone into an overlap vote',async()=>{
  const votes=[]
  const {live,sockets}=harness({reset(){},push(pcm,paused,vote){votes.push(vote);return {pcm}}})
  try{
    const ws=sockets[0]
    ws.emitDelta('input_transcript.delta','start')
    ws.voice()
    const step=(control,evidence=9)=>live.step(Buffer.alloc(961),undefined,control,evidence)[0]
    assert.equal(step(0),3)
    assert.equal(step(2),3)
    step(0)
    assert.equal(votes.at(-1),false)
    step(0,11)
    assert.equal(votes.at(-1),true)
  }finally{await live.close()}
})

test('after all playback receipts arrive the quiet tail accepts local VAD again',async()=>{
  const votes=[]
  const {live,sockets}=harness({reset(){},push(pcm,paused,vote){votes.push(vote);return {pcm}}})
  try{
    const ws=sockets[0]
    ws.emitDelta('input_transcript.delta','start')
    ws.voice()
    const step=control=>live.step(Buffer.alloc(961),undefined,control,9)[0]
    let previous=step(0)
    for(let i=0;i<13;i++)previous=step(previous&1?2:0)
    assert.equal(votes.at(-1),true)
  }finally{await live.close()}
})

test('replacement drains a delayed handshake in order under 60 ms badge batches',async t=>{
  let now=100000
  t.mock.method(Date,'now',()=>now)
  for(const delay of [42,60]){
    let onset=false
    // Include a full 1.2 s pre-roll, in addition to the onset block.
    const gate={reset(){},push:pcm=>({pcm,onset}),release:()=>Array.from({length:policy.duplexPreRoll},(_,j)=>{
      const pcm=Buffer.alloc(960)
      pcm.writeInt16LE((j+2)*policy.gain)
      return pcm
    })}
    const {live,tick,sockets}=harness(gate)
    try{
      sockets[0].emitDelta('input_transcript.delta','count')
      sockets[0].voice()
      assert.equal(tick(),3)
      onset=true
      assert.ok(tick(2,1)&8)
      onset=false
      const next=sockets[1]
      for(let j=1;j<=150;j++){
        if(j%3===1)now+=60
        if(j===delay+1){
          assert.equal(next.sent.length,0)
          next.start()
        }
        const sent=next.sent.length
        tick(0,j<100?j+61:0)
        assert.ok(next.sent.length-sent<=4)
        // The slow physical cut left 57 ticks between ready and scoring.
        if(j===delay+57)assert.ok(next.sent.length>=j+58,'more than one batch behind')
      }
      const frames=next.sent.filter(x=>x.type==='session.input_audio.append')
        .map(x=>Buffer.from(x.audio,'base64').readInt16LE())
      const values=frames.filter(Boolean)
      assert.equal(values.length,160,'question tail still queued at three seconds')
      assert.deepEqual(values,Array.from({length:160},(_,j)=>(j+1)*values[0]))
      assert.ok(frames.length>=210,'post-question silence was delayed')
    }finally{await live.close()}
  }
})

test('late local agreement keeps the first syllable in the real duplex gate',async()=>{
  const gate=new SpeechGate(async()=>1,policy.duplexPreRoll)
  const pcm=Buffer.alloc(960)
  let result
  for(let i=1;i<=55;i++){
    const block=Buffer.from(pcm)
    block.writeInt16LE(1000+i)
    result=gate.push(block,false,i===55)
    await gate.chain
    if(i<55)assert.equal(result.onset,false)
  }
  assert.equal(result.onset,true)
  const passed=[result.pcm,...gate.release()].map(x=>x.readInt16LE()).filter(Boolean)
  assert.deepEqual(passed,Array.from({length:55},(_,i)=>1001+i))
  assert.deepEqual(gate.release(),[])
})

test('a tap during handoff discards the queued question and rejects the late socket',async()=>{
  let onset=false
  const {live,tick,sockets}=harness({reset(){},push:pcm=>({pcm,onset})})
  try{
    sockets[0].emitDelta('input_transcript.delta','count')
    sockets[0].voice()
    assert.equal(tick(),3)
    onset=true
    assert.ok(tick(2,17)&8)
    onset=false
    for(let i=0;i<42;i++)tick(0,18)
    assert.equal(tick(1),0)
    const abandoned=sockets[1],current=sockets[2]
    abandoned.start()
    abandoned.emitDelta('input_transcript.delta','delayed')
    abandoned.voice()
    current.start()
    assert.equal(tick(0,19),2)
    assert.equal(abandoned.sent.length,0)
    const audio=current.sent.filter(x=>x.type==='session.input_audio.append')
    assert.deepEqual(audio.map(x=>Buffer.from(x.audio,'base64').readInt16LE()),[19*policy.gain])
  }finally{await live.close()}
})

test('offline fixture waits 120 badge ticks after a cut despite burst delivery',async t=>{
  let now=1000
  t.mock.method(Date,'now',()=>now)
  const agent=duplexCheck()
  await Promise.resolve()
  try{
    const input=Buffer.alloc(961)
    input[0]=1
    agent.step(input)
    await Promise.resolve()
    input[0]=0
    for(let i=1;i<=128;i++){
      now+=20
      const flags=agent.step(input)[0]
      if(i<=120)assert.equal(flags&1,0)
      if(i>=125)assert.equal(flags&1,1)
    }
  }finally{await agent.close()}
})
