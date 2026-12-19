import {ws,host} from './gate_d_asset.mjs'
import {readFileSync as file} from 'node:fs'
import {randomBytes} from 'node:crypto'
import {convert} from '../backend/lib/ima.mjs'
import {setTimeout as wait} from 'node:timers/promises'
import assert from 'node:assert/strict'
const run='scoped-'+randomBytes(4).toString('hex')
const auth=k=>'Bearer '+file('.private/gate-d/'+k,'utf8')
const link=ws({Authorization:auth('device'),'X-Minute-Run':run,'X-Minute-Audio':'fd1','X-Minute-Codec':'ima3','X-Minute-Buffer':'adaptive','X-Minute-Sparse':'1','X-Minute-Scope':'1'})
const flags=[]
link.on('message',data=>{
 for(let offset=0;offset<data.length;){
   const f=data[offset];flags.push(f);offset+=f&1?244:1
 }
})
await new Promise((ok,fail)=>{link.once('open',ok);link.once('error',fail)})
const start=performance.now(),input=Buffer.alloc(2400*960)
for(const [at,key] of [[120,1],[618,2],[1194,4],[1692,5],[2025,3]]){
 file('.private/gate-c-voice/ask'+key+'.pcm').copy(input,at*960)
}
for(let t=0;t<2400;t+=3){
 await wait(Math.max(0,start+t*20-performance.now()))
 const blocks=[]
 for(let n=t;n<t+3;n++){
   const age=flags[n-10]&1?10:0
   const frame=convert(Buffer.concat([Buffer.of(age),input.subarray(n*960,n*960+960)]),true)
   const cut=n===622||n===1696
   if(cut)assert(age,'No active word')
   frame[243]|=(cut?1:8)<<4
   blocks.push(frame)
 }
 link.send(Buffer.concat(blocks))
}
await wait(600);link.close();await wait(1200)
const res=await fetch('https://'+host+'/api/fixture?key=result-'+run+'-0',{headers:{authorization:auth('admin')}})
assert(res.ok)
const r=await res.json()
console.log(run,r.events.filter(x=>x[1]!=='word'),r.recognized,r.cut,r.duplicates,r.flags.length)
assert.deepEqual(r.events.filter(e=>e[1]==='input').map(e=>e[2]),[1,2,4,5,3])
assert.equal(r.cut,2)
assert(r.events.some(e=>e[2]==='reply3'))
assert.equal(r.events.filter(e=>e[1]==='start').length,5)
