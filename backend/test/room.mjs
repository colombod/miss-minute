import {SpeakerLimit} from '../lib/speech.mjs'
// Acoustic regression, private synthetic PCM only. No person recordings.
import fs from 'node:fs'
import {Echo} from '../lib/echo.mjs'
import assert from 'node:assert/strict'
const read=n=>fs.readFileSync(new URL('../../.private/eve-audio/'+n+'.pcm',import.meta.url))
const src=read('badge-bench-count'),stop=read('stop')
const energy=a=>Math.sqrt(a.reduce((s,n)=>s+n*n,0)/a.length)
const limiter=new SpeakerLimit()
for(let i=0;i<src.length;i+=960)limiter.apply(src.subarray(i,i+960))
let worst=0,passed=0
for(const gain of [.4,1.3,3.2]){
 for(const at of [0,210,290,360]){
  const echo=new Echo(),leaks=[],outputs=[]
  for(let i=0;i<640;i++){
    const raw=new Int16Array(480)
    for(let k=0;k<480;k++){
      const j=i*480+k,t=j-at*480
      const near=at&&t>=0&&t<stop.length/2?stop.readInt16LE(2*t)/17:0
      const f=off=>j<off?0:src.readInt16LE(2*(j-off))
      const sound=gain*(f(607)-.52*f(616)+.33*f(703)+.12*f(998))
      raw[k]=Math.max(-32768,Math.min(32767,1.2*sound+near))
    }
    const clean=echo.frame(Buffer.from(raw.buffer),i?src.subarray((i-1)*960,i*960):Buffer.alloc(960))
    const e=energy(new Int16Array(clean.buffer,clean.byteOffset,480))
    if(!at&&e>20)leaks.push(i)
    if(at&&i>=at&&i<at+105&&e>20)outputs.push(i)
  }
  console.log({gain,at,leaks:leaks.length,voiceFrames:outputs.length,first:outputs[0]-at})
  worst=Math.max(worst,leaks.length)
  if(outputs.length>=14)passed++
  echo.close()
 }
}
assert.equal(worst,0)
assert.equal(passed,9)
process.exit(0)
