// Replay the first 10.8 seconds up to the exact start of the correction.
// The original model signalled speech at 10.12 s even with impacts removed.
import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
import {policy} from '../lib/voice-policy.mjs'
import {Echo} from '../lib/echo.mjs'
import {SpeechGate} from '../lib/vad.mjs'
import {convert} from '../lib/ima.mjs'
const read=n=>readFileSync(new URL('../../.private/eve-audio/'+n+'.pcm',import.meta.url))
const far=read('false-onset'),speech=read('fifty')
const wire=pcm=>convert(convert(Buffer.concat([Buffer.of(0),pcm]),true),false).subarray(1)
for(const noise of [true,false]){
 const echo=new Echo(true,true),gate=new SpeechGate()
 const cuts=[]
 let tail=0
 for(let i=0;i<540;i++){
   const off=i*480,ref=i===0?Buffer.alloc(960):far.subarray(2*(off-480),2*off)
   const raw=Buffer.alloc(960)
   for(let j=0;j<480;j++){
     const f=d=>off+j<d?0:far.readInt16LE(2*(off+j-d))
     const p=2*(off+j-600*24)
     const x=p>=0&&p<speech.length?speech.readInt16LE(p)/12:0
     const impact=noise&&i>=400&&i<465?9000*Math.exp(-((off+j)%9600)/750)*Math.sin((off+j)*.09):0
     raw.writeInt16LE(Math.round(Math.min(32767,Math.max(-32768,x+impact+1.6*(f(607)-.52*f(616)+.33*f(703)+.12*f(998))))),2*j)
   }
   const filtered=echo.frame(wire(raw),ref)
   const clean=echo.candidate??filtered
   if(ref.some(v=>v))tail=policy.tail
   if(!tail)continue
   for(let k=0;k<960;k+=2)clean.writeInt16LE(Math.max(-32768,Math.min(32767,clean.readInt16LE(k)*policy.gain)),k)
   const {onset}=gate.push(clean)
   await gate.chain
   assert.ok(!gate.failed)
   if(onset)cuts.push(i*20)
   if(!--tail)gate.reset()
 }
 echo.close()
 console.log('Recorded echo, impacts',noise,'cuts',cuts)
 assert.deepEqual(cuts,[])
}
process.exit(0)
