// Independent model of a proposed recognition lane. No socket or device.
// Keep the existing echo veto and current thresholds. The only change
// under examination is allowing an unpaired classifier to pass PCM.
import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
import {SpeechGate} from '../backend/lib/vad.mjs'
import {RenderReceipts,policy} from '../backend/lib/voice-policy.mjs'
import {convert} from '../backend/lib/ima.mjs'
import {unpack} from '../backend/lib/wire.mjs'
const read=name=>readFileSync(new URL('../.private/'+name,import.meta.url))
for(const age of [1,127,128,239,240,254,255]){
  const block=Buffer.alloc(244)
  block[0]=age
  const [{control}]=unpack(block,true,true,true)
  assert.equal(control,age===255?1:age*2)
}
for(const age of [239,254,255]){
  const r=new RenderReceipts()
  r.offer(3)
  for(let i=1;i<age;i++){r.observe(0);r.offer(2)}
  if(age<255)r.observe(age*2)
  assert.equal(r.delivered,age<255)
  console.log('receipt',age,age<255?'delivered':'expired, 255 reserved for stop')
}
let rejected=0
for(const sample of ['clean','echo','echo-room','echo-fan','noise','echo-late']){
  const clean=sample==='clean', base='duplex-research/fd-'+sample
  const pcm=read(clean?'gate-c-voice/ask2.pcm':base+'.pcm')
  const events=clean?null:read(base+'.events')
  if(events)assert.equal(events.length*960,pcm.length)
  const blocks=[]
  for(let i=0;i<Math.ceil(pcm.length/960)+policy.duplexPreRoll+3;i++){
    const raw=Buffer.alloc(961)
    raw[0]=12
    for(let k=0;k<480 && i*960+k*2+1<pcm.length;k++){
      const v=pcm.readInt16LE(i*960+k*2)
      raw.writeInt16LE(clean?Math.round(v/policy.gain):v,1+k*2)
    }
    const block=convert(raw,true)
    block[243]|=(8|((events?.[i]??0)&4))<<4
    blocks.push(block)
  }
  for(const paired of [true,false]){
    const g=new SpeechGate(undefined,policy.duplexPreRoll)
    let frames=0,passed=0,first=null
    for(let i=0;i<blocks.length;i+=3){
      for(const {pcm:audio,evidence} of unpack(Buffer.concat(blocks.slice(i,i+3)),true,true,true)){
        const amp=Buffer.alloc(960)
        if(!(evidence&4))for(let j=0;j<960;j+=2)
          amp.writeInt16LE(Math.max(-32768,Math.min(32767,audio.readInt16LE(j)*policy.gain)),j)
        const result=g.push(amp,false,paired?false:undefined,false)
        frames++
        if(result.onset)first??=frames*20
        if(result.pcm.some(Boolean))passed++
      }
      await g.chain
      assert.ok(!g.failed)
    }
    const ok=clean?passed>0:passed===0
    if(!ok)rejected++
    console.log(JSON.stringify({sample,paired,first,passed,ok}))
  }
}
console.log('failed recognition cases',rejected)
