import test from 'node:test'
import assert from 'node:assert/strict'
import {SpeechGate} from '../lib/vad.mjs'
const noisy=Buffer.from(Array.from({length:960},(_,i)=>(i*i)%253))
async function feed(gate,n){
  const events=[]
  for(let i=0;i<n;i++){
    events.push(gate.push(noisy))
    await gate.chain
  }
  assert.ok(!gate.failed)
  return events
}
test('isolated high scores never expose noise to Live',async()=>{
  let n=0
  const g=new SpeechGate(async()=>++n%3?.99:.84)
  for(const f of await feed(g,100)){
    assert.equal(f.onset,false)
    assert.ok(!f.pcm.some(Boolean))
  }
})
test('one onset, intact pre-roll and independent rearming after silence',async()=>{
  let score=.9
  const g=new SpeechGate(async()=>score)
  const events=await feed(g,30)
  assert.deepEqual(events.flatMap((f,i)=>f.onset?[i]:[]),[5])
  assert.equal(events[12].pcm,noisy)
  score=0
  assert.ok(!(await feed(g,65)).at(-1).pcm.some(Boolean))
  score=.95
  assert.equal((await feed(g,14)).filter(f=>f.onset).length,1)
})
test('tap invalidates pending inference and buffered microphone audio',async()=>{
  const g=new SpeechGate(async()=>1)
  await feed(g,4)
  g.push(noisy)
  g.reset()
  await g.chain
  assert.equal(g.push(noisy).onset,false)
  assert.equal(g.run,0)
})
test('packaged CPU model rejects silence',async()=>{
  const g=new SpeechGate()
  for(let i=0;i<30;i++){
    assert.equal(g.push(Buffer.alloc(960)).onset,false)
    await g.chain
    assert.ok(!g.failed)
  }
})
test('a ringing impact is vetoed even with high speech scores',async()=>{
  const g=new SpeechGate(async()=>.99)
  for(let i=0;i<20;i++){
    const pcm=Buffer.alloc(960)
    for(let k=0;k<480;k++){
      const t=(i*480+k)%9600
      pcm.writeInt16LE(26000*Math.exp(-t/1500)*Math.sin(.09*t),2*k)
    }
    const event=g.push(pcm)
    await g.chain
    assert.ok(!event.onset&&!event.pcm.some(Boolean))
  }
})
test('after a confirmed cut quiet correction syllables survive the speech threshold',async()=>{
  let score=.99
  const g=new SpeechGate(async()=>score)
  assert.ok((await feed(g,8)).some(x=>x.onset))
  score=0
  for(let i=0;i<36;i++){
    const f=g.push(noisy,true)
    await g.chain
    if(i>24){
      assert.equal(f.pcm,noisy)
      assert.equal(f.speaking,false)
    }
  }
})
test('release preserves only unsent confirmed audio and consumes it once',async()=>{
  const g=new SpeechGate(async()=>0)
  for(let i=0;i<15;i++){
    g.push(Buffer.alloc(960,i),i>=5)
    await g.chain
  }
  assert.deepEqual(g.release().map(b=>b[0]),[5,6,7,8,9,10,11,12,13,14])
  assert.deepEqual(g.release(),[])
  g.push(noisy,true)
  g.reset()
  assert.deepEqual(g.release(),[])
})
test('a recurrent speech score cannot trigger a cut on muted echo windows',async()=>{
  const gate=new SpeechGate(async()=>.99)
  // Two voiced 32 ms windows and a long run of hard echo suppression.
  for(let i=0;i<20;i++){
    const frame=i<3?noisy:Buffer.alloc(960)
    const result=gate.push(frame)
    await gate.chain
    assert.equal(result.onset,false)
  }
  assert.equal(gate.run,0)
  assert.ok((await feed(gate,12)).some(f=>f.onset))
})
test('muted correction requires continuous VAD, level, support and non-tonal samples',async()=>{
  const tone=Buffer.alloc(960)
  for(let i=0;i<480;i++)tone.writeInt16LE(Math.round(4000*Math.sin(i*.22)),2*i)
  for(const [sample,support,vad] of [[tone,true,true],[Buffer.alloc(960),true,true],[noisy,false,true],[noisy,true,false]]){
    const g=new SpeechGate(async()=>0,24)
    const vote=async(p=noisy,s=true,v=true)=>{
      const r=g.push(p,false,s,v)
      await g.chain
      return r.onset
    }
    for(let i=0;i<5;i++)assert.equal(await vote(),false)
    for(let i=0;i<10;i++)assert.equal(await vote(sample,support,vad),false)
    for(let i=0;i<5;i++)assert.equal(await vote(),false)
    assert.equal(await vote(),true)
    assert.equal(await vote(),false)
    assert.ok(g.release().length>=6)
    assert.equal(await vote(),false)
  }
})
