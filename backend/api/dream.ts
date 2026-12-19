import {reserve} from '../lib/budget.ts'
import {luna} from '../lib/meter.mjs'
import {list} from '@vercel/blob'
import {session} from '../lib/store.ts'
import {authorize,reflect,infer} from '../lib/review.mjs'
export async function POST(req:Request){
  const scope=authorize(req.headers.get('authorization'),process.env.MINUTE_EVE_SIGNING_KEY)
  if(!scope)return new Response(null,{status:401})
  let reviewed=0,failed=0
  async function review(path:string){
    try{
      const store=session(path),state=await store.load()
      if(await reflect(state.journal,async (rows:unknown[])=>{
        const finish=await reserve(path.slice('minute/work/'.length,-5),'review')
        return infer(rows,async usage=>finish([luna(usage)]))
      })){
        await store.save(state)
        reviewed++
      }
    }catch{failed++}
  }
  if(scope==='all'){
    let cursor:string|undefined
    do{
      const page=await list({prefix:'minute/work/',cursor,limit:4})
      await Promise.all(page.blobs.filter(b=>/^minute\/work\/[a-f0-9]{32}\.json$/.test(b.pathname)).map(b=>review(b.pathname)))
      cursor=page.cursor
    }while(cursor)
  }else await review('minute/work/'+scope+'.json')
  return Response.json({reviewed,failed},{status:failed?503:200})
}
