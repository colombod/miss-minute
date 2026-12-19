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

test('Responses cache writes are split by retention, including long-context calls',()=>{
 const u={input_tokens:1000,output_tokens:100,input_tokens_details:{cached_tokens:200,cache_write_tokens:400,
   cache_write_tokens_details:{ttl_30m_tokens:300,ttl_12h_tokens:100}},output_tokens_details:{reasoning_tokens:70}}
 const line=luna(u)
 assert.equal(line.write,400)
 assert.equal(line.write30m,300)
 assert.equal(line.write12h,100)
 assert.equal(line.reasoning,70)
 assert.ok(Math.abs(line.usd-0.0001545)<1e-12)
 assert.ok(Math.abs(luna({...u,input_tokens:273000}).usd-0.054684)<1e-12)
 u.input_tokens_details.cache_write_tokens=401
 assert.throws(()=>luna(u))
})
test('mixed audio and text input retains the two cached tariffs and rejects inconsistent totals',()=>{
 const u={input_tokens:150,output_tokens:30,input_token_details:{text_tokens:100,audio_tokens:50,
   cached_tokens:30,cached_tokens_details:{text_tokens:10,audio_tokens:20}},output_token_details:{text_tokens:10,audio_tokens:20}}
 const row=mini(u)
 assert.equal(row.cachedText,10)
 assert.equal(row.cachedAudio,20)
 assert.equal(row.usd,0.0007846)
 assert.throws(()=>mini({...u,input_tokens:151}))
 assert.throws(()=>mini({...u,input_token_details:{...u.input_token_details,cached_tokens:31}}))
})
test('a malformed last snapshot cannot discount an open voice request',()=>{
 const lines=[],m=liveMeter(line=>lines.push(line),()=>0)
 m.start()
 m.observe({type:'session.closed',usage:{seconds:15,paused_seconds:16}})
 assert.equal(lines[0].final,false)
 assert.equal(lines[0].usd,.0125)
})

import {meteredTurn} from '../lib/metered-turn.ts'
test('one-turn admission blocks provider work and accounts partial usage on failure',async()=>{
 const store=memory(),pcm=Buffer.alloc(48000)
 let calls=0
 const provider=async(...args)=>{
   calls++
   args[6]({input_token_details:{text_tokens:100,audio_tokens:0},output_token_details:{text_tokens:0,audio_tokens:1}})
   throw Error('disconnected')
 }
 const closed=meteredTurn('a',undefined,async()=>{throw Error('conflict')},provider)
 await assert.rejects(closed(pcm,[],'test'),/budget_unavailable/)
 assert.equal(calls,0)
 const turn=meteredTurn('a',undefined,(id,feature)=>reserve(id,feature,store),provider)
 await assert.rejects(turn(pcm,[],'test'),/disconnected/)
 const [row]=(await store.load()).entries
 assert.equal(row.charge,row.reserved)
 assert.deepEqual(row.lines.map(x=>x.model),['gpt-realtime-2.1-mini','gpt-realtime-whisper'])
 assert.equal(row.lines[1].final,false)
 assert.equal(calls,1)
})

import {EventEmitter} from 'node:events'
import {liveConversation} from '../lib/live.mjs'
test('a late close on a retired socket cannot release the voice reservation',async()=>{
 const rows=[],sockets=[]
 const live=liveConversation({onUsage:row=>rows.push(row),create:()=>{
   const ws=Object.assign(new EventEmitter(),{socket:Object.assign(new EventEmitter(),{readyState:1}),send(){},close(){}})
   sockets.push(ws)
   return ws
 },send:async()=>({}),log:()=>{},box:{},lab:true})
 sockets[0].socket.emit('open')
 sockets[0].emit('event',{type:'session.started'})
 live.step(Buffer.concat([Buffer.of(1),Buffer.alloc(960)]))
 sockets[1].socket.emit('open')
 sockets[1].emit('event',{type:'session.closed',usage:{seconds:20}})
 await live.close()
 live.finishUsage()
 sockets[0].socket.emit('close')
 assert.deepEqual(rows.map(x=>[x.connection,x.final]),[[2,true],[1,false]])
 const store=memory(),finish=await reserve('a','live',store)
 await finish(rows)
 assert.equal((await store.load()).entries[0].charge,600000)
})
test('partial settlements retain a visible hold, survive reload and cannot leak another workspace',async()=>{
 const store=memory(),finish=await reserve('a','turn',store)
 await finish([{model:'x',usd:.04},{model:'x',usd:.02}],false)
 const s=summary(await store.load(),'a'),row=s.entries[0]
 assert.equal(row.status,'held')
 assert.equal(s.remainingUSD,9.5)
 assert.equal(new Set(row.lines.map(x=>x.requestId)).size,2)
 assert.equal(s.estimatedUSD['execution/'+row.execution],.06)
 assert.deepEqual(summary(await store.load(),'b').estimatedUSD,{})
 const bad={load:async()=>({entries:[{charge:-1}]}),save:async()=>assert.fail()}
 await assert.rejects(reserve('a','turn',bad),/Invalid budget record/)
})
test('recovery usage has a separate feature and shares the Live session hold',async()=>{
 const store=memory(),finish=await reserve('a','live',store)
 await finish([{model:'gpt-live-1.1',usd:.05,final:true},
               {model:'gpt-realtime-2.1-mini',feature:'recovery',usd:.001,final:true}])
 const s=summary(await store.load(),'a'),row=s.entries[0]
 assert.equal(s.estimatedUSD['feature/live'],.05)
 assert.equal(s.estimatedUSD['feature/recovery'],.001)
 assert.equal(s.estimatedUSD['session/'+row.id],.05+.001)
 assert.equal(row.reserved,600000)
 assert.equal(row.status,'settled')
})
