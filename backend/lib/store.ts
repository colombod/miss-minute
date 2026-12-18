import {del,get,put,head,BlobPreconditionFailedError} from '@vercel/blob'
export function blob<T extends object>(path:string,empty:()=>T){
  let snapshot=""
  return {
    async load():Promise<T & {version?:string}>{
      const result=await get(path,{access:'private',useCache:false,headers:{'Accept-Encoding':'identity'}})
      if(!result)return empty()
      if(result.statusCode!==200)throw Error('session unavailable')
      snapshot=await new Response(result.stream).text()
      return {...JSON.parse(snapshot),version:result.blob.etag}
    },
    async save({version,...data}:T & {version?:string}){
      const body=JSON.stringify(data)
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

import type {State} from './turn.ts'
export const session=(path:string)=>blob<State>(path,()=>({turns:[],updated:0}))
