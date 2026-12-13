import {test} from 'node:test'
import assert from 'node:assert/strict'
import {createHash,generateKeyPairSync,sign} from 'node:crypto'
import {workspace} from '../lib/access.ts'
import {workerWorkspace,workerAction,route} from '../lib/wrath.ts'

function box(){
  let data={}
  return {privateRoute:true,load:async()=>data,save:async s=>{
    if(data.version!==s.version)throw Error('conflict')
    data={job:s.job,version:String(Number(s.version||0)+1)}
  }}
}
test('only signed worker credentials can claim and only device credentials can speak',()=>{
  const keys=generateKeyPairSync('ed25519')
  const key=keys.publicKey.export({format:'pem',type:'spki'})
  const id='a'.repeat(32)
  function token(role){
    const data='mma1.'+role+'.'+id
    return 'Bearer '+data+'.'+sign(null,Buffer.from(data),keys.privateKey).toString('base64url')
  }
  const device=token('miss-minute'),worker=token('worker-wrath')
  assert.equal(workerWorkspace(worker,key),id)
  assert.equal(workerWorkspace(device,key),null)
  assert.equal(workspace(worker,key),null)
  assert.equal(workerWorkspace(worker.replace(id,'b'.repeat(32)),key),null)
})
test('voice discovery, no implicit handoff, only Wrath and separate confirmation',async()=>{
  const b=box()
  assert.match(await route('Who can I hand off to?',b),/only connected agent/)
  for(const s of ['Ask Flask to do it','I heard Ask Wrath go','Confirm send','send to Envy','What is the time?']){
    await route(s,b)
    assert.equal((await b.load()).job,undefined)
  }
  await route('Ask Wrath, clock ready?',b)
  assert.equal(await workerAction({op:'claim'},b),null)
  await route('yes',b)
  assert.equal((await b.load()).job.phase,'draft')
  await route('Confirm send.',b)
  const id=(await b.load()).job.id
  const proof={op:'claim',id,digest:createHash('sha256').update('clock ready?').digest('hex')}
  for(const fake of [{op:'claim'},{...proof,id:'wrong'},{...proof,digest:'wrong'}])
    assert.equal(await workerAction(fake,b),null)
  const job=await workerAction(proof,b)
  assert.deepEqual(job,{id})
  assert.equal(await workerAction({op:'claim'},b),null)
  await assert.rejects(workerAction({op:'finish',id:'other',reply:'fake'},b))
  await workerAction({op:'finish',id:job.id,reply:'Ready.'},b)
  assert.match(await route('Wrath status.',b),/Ready/)
  assert.match(await route('RAF status',b),/Ready/)
  assert.match(await route('Agent status',b),/Ready/)
  await route('Confirm send',b)
  assert.equal(await workerAction({op:'claim'},b),null)
})
test('expire, cancel or claim once under contention',async()=>{
  const b=box()
  await route('Tell Rath: hello',b)
  ;(await b.load()).job.at-=121000
  await route('Confirm send',b)
  assert.equal(await workerAction({op:'claim'},b),null)
  await route('Ask my agent to reply',b)
  await route('Confirm send',b)
  await route('Cancel',b)
  assert.equal(await workerAction({op:'claim'},b),null)
  await route('Ask Wrath to reply',b)
  await route('Confirm send',b)
  const {job}=await b.load()
  const proof={op:'claim',id:job.id,digest:createHash('sha256').update(job.message).digest('hex')}
  const claims=await Promise.allSettled([workerAction(proof,b),workerAction(proof,b)])
  assert.equal(claims.filter(c=>c.status==='fulfilled'&&c.value).length,1)
  assert.match(await route('Cancel',b),/cannot stop/)
})

test('refuse confirmation while the tailnet is unconfigured',async()=>{
  const b=box()
  b.privateRoute=false
  await route('Ask Wrath to reply',b)
  assert.match(await route('Confirm send',b),/offline/)
  assert.equal((await b.load()).job.phase,'draft')
})
