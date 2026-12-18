import {admin,hash} from '../auth.mjs'
import {put,get,list} from '@vercel/blob'
export default async function handle(req,res){
  res.setHeader('Cache-Control','no-store')
  if(!admin(req))return res.writeHead(401).end()
  const key=new URL(req.url,'https://test.invalid').searchParams.get('key')
  // Recover battery heartbeats overwritten between polls. Only expose
  // device state IDs, never Blob URLs, other stores or notification data.
  if(req.method==='GET'&&key==='battery-links'){
    const keys=[]
    let cursor
    do{
      const page=await list({prefix:'result-link-',cursor,limit:100})
      for(const {pathname} of page.blobs)
        if(/^result-link-[0-9a-f]{8}-0-[01]$/.test(pathname))keys.push(pathname)
      cursor=page.hasMore?page.cursor:undefined
    }while(cursor)
    return res.end(JSON.stringify(keys))
  }
  if(!/^(asset|result)-[a-z0-9-]{1,60}$/.test(key))return res.writeHead(400).end()
  if(req.method==='PUT'&&key.startsWith('asset-')){
    const parts=[]
    for await(const b of req)parts.push(b)
    const data=Buffer.concat(parts)
    if(data.length>3950000||hash(data)!==req.headers['x-sha256'])return res.writeHead(422).end()
    await put(key,data,{access:'private',allowOverwrite:true,addRandomSuffix:false})
    return res.end(hash(data))
  }
  const b=await get(key,{access:'private',useCache:false})
  if(!b)return res.writeHead(404).end()
  return res.end(Buffer.from(await new Response(b.stream).arrayBuffer()))
}
