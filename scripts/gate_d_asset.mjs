// Explicit allowlist of generated fixtures. Never upload microphone captures.
import {readFileSync as file} from 'node:fs'
import {createHash} from 'node:crypto'
import {WebSocket} from '../backend/node_modules/ws/wrapper.mjs'
import assert from 'node:assert/strict'
const home='.private/gate-d/'
export const host='miss-minute-gate-d.vercel.app'
const auth=k=>({Authorization:'Bearer '+file(home+k,'utf8')})
const hash=data=>createHash('sha256').update(data).digest('hex')
export async function upload(name,data){
 for(let i=0;i<data.length;i+=3700000){
  const body=data.subarray(i,i+3700000),key='asset-'+name+'-'+i/3700000
  const r=await fetch('https://'+host+'/api/fixture?key='+key,{method:'PUT',body,
   headers:{...auth('admin'),'content-type':'application/octet-stream','x-sha256':hash(body)}})
  if(!r.ok)throw Error(key+' '+r.status)
  assert.equal(await r.text(),hash(body))
  console.log(key,body.length,hash(body).slice(0,12))
 }
}
export function ws(headers={},opts={}){
 return new WebSocket('wss://'+host+'/api/voice',{headers,handshakeTimeout:25000,...opts})
}
export async function check(){
 for(const [name,headers] of [['missing',{}],['invalid',{Authorization:'Bearer invalid'}],['foreign',auth('foreign')],['device',auth('device')]]){
 const code=await new Promise((ok,fail)=>{
   const w=ws({...headers,'X-Minute-Run':'ping-01234567','X-Minute-Audio':'fd1','X-Minute-Codec':'ima3','X-Minute-Buffer':'adaptive','X-Minute-Sparse':'1'})
   w.once('unexpected-response',(_,r)=>{r.resume();_.destroy();ok(r.statusCode)})
   w.once('error',fail);w.once('open',()=>{ok(101);w.close()})
 })
 console.log(name,code);assert.equal(code,name==='device'?101:401)
 }
}
if(process.argv[2]==='check')await check()
if(process.argv[2]==='upload'){
 const dir='.private/gate-c-voice/'
 const m=JSON.parse(file(dir+'manifest.json'))
 const lines={}
 for(const [k,v] of Object.entries(m)){
  if(!/^(?:reply|ask)?\d+$/.test(k))throw Error('Bad clip')
  const b=file(dir+k+'.pcm')
  assert.equal(hash(b),v.sha)
  lines[k]={text:v.text,pcm:b.toString('base64')}
 }
 await upload('lines',Buffer.from(JSON.stringify(lines)))
 const src=file('.private/eve-audio/sweep.pcm'),frames=[]
 for(let i=52*48000;i<88*48000;i+=960){
  let sum=0
  for(let j=0;j<960;j+=2)sum+=src.readInt16LE(i+j)**2
  if(sum>480*180**2)frames.push(src.subarray(i,i+960))
 }
 await upload('speech',Buffer.concat(frames))
 const a='.private/gate-a-12/'
 for(const v of JSON.parse(file(a+'manifest.json'))){
  const pcm=file(a+v.voice+'.pcm')
  assert.equal(hash(pcm),v.sha256)
  await upload('a'+v.volume,pcm)
 }
}
