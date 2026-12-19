// Contiguous render references, with no reset between successive words.
// The known loudspeaker signal is a muted lab trace, not microphone audio.
import {readFileSync} from 'node:fs'
import {Echo} from '../lib/echo.mjs'
import {SpeechGate} from '../lib/vad.mjs'
import {convert} from '../lib/ima.mjs'
import {policy} from '../lib/voice-policy.mjs'
const read=n=>readFileSync(new URL('../../.private/eve-audio/'+n+'.pcm',import.meta.url))
const far=read('physical-066')
const wire=pcm=>convert(convert(Buffer.concat([Buffer.of(0),pcm]),true),false).subarray(1)
const paths=[
 f=>1.6*(f(607)-.52*f(616)+.33*f(703)+.12*f(998)),
 f=>1.2*(f(730)-.38*f(759)+.42*f(920)+.2*f(1260)),
 f=>1.8*(f(545)-.25*f(600)+.15*f(899)),
 f=>2.3*(f(658)-.35*f(693)+.29*f(878)+.16*f(1155))
]
const starts=[8200,14400,25700,29500,31400,44300,53000,64600,75300]
const clips=starts.map((_,i)=>read(i%2?'follow':'stop'))
let failures=0
for(const [id,path] of paths.entries())for(const talk of [false,true]){
 const echo=new Echo(true,true),gate=new SpeechGate(),cuts=[]
 let next=-1,tail=0
 for(let i=1;i<4200;i++){
   const off=i*480
   if(starts[next+1]===i*20)next++
   const ref=far.subarray(2*(off-480),2*off)
   const raw=Buffer.alloc(960)
   const clip=talk&&next>=0?clips[next]:null
   for(let j=0;j<480;j++){
     const f=d=>off+j<d?0:far.readInt16LE(2*(off+j-d))
     const p=2*(off+j-starts[next]*24)
     const speech=clip&&p<clip.length?clip.readInt16LE(p)/12:0
     raw.writeInt16LE(Math.round(Math.min(32767,Math.max(-32768,speech+path(f)))),2*j)
   }
   const filtered=echo.frame(wire(raw),ref)
   const clean=echo.candidate??filtered
   if(ref.some(v=>v))tail=policy.tail
   if(!tail)continue
   for(let k=0;k<960;k+=2)clean.writeInt16LE(Math.max(-32768,Math.min(32767,clean.readInt16LE(k)*policy.gain)),k)
   const {onset}=gate.push(clean)
   await gate.chain
   if(gate.failed)throw Error('Classifier failure')
   if(onset)cuts.push(i*20)
   if(!--tail)gate.reset()
 }
 echo.close()
 // Synthetic speech continues after a detector onset. The actual live
 // loop suppresses repeat onsets during correction. Report these as
 // well as unprompted onsets, without mistaking them for ambient noise.
 const within=(t,i)=>t>=starts[i]&&t<starts[i]+clips[i].length/48+policy.preRoll*20
 const times=talk?starts.map((start,i)=>cuts.find(t=>within(t,i))-start):[]
 const extra=cuts.filter(t=>!talk||!starts.some((_,i)=>within(t,i)))
 console.log(id,talk?'overlap':'echo',times.join(' '),'extra',extra.join(' '),'total',cuts.length)
 if(extra.length||times.some(t=>!Number.isFinite(t)||t>800))failures++
}
process.exit(failures?1:0)
