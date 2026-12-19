// Replay lab audio through the same APM and neural detector as the badge.
import {readFileSync} from 'node:fs'
import assert from 'node:assert/strict'
import {convert} from '../lib/ima.mjs'
import {policy} from '../lib/voice-policy.mjs'
import {Echo} from '../lib/echo.mjs'
import {SpeechGate} from '../lib/vad.mjs'
const read=n=>readFileSync(new URL('../../.private/eve-audio/'+n+'.pcm',import.meta.url))
const original=read('badge-bench-count'),stop=read('stop')
let seed=123
const random=()=>((seed=Math.imul(seed,1664525)+1013904223>>>0)/2147483648-1)
const scenarios={
  echo:()=>0,
  knock:t=>9000*Math.exp(-(t%9600)/750)*Math.sin(t*.09),
  clicks:t=>t%4200<130?6000*random():0,
  rustle:t=>1400*random()*(.5+.5*Math.sin(t*.001)),
  burst:t=>t%24000<8500?2200*random():0,
  fan:t=>460*Math.sin(t*Math.PI/200)+160*random()
}
let failures=0
for(const codec of ['pcm','ima1'])for(const scale of [16,32]){
seed=123
const transport=pcm=>codec==='pcm'?pcm:convert(convert(Buffer.concat([Buffer.of(0),pcm]),true),false).subarray(1)
const src=Buffer.concat(Array.from({length:380},(_,i)=>transport(original.subarray(i*960,i*960+960))))
for(const [name,noise] of Object.entries(scenarios)){
 const echo=new Echo(true,true),gate=new SpeechGate(),cuts=[]
 let passed=0
 for(let i=0;i<380;i++){
  const raw=new Int16Array(480)
  for(let k=0;k<480;k++){
    const j=i*480+k,t=j-270*480
    const n=t>=0&&t<stop.length/2?stop.readInt16LE(2*t)/scale:0
    const f=d=>j<d?0:src.readInt16LE(2*(j-d))
    const x=1.6*(f(607)-.52*f(616)+.33*f(703)+.12*f(998))+n+(i>=70&&i<245?noise(j):0)
    raw[k]=Math.max(-32768,Math.min(32767,x))
  }
  const filtered=echo.frame(transport(Buffer.from(raw.buffer)),src.subarray(i*960,i*960+960))
  const clean=echo.candidate??filtered
  for(let k=0;k<960;k+=2)clean.writeInt16LE(Math.max(-32768,Math.min(32767,clean.readInt16LE(k)*policy.gain)),k)
  const {pcm,onset}=gate.push(clean)
  await gate.chain
  assert.ok(!gate.failed)
  if(onset)cuts.push((i-270)*20)
  if(i<270&&pcm.some(x=>x))passed++
 }
 echo.close()
 console.log(codec,scale,name,{cutsFromSpeechMs:cuts,noiseFramesPassed:passed})
 if(passed||cuts.length!==1||cuts[0]<0||cuts[0]>600)failures++
}
}
process.exit(failures?1:0)
