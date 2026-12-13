import {get,put} from '@vercel/blob'
import {publicKey} from '../lib/paired.ts'
import {workerWorkspace,workerAction,type Mailbox} from '../lib/wrath.ts'

export function mailbox(id:string):Mailbox{
  const path='minute/wrath/'+id+'.json'
  return {
    async load(){
      const r=await get(path,{access:'private',useCache:false,headers:{'Accept-Encoding':'identity'}})
      if(!r)return {}
      if(r.statusCode!==200)throw Error('mailbox unavailable')
      return {job:await new Response(r.stream).json(),version:r.blob.etag}
    },
    async save({job,version}){
      await put(path,JSON.stringify(job),{access:'private',addRandomSuffix:false,
        contentType:'application/json',...(version?{ifMatch:version}:{allowOverwrite:false})})
    }
  }
}
export async function POST(request:Request){
  const headers={'Cache-Control':'private, no-store'}
  const id=workerWorkspace(request.headers.get('authorization'),publicKey)
  if(!id)return new Response(null,{status:401,headers})
  if(Number(request.headers.get('content-length'))>4096)return new Response(null,{status:413,headers})
  try{
    const result=await workerAction(await request.json(),mailbox(id))
    return result?Response.json(result,{headers}):new Response(null,{status:204,headers})
  }catch{return new Response(null,{status:409,headers})}
}
