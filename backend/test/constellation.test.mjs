import test from 'node:test'
import assert from 'node:assert/strict'
import {generateKeyPairSync,sign,randomUUID,createHash} from 'node:crypto'
import {endpoint} from '../api/events.ts'
import {eventAction,heard,speech,quiet,active,sender,answer} from '../lib/events.ts'
import {route,workerAction} from '../lib/wrath.ts'
import {LiveTurns} from '../lib/live-turn.mjs'

const keys=generateKeyPairSync('ed25519')
const publicKey=keys.publicKey.export({format:'pem',type:'spki'})
const principal='a'.repeat(32)
const agents=['Envy','Wrath']
function header(agent='Envy',expires=2000000000){
  const msg='mma1.events.'+principal+'.'+agent+'.'+expires
  return 'Bearer '+msg+'.'+sign(null,Buffer.from(msg),keys.privateKey).toString('base64url')
}
const question=()=>({op:'publish',key:randomUUID(),kind:'question',text:'When should I check again?'})
test('MCP identity is signed, expiring and bound to the named agent and workspace',()=>{
  assert.deepEqual(sender(header(),publicKey,agents),{agent:'Envy',workspace:principal})
  for(const auth of [header().replace('Envy','Wrath'),header('Envy',1000000000),header('Flask'),null,
      header().replace(principal,'b'.repeat(32))])assert.equal(sender(auth,publicKey,agents),undefined)
})
test('MCP publish through offline queue, badge playback, bounded readback and status',async t=>{
  const before=process.env.MINUTE_AGENTS
  process.env.MINUTE_AGENTS=agents.join(',')
  t.after(()=>{if(before===undefined)delete process.env.MINUTE_AGENTS
    else process.env.MINUTE_AGENTS=before})
  let state={items:[]}
  const store={load:async()=>structuredClone(state),save:async q=>{state=q}}
  const api=endpoint(publicKey,id=>{assert.equal(id,principal);return store})
  async function rpc(method,params,auth=header()){
    const response=await api(new Request('https://unit.invalid/',{method:'POST',
      headers:{authorization:auth,'Content-Type':'application/json'},
      body:JSON.stringify({jsonrpc:'2.0',id:1,method,params})}))
    if(response.status!==200)return response.status
    const {result,error}=await response.json()
    return error??result
  }
  assert.equal(await rpc('initialize',{},'invalid'),401)
  assert.equal((await rpc('initialize',{})).serverInfo.name,'miss-minute')
  assert.equal((await rpc('tools/list')).tools.length,2)
  const {op,...data}=question()
  const send=args=>rpc('tools/call',{name:'minute_speak',arguments:args})
  const get=agent=>rpc('tools/call',{name:'minute_status',arguments:{key:data.key}},header(agent))
  assert.equal((await send({...data,agent:'Wrath'})).code,-32602)
  assert.match((await send(data)).content[0].text,/queued/)
  assert.match((await send(data)).content[0].text,/queued/)
  assert.equal(state.items.length,1)
  assert.equal((await send({...data,text:'replace'})).isError,true)
  assert.equal((await get('Wrath')).isError,true)
  const first=speech(state,agents)
  assert.match(first.text,/Envy asks/)
  assert.equal(speech(state,agents).key,first.key)
  assert.equal(heard(state,randomUUID(),agents),false)
  assert.equal(answer(state,first.key,'Envy','yes'),false)
  assert.ok(heard(state,first.key,agents))
  assert.equal(speech(state,agents),undefined)
  const box={events:store,load:async()=>({}),save:async()=>assert.fail()}
  const lines=[]
  const turns=new LiveTurns({route,box,log:()=>{},report:(_,line)=>lines.push(line),remember:async()=>{}})
  async function say(text,read=true){
    turns.input(text,0)
    turns.tick(2000,false)
    await new Promise(resolve=>setImmediate(resolve))
    if(read){
      turns.output(lines.at(-1),2100)
      turns.tick(4000,true)
    }
  }
  await say('Reply to Wrath, tomorrow')
  await say('Confirm reply')
  assert.equal(active(state).answer,undefined)
  await say('Reply to Envy, tomorrow',false)
  await say('Confirm reply')
  assert.equal(active(state).answer,undefined)
  await say('Reply to Envy, tomorrow')
  await say('Cancel reply')
  await say('Confirm reply')
  assert.equal(active(state).answer,undefined)
  await say('Reply to Envy, tomorrow')
  await say('Confirm reply')
  assert.deepEqual(JSON.parse((await get()).content[0].text),{state:'answered',answer:'tomorrow'})
  assert.equal((await get('Wrath')).isError,true)
  assert.equal(answer(state,data.key,'Envy','no'),false)
})
test('quiet hours, interrupted delivery, late ACK and expiry cannot reopen a question',()=>{
  const q={items:[]},first=question(),next={...question(),kind:'notice'}
  eventAction(q,'Envy',first,1)
  eventAction(q,'Wrath',next,2)
  assert.equal(speech(q,agents,400).key,first.key)
  assert.ok(heard(q,first.key,agents,600))
  assert.ok(heard(q,first.key,agents,99000))
  assert.equal(speech(q,agents,100000),undefined)
  assert.equal(answer(q,first.key,'Envy','late',120601),false)
  assert.equal(speech(q,agents,120601).key,next.key)
  assert.equal(speech(q,agents,3600002),undefined)
  assert.equal(quiet('20-08 UTC',Date.UTC(2026,1,1,21)),true)
  assert.equal(quiet('20-08 UTC',Date.UTC(2026,1,1,8)),false)
  assert.equal(quiet('07-11 UTC',Date.UTC(2026,1,1,9)),true)
  assert.equal(quiet('bad policy'),true)
})
test('named delegation binds the readback and claim to an enabled recipient; no fallback to Wrath',async()=>{
  let state={},heardId
  const box={privateRoute:true,recipients:['Envy'],load:async()=>state,save:async v=>{state=v}}
  const mic={source:'mic',current:()=>true,draft:(id,message)=>{heardId=id;assert.match(message,/Envy/) }}
  await route('Ask Envy to review the flow',box)
  assert.equal(state.job,undefined)
  await route('Ask Envy to review the flow',box,mic)
  await route('Confirm send',box,mic)
  assert.equal(state.job.phase,'draft')
  mic.heardId=heardId
  await route('Confirm send to Wrath',box,mic)
  assert.equal(state.job.phase,'draft')
  await route('Confirm send',box,mic)
  const {id,message}=state.job
  const proof={op:'claim',id,digest:createHash('sha256').update(message).digest('hex')}
  for(const args of [proof,{...proof,agents:['Wrath']}]){
    assert.equal(await workerAction(args,box),null)
    assert.equal(state.job.phase,'queued')
  }
  assert.deepEqual(await workerAction({...proof,agents},box),{id,recipient:'Envy'})
  assert.equal(await workerAction({...proof,agents},box),null)
  await workerAction({op:'finish',id,reply:'All clear.'},box)
  assert.match(await route('Agent status',box),/Envy last said/)
})

import {profilePrincipal,workspace} from '../lib/access.ts'
test('a shared Eve profile grant cannot claim the wearable or an agent identity',()=>{
  const text='mma1.profile.'+principal+'.2000000000'
  const auth='Bearer '+text+'.'+sign(null,Buffer.from(text),keys.privateKey).toString('base64url')
  assert.equal(profilePrincipal(auth,publicKey),principal)
  assert.equal(profilePrincipal(auth,publicKey,2000000000000),null)
  assert.equal(profilePrincipal(auth.replace(principal,'b'.repeat(32)),publicKey),null)
  assert.equal(profilePrincipal(header(),publicKey),null)
  assert.equal(workspace(auth,publicKey),null)
  assert.equal(sender(auth,publicKey,agents),undefined)
})
