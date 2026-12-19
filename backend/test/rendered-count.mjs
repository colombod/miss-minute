// Offline regression for the interrupted, muted device capture. This
// isolates the estimator from provider transcript timing and compliance.
import {readFileSync} from 'node:fs'
import {createHash} from 'node:crypto'
import assert from 'node:assert/strict'
import {CountProgress} from '../lib/count-progress.mjs'
const pcm=readFileSync(new URL('../../.private/eve-audio/physical-066.pcm',import.meta.url))
assert.equal(createHash('sha256').update(pcm).digest('hex'),'230e5c2c4698d6b0d47d58c795a012a6a5351c5ba91849fe3f60bb2eb73d963e')
const c=new CountProgress()
for(const [start,end,next] of [[0,11360,6],[22200,33260,13]]){
  c.input(start?'Resume':'Count from one through fifty')
  // Deliberately offer a transcript running far ahead of playback.
  c.output(Array.from({length:50},(_,i)=>i+1).join(' '))
  for(let i=start/20;i<end/20;i++){
    c.offer(i,3,pcm.subarray(i*960,i*960+960))
    c.observe(i+1,2)
  }
  if(start)assert.equal(c.frames,4,'partial syllable at the second cut')
  assert.equal(c.interrupt(),next)
  console.log('Estimated next number at',end,'ms is',next)
}
