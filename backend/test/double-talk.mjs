// Sweep the start of speech across different syllables of actual lab output.
import {readFileSync} from 'node:fs'
import {Echo} from '../lib/echo.mjs'
import {SpeechGate} from '../lib/vad.mjs'
import {convert} from '../lib/ima.mjs'
import {policy} from '../lib/voice-policy.mjs'
const read=n=>readFileSync(new URL('../../.private/eve-audio/'+n+'.pcm',import.meta.url))
const far=read('sweep')
const wire=pcm=>convert(convert(Buffer.concat([Buffer.of(0),pcm]),true),false).subarray(1)
let bad=0
for(const name of ['silent','follow','stop']){
 const voice=name==='silent'?null:read(name)
 const timings=[]
 for(const start of [30000,30500,31000,31500,32000,32400,32800,46100,48000,50400,52800,55000]){
  const echo=new Echo(true,true),gate=new SpeechGate(),cuts=[]
  for(let i=-65;i<110;i++){
   const off=start*24+i*480
   const ref=far.subarray(2*(off-480),2*off)
   const raw=Buffer.alloc(960)
   for(let j=0;j<480;j++){
     const f=d=>far.readInt16LE(2*(off+j-d))
     const p=2*(i*480+j)
     const speech=voice&&p>=0&&p<voice.length?voice.readInt16LE(p)/12:0
     const v=speech+1.6*(f(607)-.52*f(616)+.33*f(703)+.12*f(998))
     raw.writeInt16LE(Math.round(Math.min(32767,Math.max(-32768,v))),2*j)
   }
   const filtered=echo.frame(wire(raw),ref)
   const clean=echo.candidate??filtered
   for(let k=0;k<960;k+=2)clean.writeInt16LE(Math.max(-32768,Math.min(32767,clean.readInt16LE(k)*policy.gain)),k)
   const {onset}=gate.push(clean)
   await gate.chain
   if(onset)cuts.push(i*20)
  }
  echo.close()
  timings.push(cuts[0]??'-')
  if(gate.failed||(voice?(!cuts.length||cuts[0]<0||cuts[0]>800):cuts.length))bad++
 }
 console.log(name,timings.join(' '))
}
process.exit(bad?1:0)
