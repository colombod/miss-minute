import {test} from 'node:test'
import assert from 'node:assert/strict'
import {liveMeter} from '../lib/meter.mjs'
test('usage snapshots are cumulative and finalization is idempotent',()=>{
 const rows=[],m=liveMeter(r=>rows.push(r))
 m.start()
 for(const seconds of [15,30,30])m.observe({type:'session.usage.updated',usage:{seconds}})
 m.observe({type:'session.closed',usage:{seconds:60}})
 m.finish()
 assert.equal(rows.length,1);assert.equal(rows[0].usd,.05);assert.equal(rows[0].final,true)
})
test('disconnect retains minimum and flags an estimate',()=>{
 const rows=[],m=liveMeter(r=>rows.push(r))
 m.start();m.finish()
 assert.equal(rows[0].seconds,15);assert.equal(rows[0].final,false)
})
import {luna,mini} from '../lib/meter.mjs'
import {reserve,summary} from '../lib/budget.ts'
function memory(){
 let state={entries:[],version:0}
 return {load:async()=>structuredClone(state),save:async s=>{
   if(s.version!==state.version)throw Error('conflict')
   state=structuredClone({...s,version:s.version+1})
 }}
}
test('CAS conflict rejects before provider, held reservations persist and protect concurrency',async()=>{
 const store=memory()
 const results=await Promise.allSettled([reserve('a','live',store),reserve('b','live',store)])
 assert.equal(results.filter(x=>x.status==='fulfilled').length,1)
 for(let i=0;i<3;i++)await reserve('a','live',store)
 await assert.rejects(reserve('a','live',store))
 assert.equal(summary(await store.load(),'b').entries.length,0)
})
test('conservative failure charges, exact exhaustion, duplicate settlement and workspace isolation',async()=>{
 const store=memory()
 for(let n=0;n<10;n++){
  const finish=await reserve('a','profile',store)
  await finish([],false)
  await finish([{model:'x',usd:0}])
 }
 await assert.rejects(reserve('b','tts',store))
 assert.equal(summary(await store.load(),'b').remainingUSD,0)
})
test('per-request prices, totals and invalid usage',async()=>{
 const store=memory(),finish=await reserve('a','profile',store)
 const line=luna({inputTokens:1000,cacheReadTokens:500,cacheWriteTokens:100,outputTokens:20})
 assert.ok(Math.abs(line.usd-.00008)<1e-12)
 await finish([line])
 const s=summary(await store.load(),'a')
 assert.equal(s.estimatedUSD['feature/profile'],line.usd)
 assert.equal(s.estimatedUSD['model/gpt-6-luna'],line.usd)
 assert.throws(()=>luna({inputTokens:1,outputTokens:-1}))
 assert.equal(mini({input_token_details:{text_tokens:100,audio_tokens:0},output_token_details:{text_tokens:0,audio_tokens:0}}).usd,.00006)
})
