import assert from 'node:assert/strict'
import {randomUUID} from 'node:crypto'
import {registerHooks} from 'node:module'
import {test} from 'node:test'

// Exercise the real HTTP handler, conditional update loop and queue reducer.
// Replace only identity and private storage. A profile reservation would fail.
const fixtures={
  'access.ts':'export const profilePrincipal=()=>null, workspace=h=>h==="fixture"?"test":null',
  'store.ts':`export function blob(path){
    if(path!=='minute/outbox/test.json')throw Error('Unexpected storage access')
    return {load:async()=>structuredClone(globalThis.queue),save:async q=>{
      globalThis.writes++
      if(globalThis.conflict){globalThis.conflict=false;globalThis.queue=q;throw Error('Conflict')}
      globalThis.queue=q
    }}
  }
  export const session=()=>{throw Error('Unexpected session')}`
}
const hook=registerHooks({resolve(specifier,ctx,next){
  const key=specifier.split('/').at(-1)
  if(Object.hasOwn(fixtures,key))
    return {shortCircuit:true,url:'data:text/javascript,'+encodeURIComponent(fixtures[key])}
  return next(specifier,ctx)
}})
const {POST}=await import('../api/inbox.ts')
hook.deregister()
const ack=async(key,authorization='fixture')=>(await POST(new Request('https://fixture.invalid/api/inbox',{
  method:'POST',headers:{authorization,'x-minute-ack':key,'content-type':'application/json'},
  body:JSON.stringify({key:randomUUID(),user:'No model call'})
}))).status

test('ACK requires authorization, a valid key and the oldest completed item',async()=>{
  const a=randomUUID(),b=randomUUID()
  globalThis.queue={items:[{key:a,text:'first'},{key:b,text:'second'}],closed:[]}
  globalThis.writes=0
  assert.equal(await ack(a,'wrong'),401)
  assert.equal(await ack(''),400)
  assert.equal(await ack('bad'),400)
  assert.equal(await ack(randomUUID()),409)
  assert.equal(await ack(b),409)
  assert.equal(globalThis.writes,0)
  assert.equal(await ack(a),204)
  assert.equal(await ack(a),204)
  assert.equal(globalThis.writes,1)
  assert.equal(globalThis.queue.items[0].key,b)
  globalThis.conflict=true
  assert.equal(await ack(b),204)
  assert.deepEqual(globalThis.queue,{items:[],closed:[a,b]})
  assert.equal(globalThis.writes,2)
})
