import {test} from 'node:test'
import assert from 'node:assert/strict'
import {speechGate} from './speech.mjs'
import {readFileSync,existsSync} from 'node:fs'

test('rejects short taps and noise during playback, passes ordinary conversation',async()=>{
  const process=await speechGate()
  let seed=1
  for(let i=0;i<120;i++){
    const block=new Int16Array(480)
    for(let j=0;j<480;j++){
      seed=(Math.imul(seed,1664525)+1013904223)>>>0
      block[j]=(seed/4294967296-.5)*1400
    }
    if(i%21===0)block[120]=26000
    const frames=await process(block.buffer,true)
    assert.ok(frames.every(frame=>!new Uint8Array(frame).some(Boolean)))
  }
  const sample=new Int16Array(480).fill(400)
  assert.deepEqual(await process(sample.buffer,false),[sample.buffer])
})
const clip=new URL('../.private/live-steer.pcm',import.meta.url)
test('detects an actual synthesized correction during speech',{skip:!existsSync(clip)},async()=>{
  const process=await speechGate()
  const pcm=readFileSync(clip)
  for(let i=0;i<48000;i+=960){
    const frames=await process(Uint8Array.from(pcm.subarray(i,i+960)).buffer,true)
    if(frames.some(frame=>new Uint8Array(frame).some(Boolean)))return
  }
  assert.fail('No speech detected in first second')
})
