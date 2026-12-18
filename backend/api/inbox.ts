import {workspace} from '../lib/access.ts'
import {publicKey} from '../lib/paired.ts'
import {next,outbox,update} from '../lib/outbox.ts'
import {consult} from '../lib/eve.mjs'
import {waitUntil} from '@vercel/functions'
import {mailbox} from './wrath.ts'
import OpenAI from 'openai'

const headers={'Cache-Control':'private, no-store'}
const status=(status:number)=>new Response(null,{status,headers})
const valid=(s:string)=>/^[a-f0-9]{8}-(?:[a-f0-9]{4}-){3}[a-f0-9]{12}$/.test(s)
export async function GET(req:Request){
  const id=workspace(req.headers.get('authorization'),publicKey)
  if(!id)return status(401)
  const q=await outbox(id).load(),item=next(q)
  if(!item?.text){
    if(q.items.some(x=>Date.now()-x.at<90000))return status(202)
    const {job}=await mailbox(id).load()
    if(job&&['claimed','queued'].includes(job.phase)&&Date.now()-job.at<600000)return status(202)
    return status(204)
  }
  const input=item.text.length>220?item.text.slice(0,195)+'... More is available.':item.text
  const speech=await new OpenAI({timeout:18000,maxRetries:0}).audio.speech.create({
    model:'gpt-4o-mini-tts',voice:'marin',input,response_format:'pcm'
  })
  const pcm=await speech.arrayBuffer()
  if(!pcm.byteLength||pcm.byteLength%2||pcm.byteLength>24*48000)return status(502)
  return new Response(pcm,{headers:{...headers,'Content-Type':'application/octet-stream',
    'Content-Length':String(pcm.byteLength),'X-Minute-Item':item.key}})
}
export async function POST(req:Request){
  const id=workspace(req.headers.get('authorization'),publicKey)
  if(!id)return status(401)
  const ack=req.headers.get('x-minute-ack')
  if(ack&&valid(ack)){
    await update(id,ack,'ack')
    return status(204)
  }
  if(req.headers.get('content-type')!=='application/json'||Number(req.headers.get('content-length'))>20000)return status(400)
  const {key,user}=await req.json()
  if(!valid(key)||typeof user!=='string'||!user.trim()||user.length>4000)return status(400)
  if(!await update(id,key,'begin'))return status(409)
  const work=(async()=>{
    const line=await consult(id,user,AbortSignal.timeout(42000)).catch(()=>'I could not verify the answer. Please ask again.')
    await update(id,key,'finish',line)
    return line
  })()
  waitUntil(work.then(()=>{}))
  return Response.json({line:await work},{headers})
}
