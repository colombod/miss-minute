import {EventEmitter} from 'node:events'
import assert from 'node:assert/strict'
import {pairedSession} from './session.mjs'
import {spawnSync} from 'node:child_process'
const pair=spawnSync('.private/neural-overlap/target/verify',['--pipe'],{input:Buffer.alloc(3840*10)})
assert.equal(pair.status,0)
assert.equal(pair.stdout.length,12840)
const packet=i=>pair.stdout.subarray(i*1284,(i+1)*1284)
await assert.rejects(pairedSession({}),/local provider/)
let current
function create(){
  return current=Object.assign(new EventEmitter(),{socket:new EventEmitter(),close(){},send(){}})
}
for(const bad of ['gap','stale','receipt','truncated','race']){
  const session=await pairedSession({create})
  try{
    current.emit('event',{type:'session.started'})
    for(let i=0;i<5;i++){
      const v=await session.submit(packet(i),null)
      assert.equal(v.seq,i)
      assert.equal(v.epoch,0)
      assert.equal(v.decision,0)
      assert.equal(v.frame.length,960)
      assert.equal(v.flags&9,0)
    }
    if(bad==='race'){
      await Promise.all([assert.rejects(session.submit(packet(5),null),/closed/),
                         assert.rejects(session.submit(packet(6),null),/invalid/)])
    }else{
      const data={gap:packet(6),stale:packet(4),receipt:packet(5),truncated:packet(5).subarray(1)}
      await assert.rejects(session.submit(data[bad],bad==='receipt'?5:null),/invalid/)
    }
    await assert.rejects(session.submit(packet(5),null),/invalid/)
  }finally{await session.close()}
}
console.log('paired session passed: no default provider, gap, stale, future receipt, truncation and concurrent close')
