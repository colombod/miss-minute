import {Controller} from './controller.mjs'
import assert from 'node:assert/strict'
const packet=i=>Uint32Array.from({length:480},(_,j)=>480*i+j)
for(const [window,ticks] of [[10,800],[63,800],[10,5000]]){
  const c=new Controller(window)
  let written=0,peak=0,holds=0
  const send=()=>c.offer(1,c.next,packet(c.next))
  const sink=x=>{
    for(const sample of x)assert.equal(sample,written++)
    return x.length
  }
  for(let i=0;i<12;i++)send()
  for(let i=0;i<ticks;i++){
    assert.equal(c.capture(),i+1)
    if(i%200===0&&c.suspect(1,c.tick))holds++
    send()
    peak=Math.max(peak,c.queue.length)
    c.render(sink);c.render(sink)
  }
  for(let i=0;i<310&&c.queue.length;i++){c.capture();c.render(sink);c.render(sink)}
  assert.equal(written,(12+ticks)*480)
  assert.ok(peak<=240)
  assert.equal(holds,Math.min(ticks/200,Math.floor(228/window)))
  assert.equal(c.refused,ticks/200-holds)
  console.log({window,ticks,holds,refused:c.refused,peak,written})
}
for(let boundary=0;boundary<=480;boundary++){
  const c=new Controller()
  c.capture()
  c.offer(1,0,packet(0))
  const out=[]
  const sink=x=>{out.push(...x);return x.length}
  if(boundary>=240)c.render(sink)
  c.render(x=>sink(x.subarray(0,boundary===480?240:boundary%240)))
  const t=c.suspect(1,1)
  assert.equal(c.render(sink),0)
  assert.equal(out.length,boundary)
  assert.ok(c.decide(t,false))
  assert.equal(c.suspect(1,1),null)
  c.render(sink);c.render(sink)
  assert.deepEqual(out,[...packet(0)])
  c.offer(1,1,packet(1))
  const next=c.suspect(1,c.capture())
  assert.equal(c.decide(t,true),false)
  for(let i=0;i<9;i++)assert.equal(c.suspect(1,c.capture()),null)
  assert.ok(c.suspect(1,c.capture()))
  assert.equal(c.decide(next,true),false)
  assert.ok(c.pending)
  assert.equal(c.decide({...c.pending,epoch:0},true),false)
  assert.ok(c.decide(c.pending,true))
  assert.equal(c.offer(1,2,packet(2)),false)
  assert.equal(c.render(sink),0)
  assert.ok(c.offer(2,0,packet(9)))
  assert.equal(c.render(sink),240)
  assert.equal(out[480],4320)
  assert.equal(c.capture(),13)
}
for(const broken of [()=>undefined,()=>241,()=>{throw Error()}]){
  const c=new Controller()
  c.offer(1,0,packet(0))
  assert.throws(()=>c.render(broken),/unknown write/)
  assert.equal(c.render(x=>x.length),0)
  assert.equal(c.capture(),1)
}
const full=new Controller()
for(let i=0;i<240;i++)full.offer(1,i,packet(i))
assert.throws(()=>full.offer(1,240,packet(240)),/overrun/)
assert.equal(full.queue.length,240)
console.log('481 partial boundaries, stale decisions, expiry, epoch fence and terminal faults passed')
