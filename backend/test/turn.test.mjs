import {test} from 'node:test'
import assert from 'node:assert/strict'
import {handler} from '../lib/turn.ts'
import {generateKeyPairSync,sign} from 'node:crypto'
const {privateKey,publicKey}=generateKeyPairSync('ed25519')
const secret=publicKey.export({format:'pem',type:'spki'})
import {workspace} from '../lib/access.ts'
function mint(id){
  const data='mma1.miss-minute.'+id
  return 'Bearer '+data+'.'+sign(null,Buffer.from(data),privateKey).toString('base64url')
}
const tokenA=mint('a'.repeat(32))
function request(length=18000,token=secret,method='POST'){
  return new Request('https://test/api/turn',{method,headers:{authorization:token===secret?tokenA:'bad',
      'content-type':'application/octet-stream'},body:Buffer.alloc(length)})
}
test('workspace is bound to the signed token',()=>{
  const tokenB=mint('b'.repeat(32))
  assert.equal(workspace(tokenA,secret),'a'.repeat(32))
  assert.equal(workspace(tokenB,secret),'b'.repeat(32))
  assert.equal(workspace(tokenA.replace('a'.repeat(32),'b'.repeat(32)),secret),null)
  assert.equal(workspace(tokenA.replace('miss-minute','other-agent'),secret),null)
  assert.equal(workspace(tokenA+'x',secret),null)
})
function setup(){
  let data={turns:[],updated:0}
  const store={load:async()=>data,save:async s=>{data=s},reset:async()=>{data={turns:[],updated:0}}}
  const voice=async(pcm,history)=>({pcm:Buffer.from([1,2]),turn:{user:'hi',assistant:'count '+history.length}})
  return {store,run:handler(store,secret,'test',voice)}
}
test('rejects unauthorized and malformed audio',async()=>{
  const {run,store}=setup()
  for(const [req,status] of [[request(18000,'bad'),401],[request(1),400],[request(12001),400],[request(576002),400]])
    assert.equal((await run(req)).status,status)
  assert.equal((await store.load()).turns.length,0)
})
test('restores context, caps history, resets and expires it',async()=>{
  const {run,store}=setup()
  for(let n=0;n<10;n++){
    const response=await run(request())
    assert.equal(response.status,200)
    assert.equal((await store.load()).turns.at(-1).assistant,'count '+Math.min(n,8))
    assert.equal(response.headers.get('x-minute-turns'),String(Math.min(n+1,8)))
    assert.equal((await run(request())).status,429)
    ;(await store.load()).updated-=2000
  }
  ;(await store.load()).updated=0
  await run(request())
  assert.equal((await store.load()).turns.length,1)
  assert.equal((await run(request(0,secret,'DELETE'))).status,204)
  assert.equal((await store.load()).turns.length,0)
})
test('fails closed on missing key, failed upstream and failed persistence',async()=>{
  const {store,run}=setup()
  assert.equal((await handler(store,secret,'')(request())).status,503)
  const fail=async()=>{throw Error('secret')}
  assert.equal((await handler(store,secret,'key',fail)(request())).status,502)
  store.save=fail
  assert.equal((await run(request())).status,502)
})
