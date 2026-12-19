import {readFileSync} from 'node:fs'
import assert from 'node:assert/strict'
import {CountProgress} from '../../backend/lib/count-progress.mjs'
import {unpack} from '../../backend/lib/wire.mjs'

const source=readFileSync('.private/live-three/reply.s16')
const events=unpack(readFileSync(0),true,true,true)
const count=new CountProgress()
count.input('Count from one to fifty, one number per second.')
let next=0,base=0
for(const [from,to,start,end] of [[8000,14820,1,6],[25500,31700,7,11],[42000,102000,12,51]]){
  if(start>1)assert.equal(count.input('Resume counting'),start)
  count.output(Array.from({length:end-start+1},(_,i)=>start+i).join(' '))
  const frames=(to-from)/20
  let stop,rendered=0,maxAge=0,previous=0
  for(let i=0;i<frames+20;i++){
    const seq=base+i
    const {control}=events[next++]
    // A write accepted on this tick can only be credited on the next capture.
    count.observe(seq,previous)
    previous=control
    const age=control>>>1
    maxAge=Math.max(maxAge,age)
    if(age){
      assert.equal(i+1-age,rendered++)
    }
    const pcm=Buffer.alloc(960)
    if(count.boundary(seq)){stop??=from+i*20;continue}
    if(i<frames){
      const offset=(from/20+i)*480
      for(let j=0;j<480;j++)pcm.writeInt16LE(source.readInt16LE(offset+(j>>1)*2),2*j)
    }
    count.offer(seq,3,pcm)
  }
  count.observe(base+frames+20,previous)
  assert.equal(rendered,frames)
  assert.equal(maxAge,21)
  if(end<50){
    assert.equal(stop,undefined)
    const resume=count.interrupt()
    assert.equal(resume,end+1)
    count.input('Question')
    count.output('Answer')
    console.log({rendered,maxAge,resume})
  }else{
    assert.ok(stop>=99420&&stop<100500)
    console.log({rendered,maxAge,stop})
  }
  base+=frames+21
}
assert.equal(next,events.length)
