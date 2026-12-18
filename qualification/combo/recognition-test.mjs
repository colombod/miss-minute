import {recognizer} from './stage/recognition.mjs'
import {convert} from './stage/lib/ima.mjs'
import {readFileSync as file} from 'node:fs'
import assert from 'node:assert/strict'
const dir='.private/gate-c-voice/'
const clips=JSON.parse(file(dir+'manifest.json'))
for(const [k,v] of Object.entries(clips))v.pcm=file(dir+k+'.pcm').toString('base64')
const report=[]
function replay(name,mic,times,expected,codec=false){
 const result={run:'combo-00000001',recognized:[],duplicates:0}
 const r=recognizer(clips,result,60)
 for(let i=0;i<mic.length/960;i++){
  const at=i*20-3540
  if(times.includes(at))r.rank(at,0)
  let frame=mic.subarray(i*960,i*960+960)
  if(codec){
   frame=convert(convert(Buffer.concat([Buffer.of(0),frame]),true),false).subarray(1)
   for(let j=0;j<960;j+=2)frame.writeInt16LE(Math.max(-32768,Math.min(32767,11*frame.readInt16LE(j))),j)
  }
  r.append(frame)
 }
 const matches=result.recognized.map(x=>x.match)
 report.push({name,codec,matches,confidence:result.recognized.map(x=>+x.confidence.toFixed(3))})
 assert.deepEqual(matches,expected,name)
}
for(const codec of [false,true]){
 replay('aborted opener',file('.private/combo/combo-mic.pcm'),[2400],[1],codec)
 replay('prior badge',file('.private/combo/pace-ready-mic.pcm'),[2400,12360,23880,33840,40500],[1,2,4,5,6],codec)
}
for(const key of [6,4,7,5,3,1,2]){
 const input=Buffer.alloc(300*960)
 file(dir+'ask'+key+'.pcm').copy(input,120*960)
 replay('same slot',input,[2400],[key],true)
}
replay('silence',Buffer.alloc(300*960),[2400],[0])
replay('other speech',file('.private/timed-wifi/speech.pcm').subarray(0,300*960),[2400],[0])
console.log(JSON.stringify(report,null,2))
