import {signCaller} from '../lib/eve-auth.mjs'
// Synthetic principals. Explicitly invoked, billable, never part of npm test.
import {begin,eveUrl} from '../lib/eve.mjs'
import {randomBytes} from 'node:crypto'
import {readFileSync,writeFileSync} from 'node:fs'
import assert from 'node:assert/strict'
const path=new URL('../../.private/eve-validation.json',import.meta.url)
const key=readFileSync(new URL('../../.private/eve-signing.token',import.meta.url),'utf8').trim()
if(process.argv[2]==='create')writeFileSync(path,JSON.stringify({
  a:randomBytes(16).toString('hex'),b:randomBytes(16).toString('hex'),color:'Amber-'+randomBytes(4).toString('hex')
}),{mode:0o600})
const {a,b,color}=JSON.parse(readFileSync(path))
const r=await fetch(eveUrl+'/eve/v1/session',{method:'POST',headers:{'Content-Type':'application/json'},body:'{}',redirect:'error'})
console.log('Anonymous',r.status)
assert.equal(r.status,401)
async function ask(id,message){
  const {delivery,session}=await begin(id,message,AbortSignal.timeout(55000),key)
  const result=await delivery.result({signal:AbortSignal.timeout(55000)})
  console.log('Result',result.status,result.error?.code,result.reply?.slice(0,160))
  assert.equal(result.status,'completed')
  return {session,answer:result.reply.toLowerCase()}
}
if(process.argv[2]==='create'){
  const {session}=await ask(a,'Please save my preferred clock theme in my profile as '+color+' for future sessions.')
  const events=[]
  for await(const e of session.stream({startIndex:0,follow:false})){
    if(e.type==='call.requested'||e.type==='call.settled')events.push([e.type,JSON.stringify(e.data).includes('save_memory')])
  }
  console.log('Tool events',events)
}
const q='What is my saved preferred clock theme? Give the exact value, or say unknown if it is absent.'
const {answer,session}=await ask(a,q)
assert.ok(answer.includes(color.toLowerCase()))
const other=await ask(b,q)
assert.ok(!other.answer.includes(color.toLowerCase()))
const stream=eveUrl+'/eve/v1/session/'+encodeURIComponent(session.state.sessionId)+'/stream?startIndex=0&follow=false'
for(const signed of [signCaller(b,key),signCaller(b,key,undefined,'stream:'+other.session.state.sessionId)]){
  const res=await fetch(stream,{headers:{authorization:'Bearer '+signed},redirect:'error'})
  console.log('Cross-session access',res.status)
  await res.body.cancel()
  assert.ok([401,403,404].includes(res.status))
}
console.log('PASS profile recovered across sessions and isolated')
