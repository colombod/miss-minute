// Reconstruct actual receipt order. The per-tag Map collapses repeated numbers.
import {readFileSync,writeFileSync} from 'node:fs'
import {SpeakerLimit} from '../../backend/lib/speech.mjs'
import {CountProgress} from '../../backend/lib/count-progress.mjs'
import assert from 'node:assert/strict'
const evidence='contracts/evidence/'
const report=JSON.parse(readFileSync(evidence+'paired-dialogue.json'))
const words=report.events.filter(([,kind])=>kind==='word')
const output=[]
const limiter=new SpeakerLimit()
const count=new CountProgress()
count.input('Count from one to fifty, one number per second.')
let cut=0
for(let i=0;i<words.length;i++){
  const [at,,key]=words[i]
  const end=words[i+1]?.[0]??report.frames
  const frames=(report.voicedPackets[key]??[]).filter(t=>t>=at&&t<end)
  if(key==='51'){
    assert.equal(frames.length,0)
    continue
  }
  assert(frames.length>0)
  const pcm=readFileSync('.private/gate-c-voice/'+key+'.pcm')
  const seen=new Set(frames.map(t=>t-at-15)) // three host frames, twelve in the virtual badge
  const spoken=/^\d+$/.test(key)
  if(spoken)count.output(key+' ')
  let energy=0,played=0,accepted=0,offered=0
  for(let offset=0;offset<pcm.length;offset+=960){
    const block=Buffer.alloc(960)
    pcm.copy(block,0,offset,offset+960)
    limiter.apply(block)
    let sum=0
    for(let n=0;n<960;n+=2)sum+=block.readInt16LE(n)**2
    const seq=at+3+offset/960
    if(spoken)count.offer(seq,3,block)
    if(sum<=480*130**2)continue
    offered++
    energy+=sum
    if(seen.has(offset/960)){
      accepted++
      played+=sum
      if(spoken)count.observe(seq+13,26)
    }
  }
  const row={key,at,offered,accepted,energyFraction:played/energy}
  if(report.cuts[cut]?.applied/20<end){
    row.prediction=count.interrupt()
    const checkpoint=report.events.filter(([,e])=>e==='checkpoint')[cut][2]
    assert.equal(row.prediction,checkpoint)
    assert.equal(count.input('Resume counting where you left off.'),checkpoint)
    cut++
  }
  output.push(row)
}
assert.equal(cut,2)
const numeric=output.filter(v=>/^\d+$/.test(v.key)).map(v=>+v.key)
const matched=report.recognized.every((v,i)=>v.result===i+1&&v.target===i+1)
const audit={numeric,matched,answers:output.filter(v=>v.key.startsWith('reply')).map(v=>v.key),
  raw51:words.some(v=>v[2]==='51'),delivered51:!!report.voicedPackets['51'],output}
console.log('interrupted',output.filter(v=>v.prediction))
writeFileSync(evidence+'paired-receipts.json',JSON.stringify(audit,null,2)+'\n',{flag:'wx'})
