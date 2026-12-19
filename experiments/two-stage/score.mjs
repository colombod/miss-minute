import {readFileSync} from 'node:fs'
import assert from 'node:assert/strict'
import {Session} from './loop.mjs'
const manifest=JSON.parse(readFileSync('experiments/interrupt-control/fixtures.json'))
const rows=JSON.parse(readFileSync(0,'utf8'))
assert.deepEqual(rows.map(x=>x.name),manifest.map(x=>x.name))
function inputs(name){
  if(name.startsWith('ask')){
    const pcm=Buffer.alloc(480000)
    const clip=readFileSync('.private/gate-c-voice/'+name+'.pcm')
    for(let i=0;i<clip.length;i+=2)pcm.writeInt16LE(Math.round(clip.readInt16LE(i)/11),96000+i)
    return {pcm,flags:Buffer.alloc(500)}
  }
  const base='.private/duplex-research/fd-'+name
  return {pcm:readFileSync(base+'.pcm'),flags:readFileSync(base+'.events')}
}
async function replay({name,edges}){
  const {pcm,flags}=inputs(name)
  assert.equal(pcm.length,480000)
  assert.equal(flags.length,500)
  const rising=new Set(edges.map(ms=>Math.ceil(ms/20)))
  const s=new Session(),c=s.output
  let cursor=0,deadline=1,peak=0,total=0
  const offer=()=>{
    const base=480*c.next
    const packet=Uint32Array.from({length:480},(_,i)=>base+i)
    assert.ok(c.offer(c.epoch,c.next,packet))
  }
  const sink=(x,epoch)=>{
    assert.equal(epoch,c.epoch)
    assert.ok(!s.listening&&!s.ticket)
    for(const v of x)assert.equal(v,cursor++)
    total+=x.length
    return x.length
  }
  // 500 source frames and a silent tail for classifier and ticket expiry.
  for(let i=1;i<=525;i++){
    if(i===deadline){
      s.startOutput()
      cursor=0
      for(let j=0;j<12;j++)offer()
    }
    if(!s.listening)offer()
    peak=Math.max(peak,c.queue.length)
    const data=i<=500?pcm.subarray((i-1)*960,i*960):Buffer.alloc(960)
    assert.equal(s.capture(data,rising.has(i),!!(flags[i-1]&4)),i)
    const before=c.epoch
    await s.classify()
    if(before!==c.epoch){
      assert.ok(s.listening)
      assert.equal(c.queue.length,0)
      deadline=i+150
    }
    c.render(sink);c.render(sink)
    assert.equal(c.queue.length*480-c.offset,c.next*480-(s.listening?0:cursor))
  }
  assert.equal(s.captures,525)
  assert.equal(s.gate.tick,525)
  assert.equal(s.batch.length,0)
  assert.equal(s.ticket,null)
  return {name,edges,vetoed:s.vetoed,pauses:s.pauses,cuts:s.cuts,expired:s.expired,
    refused:c.refused,captures:s.captures,peak,submitted:total}
}
function grade(row,item){
  const expected=item.onsets.map(v=>v||2000)
  const delays=expected.map(t=>{
    const p=row.pauses.find(x=>x.at>=t&&x.at<t+300)
    const cut=p&&row.cuts.find(x=>x.id===p.id)
    return {onset:t,stop:p?p.at-t:null,confirmed:cut?cut.at-t:null,
      retained:!!cut&&cut.contiguous&&cut.nonempty&&cut.first<=t/20+1&&cut.last===cut.at/20}
  })
  const passed=row.pauses.length===expected.length&&row.cuts.length===expected.length&&
    !row.refused&&!row.expired.length&&delays.every(d=>d.retained&&d.confirmed-d.stop<400)
  return {...row,delays,passed}
}
const results=[]
for(const [i,row] of rows.entries())results.push(grade(await replay(row),manifest[i]))
console.log(JSON.stringify(results))
