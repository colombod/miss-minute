// Offline only. Inject fixture events at the provider boundary. No socket or playback.
import {EventEmitter} from 'node:events'
import {readFileSync,writeFileSync} from 'node:fs'
import {createHash} from 'node:crypto'
import assert from 'node:assert/strict'
import {liveConversation} from './bench/lib/live.mjs'
import {convert} from './bench/lib/ima.mjs'
import {downlink,unpack} from './bench/lib/wire.mjs'
const digest=b=>createHash('sha256').update(b).digest('hex')

let clock=100000;Date.now=()=>clock
for(const id of [65,414]){
 const x=readFileSync(new URL('bench/lib/'+id+'.pcm',import.meta.url))
 assert.equal(x.length,450*960)
 const s=Object.assign(new EventEmitter(),{socket:new EventEmitter(),send(){},close(){}})
 const event=(type,delta)=>s.emit('event',{type:'session.'+type,delta})
 const live=liveConversation({oneShot:true,adaptive:true,duplex:true,scoped:true,lab:true,
   create:()=>s,gate:{reset(){},push(){throw Error('unexpected inference')}},box:{},id:'offline',send:async()=>({}),log(){}})
 event('started');event('input_transcript.delta','Read the passage')
 const batches=[],decoded=[],markers=[]
 for(let n=0;n<459;n+=3){
   const frames=[]
   for(const {control,pcm,evidence} of unpack(Buffer.alloc(732),true,true,true)){
     const i=n+frames.length
     clock+=20
     if(i<450)event('output_audio.delta',x.subarray(i*960,(i+1)*960).toString('base64'))
     const [flags,frame]=live.step(Buffer.concat([Buffer.of(control&255),pcm]),undefined,control,evidence)
     assert.equal(flags&12,0)
     const wire=convert(Buffer.concat([Buffer.of(flags),frame]),true)
     frames.push(wire)
     if(flags&1){markers.push(i);decoded.push(convert(wire,false).subarray(1))}
   }
   batches.push(downlink(frames,true))
 }
 await live.close()
 assert.equal(decoded.length,450)
 assert.equal(markers.at(-1)-markers[0],449)
 const audio=Buffer.concat(decoded)
 const wire=Buffer.concat(batches)
 const pin=JSON.parse(readFileSync(new URL('bench/lib/expect.json',import.meta.url))).find(x=>x.id===id)
 assert.equal(digest(wire),pin.wire)
 assert.equal(digest(audio),pin.decoded)
 writeFileSync(new URL(id+'.pcm',import.meta.url),audio)
 writeFileSync(new URL('bench/lib/'+id+'.wire',import.meta.url),wire)
 console.log(JSON.stringify({id,source:digest(x),firstTick:markers[0],lastTick:markers.at(-1),wire:digest(Buffer.concat(batches)),decoded:digest(audio)}))
}
