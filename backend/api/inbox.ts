import {workspace} from '../lib/access.ts'
import {publicKey} from '../lib/paired.ts'
import {next,outbox,update} from '../lib/outbox.ts'
import {reserve} from '../lib/budget.ts'
import {luna,mini} from '../lib/meter.mjs'
import {begin} from '../lib/eve.mjs'
import {waitUntil} from '@vercel/functions'
import {mailbox} from './wrath.ts'
import {reply} from '../lib/realtime.ts'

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
  const finish=await reserve(id,'tts').catch(()=>null)
  if(!finish)return status(429)
  const rows:Parameters<typeof finish>[0]=[]
  try {
    const {pcm}=await reply(input,[],process.env.OPENAI_API_KEY||'',undefined,undefined,undefined,u=>{
      if(u)rows.push(mini(u))
    })
    await finish(rows,rows.length===1)
    return new Response(new Uint8Array(pcm),{headers:{...headers,'Content-Type':'application/octet-stream',
      'Content-Length':String(pcm.byteLength),'X-Minute-Item':item.key}})
  } catch {
    // No acknowledgement on failed audio. A later poll can deliver the item.
    await finish(rows,false).catch(()=>{})
    return status(502)
  }
}
export async function POST(req:Request){
  const id=workspace(req.headers.get('authorization'),publicKey)
  if(!id)return status(401)
  const ack=req.headers.get('x-minute-ack')
  if(ack!==null){
    if(!valid(ack))return status(400)
    return status(await update(id,ack,'ack')?204:409)
  }
  if(req.headers.get('content-type')!=='application/json'||Number(req.headers.get('content-length'))>20000)return status(400)
  const {key,user}=await req.json()
  if(!valid(key)||typeof user!=='string'||!user.trim()||user.length>4000)return status(400)
  const settle=await reserve(id,'profile').catch(()=>null)
  if(!settle)return status(429)
  if(!await update(id,key,'begin')){await settle([{model:'gpt-6-luna',usd:0}]);return status(409)}
  const work=(async()=>{
    let line='I could not verify the answer. Please ask again.'
    try{
      const signal=AbortSignal.timeout(42000)
      const run=await begin(id,user,signal)
      if(!('delivery' in run))throw Error('Missing delivery')
      const {delivery,session}=run
      const result=await delivery.result({signal})
      if(result.status==='completed'&&result.reply)line=result.reply.slice(0,1200)
      const capture=async()=>{
        const rows=[]
        for await(const e of session.stream({startIndex:0,follow:false,signal})){
          if(e.type==='usage.recorded')rows.push(luna(e.data.usage))
        }
        await settle(rows,result.status==='completed')
      }
      waitUntil(capture().catch(()=>console.warn('Profile cost held')))
    }catch{await settle([],false).catch(()=>{})}
    await update(id,key,'finish',line)
    return line
  })()
  waitUntil(work.then(()=>{}))
  return Response.json({line:await work},{headers})
}
