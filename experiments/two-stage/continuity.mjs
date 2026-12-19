import {Session} from './loop.mjs'
import {Controller} from '../interrupt-control/controller.mjs'
import assert from 'node:assert/strict'
const packet=i=>Uint32Array.from({length:480},(_,j)=>480*i+j)
for(let boundary=0;boundary<=480;boundary++){
  const c=new Controller(20)
  let cursor=0
  const write=x=>{
    for(const v of x)assert.equal(v,cursor++)
    return x.length
  }
  c.offer(1,0,packet(0))
  if(boundary>=240)c.render(write)
  c.render(x=>write(x.subarray(0,boundary===480?240:boundary%240)))
  assert.equal(cursor,boundary)
  const t=c.suspect(1,c.capture())
  assert.ok(t)
  for(let i=1;i<=20;i++){
    c.offer(1,i,packet(i))
    assert.equal(c.render(write),0)
    c.capture()
  }
  assert.equal(c.decide(t,true),false)
  for(let i=0;i<42;i++)c.render(write)
  assert.equal(cursor,21*480)
}
const s=new Session()
const frame=Buffer.alloc(960,1)
for(let k=1;k<=4;k++){
  s.startOutput()
  s.output.offer(k,0,packet(0))
  const opened=s.capture(frame,true,false)
  const t=s.ticket
  assert.ok(t)
  assert.equal(s.commit(t,opened),undefined)
  await s.classify()
  s.capture(frame,false,false)
  await s.classify()
  s.capture(frame,false,false)
  await s.classify()
  assert.equal(s.commit({...t,epoch:k-1},opened+1),undefined)
  assert.ok(s.commit(t,opened+1))
  assert.equal(s.commit(t,opened+1),undefined)
  assert.equal(s.output.render(()=>240),0)
  assert.equal(s.output.offer(k,1,packet(1)),false)
  for(let i=0;i<3;i++){
    s.capture(frame,true,false)
    await s.classify()
    assert.equal(s.ticket,null)
  }
}
assert.equal(s.captures,24)
assert.equal(s.gate.tick,24)
assert.equal(s.cuts.length,4)
console.log('481 expiry boundaries, 4 injected decisions, stale, duplicate and idle events, 24 continuous input frames passed')
