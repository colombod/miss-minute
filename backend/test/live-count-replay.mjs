// Silent, reconstructed playback. The recording contains only selected
// audio, so neither the original offered tails nor DAC receipts are known.
import {readFileSync} from 'node:fs'
import assert from 'node:assert/strict'
import {CountProgress} from '../lib/count-progress.mjs'
const track=readFileSync(new URL('../../.private/live-one/reply.s16',import.meta.url))
assert.equal(track.length,5331*480)
for(const extra of [0,4]){
  const c=new CountProgress()
  c.input('Count from one through fifty')
  // Omit the repeated 6 and 32.
  for(const [from,to,start,end] of [[8000,14240,1,6],[27200,69100,7,32],[77200,101200,33,50]]){
    if(start>1)assert.equal(c.input('Resume'),start)
    c.output(Array.from({length:51-start},(_,i)=>start+i).join(' '))
    for(let i=from/20;i<to/20;i++){
      const frame=Buffer.alloc(960)
      for(let j=0;j<480;j++)frame.writeInt16LE(track.readInt16LE(i*480+2*(j>>1)),2*j)
      c.offer(i,3,frame)
      c.observe(i+1,2)
    }
    if(end<50)for(let j=0;j<extra;j++)c.offer(to/20+j,3,Buffer.alloc(960,1))
    c.interrupt()
    assert.equal(c.last,end)
    c.input('Question')
    c.output('Answer')
  }
  console.log('Reconstructed checkpoints 6, 32, 50 with',extra,'unacknowledged quiet frames per cut')
}

// Replay the badge's selected 12 kHz waveform. Use a reconstructed numeric
// transcript and immediate receipts. No provider or microphone is involved.
import {existsSync} from 'node:fs'
const recorded=new URL('../../.private/live-three/reply.s16',import.meta.url)
if(existsSync(recorded)){
  const pcm=readFileSync(recorded)
  const c=new CountProgress()
  c.input('Count from one to fifty, one number per second.')
  for(const [from,to,start,end] of [[8000,14820,1,6],[25500,31700,7,11],[42000,102000,12,51]]){
    if(start>1)assert.equal(c.input('Resume counting'),start)
    c.output(Array.from({length:end-start+1},(_,i)=>start+i).join(' '))
    let stoppedAt
    for(let i=from/20;i<to/20;i++){
      const frame=Buffer.alloc(960)
      for(let j=0;j<480;j++)frame.writeInt16LE(pcm.readInt16LE(i*480+2*(j>>1)),2*j)
      if(c.boundary(i)){stoppedAt??=i*20;continue}
      c.offer(i,3,frame)
      c.observe(i+1,2)
    }
    if(end<50){
      assert.equal(stoppedAt,undefined)
      assert.equal(c.interrupt(),end+1)
      c.input('Question')
      c.output('Answer')
    }else{
      assert.ok(stoppedAt>=99420&&stoppedAt<100500,'must finish 50 and suppress 51: '+stoppedAt)
      console.log('Reconstructed endpoint at',stoppedAt,'ms')
    }
  }
}
