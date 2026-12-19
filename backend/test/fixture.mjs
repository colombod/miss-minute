// Fixed-duration synthetic dialogue for the badge DAC lab path.
import {readFileSync} from 'node:fs'
import {convert} from '../lib/ima.mjs'
import assert from 'node:assert/strict'
const frames=(process.argv[2]==='extended'?120:93)*50
if(process.argv[2]==='make'){
 const source=Buffer.alloc(frames*960)
 for(const [ms,name] of [[600,'fifty'],[10800,'stop'],[16700,'follow'],[22200,'resume'],[32400,'follow'],[38500,'finish']]){
   const clip=readFileSync(new URL('../../.private/eve-audio/'+name+'.pcm',import.meta.url))
   assert(clip.length>4000)
   clip.copy(source,ms*48)
 }
 const blocks=[]
 for(let i=0;i<frames;i++){
   const packet=Buffer.alloc(961)
   for(let k=0;k<480;k++){
     const j=i*480+k
     const noise=i>=400&&i<465?9000*Math.exp(-(j%9600)/750)*Math.sin(j*.09):0
     packet.writeInt16LE(Math.round(noise+source.readInt16LE(2*j)/12),1+2*k)
   }
   blocks.push(convert(packet,true))
 }
 process.stdout.write(Buffer.concat(blocks))
}else{
 const blocks=[],input=readFileSync(0),cuts=[]
 assert.equal(input.length,frames*244)
 for(let i=0;i<frames;i++){
   const packet=convert(input.subarray(i*244,i*244+244),false)
   if(packet[0]>cuts.length)cuts.push(i*20)
   blocks.push(packet.subarray(1))
 }
 console.error('Badge speaker cut times in ms',cuts)
 process.stdout.write(Buffer.concat(blocks))
}
