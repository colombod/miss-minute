import {workspace} from './access.ts'
import {reply, type Turn} from './realtime.ts'
export type State={turns:Turn[], updated:number, version?:string}
export interface Store {
  load():Promise<State>
  save(state:State):Promise<void>
  reset():Promise<void>
}
const headers={'Cache-Control':'private, no-store'}
const error=(status:number)=>new Response(null,{status,headers})
export function handler(store:Store, publicKey:string, key:string, voice=reply){
  return async (request:Request)=>{
    if(!publicKey || !key) return error(503)
    if(!workspace(request.headers.get('authorization'),publicKey))return error(401)
    try{
      if(Number(request.headers.get('content-length'))>48000*12)return error(413)
      const pcm=Buffer.from(await request.arrayBuffer())
      if(request.method==='DELETE'){await store.reset();return error(204)}
      if(request.method!=='POST')return error(405)
      if(request.headers.get('content-type')!=='application/octet-stream')return error(415)
      if(pcm.length<12000 || pcm.length%2 || pcm.length>48000*12) return error(400)
      const state=await store.load()
      if(Date.now()-state.updated<1500)return error(429)
      const turns=Date.now()-state.updated>86400000?[]:state.turns
      const result=await voice(pcm,turns,key)
      const next=[...turns,result.turn].slice(-8)
      await store.save({turns:next,updated:Date.now(),version:state.version})
      return new Response(new Uint8Array(result.pcm),{headers:{...headers,
        'Content-Type':'application/octet-stream','Content-Length':String(result.pcm.length),
        'X-Minute-Turns':String(next.length)}})
    }catch{
      return error(502)
    }
  }
}
