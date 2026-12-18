import {recognizer} from './stage/recognition.mjs'
import {readFileSync as file} from 'node:fs'
import assert from 'node:assert/strict'
const dir='.private/gate-c-voice/'
const clips=JSON.parse(file(dir+'manifest.json'))
for(const [k,v] of Object.entries(clips))v.pcm=file(dir+k+'.pcm').toString('base64')
const mic=file(new URL('mic-private.pcm',import.meta.url))
const a={recognized:[],duplicates:0},b={recognized:[],duplicates:0}
const old=recognizer(clips,a,0),updated=recognizer(clips,b,60)
const times=[2400,12360,23880,33840,40500]
for(let i=0;i<mic.length/960;i++){
 const at=i*20-3540
 for(const x of [old,updated]){
  if(times.includes(at))x.rank(at,0)
  x.append(mic.subarray(i*960,i*960+960))
 }
}
console.log(JSON.stringify({old:a.recognized,updated:b.recognized}))
assert.deepEqual(b.recognized.map(r=>r.match),[1,2,4,5,6])
assert(b.recognized.every(r=>r.confidence>=10))
