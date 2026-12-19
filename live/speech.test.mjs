import {test} from 'node:test'
import assert from 'node:assert/strict'
import {Playback} from './speech.mjs'

test('three sustained frames duck the speaker, keep the microphone intact and recover smoothly',()=>{
  const playback=new Playback()
  const mic=Int16Array.from({length:480},(_,i)=>Math.round(250*Math.sin(i/6)))
  const original=mic.slice()
  const clip=()=>Buffer.from(new Int16Array(480).fill(10000).buffer)
  playback.observe(mic,true)
  playback.observe(mic,true)
  assert.equal(playback.remaining,0)
  playback.observe(mic,true)
  assert.equal(playback.remaining,9)
  assert.deepEqual(mic,original)
  const frame=clip()
  playback.apply(frame)
  assert.ok(frame.readInt16LE(0)>9900)
  assert.equal(frame.readInt16LE(958),3500)
  for(let n=0;n<32;n++){
    playback.observe(new Int16Array(480),true)
    playback.apply(clip())
  }
  assert.equal(playback.gain,1)
})
test('isolated clicks do not duck the speaker',()=>{
  const playback=new Playback()
  for(let n=0;n<12;n++){
    const mic=new Int16Array(480)
    mic[170]=30000
    playback.observe(mic,true)
    assert.equal(playback.remaining,0)
  }
})
