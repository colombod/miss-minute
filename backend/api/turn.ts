import {del,get,put} from '@vercel/blob'
import {publicKey} from '../lib/paired.ts'
import {workspace} from '../lib/access.ts'
import {handler,type Store} from '../lib/turn.ts'

function session(path:string):Store{
  return {
    async load(){
      const result=await get(path,{access:'private',useCache:false})
      if(!result)return {turns:[],updated:0}
      if(result.statusCode!==200)throw Error('session unavailable')
      return {...await new Response(result.stream).json(),version:result.blob.etag}
    },
    async save({turns,updated,version}){
      await put(path,JSON.stringify({turns,updated}),{
        access:'private',addRandomSuffix:false,contentType:'application/json',
        ...(version?{ifMatch:version}:{allowOverwrite:false})
      })
    },
    async reset(){await del(path)}
  }
}
async function run(request:Request){
  const id=workspace(request.headers.get('authorization'),publicKey)
  if(!id)return new Response(null,{status:401,headers:{'Cache-Control':'no-store'}})
  const store=session('minute/work/'+id+'.json')
  if(request.method==='GET'){
    const state=await store.load()
    return Response.json({assistant:'miss-minute', turns:Date.now()-state.updated>86400000?0:state.turns.length},
      {headers:{'Cache-Control':'no-store'}})
  }
  return handler(store,publicKey,process.env.OPENAI_API_KEY||'')(request)
}
export const GET=run
export const POST=run
export const DELETE=run
