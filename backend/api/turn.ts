import {mailbox} from './wrath.ts'
import {route} from '../lib/wrath.ts'
import {reply} from '../lib/realtime.ts'
import {del,get,put,head,BlobPreconditionFailedError} from '@vercel/blob'
import {publicKey} from '../lib/paired.ts'
import {workspace} from '../lib/access.ts'
import {handler,type Store} from '../lib/turn.ts'

function session(path:string):Store{
  let snapshot=""
  return {
    async load(){
      const result=await get(path,{access:'private',useCache:false,headers:{'Accept-Encoding':'identity'}})
      if(!result)return {turns:[],updated:0}
      if(result.statusCode!==200)throw Error('session unavailable')
      snapshot=await new Response(result.stream).text()
      return {...JSON.parse(snapshot),version:result.blob.etag}
    },
    async save({turns,updated,version}){
      const body=JSON.stringify({turns,updated})
      try{
        await put(path,body,{
        access:'private',addRandomSuffix:false,contentType:'application/json',
        ...(version?{ifMatch:version}:{allowOverwrite:false})
        })
      }catch(err){
        if(!version||!(err instanceof BlobPreconditionFailedError))throw err
        // A CDN representation can have a different validator. Fetch the
        // authoritative ETag FIRST, then compare the fresh snapshot before CAS.
        const meta=await head(path)
        const current=await get(path,{access:'private',useCache:false,headers:{'Accept-Encoding':'identity'}})
        if(!meta.etag||current?.statusCode!==200)throw err
        if(await new Response(current.stream).text()!==snapshot)throw err
        await put(path,body,{access:'private',addRandomSuffix:false,contentType:'application/json',ifMatch:meta.etag})
      }
    },
    async reset(){await del(path)}
  }
}
async function run(request:Request){
  const id=workspace(request.headers.get('authorization'),publicKey)
  if(!id)return new Response(null,{status:401,headers:{'Cache-Control':'no-store'}})
  const store=session('minute/work/'+id+'.json')
  if(request.method==='GET'){
    if(new URL(request.url).searchParams.get('handoff')==='status'){
      const {job}=await mailbox(id).load()
      return Response.json({agent:'Wrath',phase:job?.phase||'none',
        reply:job?.phase==='done'&&Date.now()-job.at<86400000?job.reply:undefined},
        {headers:{'Cache-Control':'private, no-store'}})
    }
    const state=await store.load()
    return Response.json({assistant:'miss-minute', turns:Date.now()-state.updated>86400000?0:state.turns.length},
      {headers:{'Cache-Control':'no-store'}})
  }
  if(request.method==='POST'&&new URL(request.url).searchParams.get('mode')==='live'){
    const json=(data:unknown,status=200)=>Response.json(data,{status,headers:{'Cache-Control':'private, no-store'}})
    if(request.headers.get('content-type')!=='application/json'||Number(request.headers.get('content-length'))>20000)
      return json({},400)
    try{
      const data=await request.json()
      if(data.op==='open'){
        const state=await store.load()
        const upstream=await fetch('https://api.openai.com/v1/realtime/client_secrets',{
          method:'POST',headers:{Authorization:'Bearer '+process.env.OPENAI_API_KEY,'Content-Type':'application/json'},
          body:JSON.stringify({expires_after:{anchor:'created_at',seconds:60},
            session:{type:'realtime',model:'gpt-realtime-2.1-mini',audio:{output:{voice:'marin'}}}}),
          signal:AbortSignal.timeout(8000)
        })
        if(!upstream.ok)return json({},502)
        const {value}=await upstream.json()
        return json({value,history:Date.now()-state.updated<86400000?state.turns:[]})
      }
      if(typeof data.user!=='string'||!data.user.trim()||data.user.length>4000)return json({},400)
      if(data.op==='route')return json({line:await route(data.user,mailbox(id))})
      if(data.op==='remember'&&typeof data.assistant==='string'&&data.assistant.length<=6000){
        const state=await store.load()
        const history=Date.now()-state.updated<86400000?state.turns:[]
        await store.save({turns:[...history,{user:data.user,assistant:data.assistant}].slice(-8),
          updated:Date.now(),version:state.version})
        return json({ok:true})
      }
      return json({},400)
    }catch{return json({},502)}
  }
  return handler(store,publicKey,process.env.OPENAI_API_KEY||'',
    (pcm,history,key)=>reply(pcm,history,key,undefined,undefined,text=>route(text,mailbox(id))))(request)
}
export const GET=run
export const POST=run
export const DELETE=run
