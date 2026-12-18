import {get,put} from '@vercel/blob'
import {admin,device} from '../auth.mjs'
import {next,outbox,update} from '../lib/outbox.mjs'
import cfg from '../public.json' with {type:'json'}
const id=cfg.workspace
const valid=key=>typeof key==='string'&&/^[a-f0-9]{8}-(?:[a-f0-9]{4}-){3}[a-f0-9]{12}$/.test(key)
export default async function handle(req,res){
  res.setHeader('Cache-Control','private, no-store')
  const status=n=>res.writeHead(n).end()
  if(admin(req)){
    if(req.method==='GET'){
      const {items,closed}=await outbox(id).load()
      return res.end(JSON.stringify({items,closed}))
    }
    const key=req.headers['x-job'],clip=req.headers['x-clip']
    if(req.method!=='POST'||!valid(key)||!['reply2','reply3','reply7'].includes(clip))return status(400)
    if(!await update(id,key,'begin'))return status(409)
    await update(id,key,'finish',clip)
    return status(201)
  }
  if(!device(req))return status(401)
  const state=req.headers['x-minute-bench']
  if(/^[0-9a-f]{8}-[01]-[01]$/.test(state)){
    const info={state,at:Date.now(),ack:req.headers['x-minute-ack']}
    await put('result-link-'+state,JSON.stringify(info),{access:'private',allowOverwrite:true,addRandomSuffix:false})
    await put('result-latest',JSON.stringify(info),{access:'private',allowOverwrite:true,addRandomSuffix:false})
  }
  const q=await outbox(id).load(),item=next(q)
  if(req.method==='POST'){
    const key=req.headers['x-minute-ack']
    if(!valid(key))return status(400)
    if(q.closed.includes(key))return status(204)
    if(item?.key!==key)return status(409)
    return status(await update(id,key,'ack')?204:409)
  }
  if(req.method!=='GET')return status(405)
  if(!item)return status(q.items.length?202:204)
  const source=await get('asset-lines-0',{access:'private',useCache:false})
  const lines=await new Response(source.stream).json()
  const b=Buffer.from(lines[item.text].pcm,'base64')
  res.writeHead(200,{'Content-Type':'application/octet-stream','Content-Length':String(b.length),'X-Minute-Item':item.key})
  res.end(b)
}
