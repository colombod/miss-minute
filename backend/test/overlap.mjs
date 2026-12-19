// Run after the physical bench-count. Synthetic room only, no microphone.
import fs from 'node:fs'
import {Echo} from '../lib/echo.mjs'
const read=n=>fs.readFileSync(new URL('../../.private/eve-audio/'+n+'.pcm',import.meta.url))
const src=read('badge-bench-count'),stop=read('stop')
const energy=clip=>Math.round(Math.sqrt(clip.reduce((s,n)=>s+n*n,0)/clip.length))
for(const a of [0,1,.35,.15]){
 const echo=new Echo()
 const out=[],near=[]
 for(let i=0;i<380;i++){
  const raw=new Int16Array(480)
  for(let k=0;k<480;k++){
    const j=i*480+k,t=j-270*480
    const n=t>=0&&t<stop.length/2?stop.readInt16LE(2*t)*a/10:0
    const signal=off=>j<off?0:src.readInt16LE(2*(j-off))
    raw[k]=.1*signal(1440)+.03*signal(1650)+n
    if(i>=270)near.push(n)
  }
  const clean=echo.frame(Buffer.from(raw.buffer),src.subarray(i*960,i*960+960))
  if(i>=270)out.push(...new Int16Array(clean.buffer,clean.byteOffset,480))
 }
 console.log({voiceScale:a,voiceRMS:energy(near),filteredRMS:energy(out)})
 echo.close()
}
process.exit(0)
