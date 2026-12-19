import {ledger,summary} from '../lib/budget.ts'
import {list} from '@vercel/blob'
import {workspace} from '../lib/access.ts'
import {publicKey} from '../lib/paired.ts'
import {blob} from '../lib/store.ts'
export async function GET(req:Request){
  const id=workspace(req.headers.get('authorization'),publicKey)
  const headers={'Cache-Control':'private, no-store'}
  if(!id)return new Response(null,{status:401,headers})
  const q=new URL(req.url).searchParams
  const day=q.get('day')??new Date().toISOString().slice(0,10)
  if(!/^\d{4}-\d{2}-\d{2}$/.test(day))return new Response(null,{status:400,headers})
  const prefix='minute/usage/'+id+'/'+day+'/'
  const page=await list({prefix,limit:40,cursor:q.get('cursor')??undefined})
  const entries=await Promise.all(page.blobs.filter(x=>x.pathname.startsWith(prefix)).map(async x=>{
    const {version,...row}=await blob<Record<string,unknown>>(x.pathname,()=>({})).load()
    return {key:x.pathname.slice(prefix.length),...row}
  }))
  return Response.json({budget:summary(await ledger().load(),id),day,entries,next:page.cursor??null,scope:'Recorded gateway usage only. USD estimates exclude unreported tools and external services.'},{headers})
}
