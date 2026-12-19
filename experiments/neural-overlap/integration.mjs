import {readFileSync,writeFileSync} from 'node:fs'
import {EventEmitter} from 'node:events'
import {performance} from 'node:perf_hooks'
import assert from 'node:assert/strict'
import {liveConversation} from '../../backend/lib/live.mjs'
import {LocalFront,NeuralGate} from './adapter.mjs'

const root='.private/neural-overlap/holdout/'
const plan=JSON.parse(readFileSync(root+'plan.json'))
const now=Date.now
const worker=new LocalFront(process.env.FRONT_PYTHON??'.private/neural-overlap/run')
const elapsed=[]
async function session({id,frames},kind){
  const pair=readFileSync(root+id+'-'+kind+'.raw')
  assert.equal(pair.length,frames*1280)
  const gate=new NeuralGate()
  let tick=0,current,previous=0
  const connections=[],cuts=[],decisions=[],drains=[]
  Date.now=()=>100000+tick*20
  function create(){
    const n=connections.length
    const ws=Object.assign(new EventEmitter(),{
      socket:new EventEmitter(),n,received:[],started:false,
      readyAt:n===0?0:tick+(n===1?42:60),
      close(){},send(message){
        if(message.type==='session.input_audio.append'){
          assert.equal(current,this)
          assert(this.started)
          this.received.push(Buffer.from(message.audio,'base64'))
        }
      },emitDelta(k,delta){this.emit('event',{type:'session.'+k,delta})}
    })
    connections.push(ws)
    return current=ws
  }
  worker.reset()
  const agent=liveConversation({gate,create,duplex:true,adaptive:true,lab:true,
    send:async()=>({}),log:t=>{if(t==='handoff drained')drains.push(tick*20)}})
  for(tick=0;tick<frames;tick++){
    const block=pair.subarray(tick*1280,(tick+1)*1280)
    if(!current.started&&tick>=current.readyAt){
      current.started=true
      current.emitDelta('started')
      current.emitDelta('input_transcript.delta','Continue.')
    }
    // A prerecorded room cannot react to a virtual cut. Start a new
    // mock reply after the caller has had 2.5 seconds to finish.
    if(!cuts.length||tick*20-cuts.at(-1)>2500){
      const response=Buffer.alloc(960)
      for(let j=0;j<480;j++)response.writeInt16LE(block.readInt16LE(640+2*Math.floor(j*2/3)),2*j)
      current.emitDelta('output_audio.delta',response.toString('base64'))
    }
    const start=performance.now()
    const {decision,audio}=await worker.push(tick,block)
    elapsed.push(performance.now()-start)
    if(decision)decisions.push(decision)
    gate.onset=!!decision
    const control=previous&1?2:0
    const [flags]=agent.step(Buffer.concat([Buffer.of(control),audio]),undefined,control,0)
    assert(!(flags&4),'unexpected end')
    if(flags&8)cuts.push((tick+1)*20)
    previous=flags
  }
  await agent.close()
  Date.now=now
  assert.equal(connections.length,cuts.length+1)
  for(const c of connections.slice(1)){
    writeFileSync(root+id+'-'+kind+'-out-'+c.n+'.pcm',Buffer.concat(c.received),{mode:0o600,flag:'wx'})
  }
  return {cuts,decisions,drains,forwarded:connections.map(c=>c.received.length)}
}
const report=[]
try{
  await worker.ready()
  writeFileSync(root+'integration-start',String(Date.now()),{flag:'wx'})
  for(const row of plan){
    const control=await session(row,'control')
    const overlap=await session(row,'overlap')
    report.push({...row,control,overlap})
    console.log(row.id,'complete')
  }
  elapsed.sort((x,y)=>x-y)
  const timing=Object.fromEntries([.5,.95,.99,1].map(q=>[q,elapsed[Math.ceil(q*elapsed.length)-1]]))
  writeFileSync('contracts/evidence/neural-handoff.json',JSON.stringify({report,timing,
    frames:elapsed.length,over20:elapsed.filter(v=>v>=20).length},null,2)+'\n',{flag:'wx'})
}finally{Date.now=now;await worker.finish()}
