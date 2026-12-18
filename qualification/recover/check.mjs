// Pure local provider and recognition loop. Also save the counterfactual
// downlink after limiter and IMA coding, with neither interruption applied.
import {readFileSync as file,writeFileSync as save} from 'node:fs'
import {createHash} from 'node:crypto'
import assert from 'node:assert/strict'
import {conversation} from './stage/conversation.mjs'
import {convert} from './stage/lib/ima.mjs'
import {unpack} from './stage/lib/wire.mjs'
import {SpeakerLimit} from './stage/lib/speech.mjs'
import {setTimeout as wait} from 'node:timers/promises'
const home='.private/timed-wifi/',clips='.private/gate-c-voice/'
const speech=file(home+'speech.pcm')
const sha=b=>createHash('sha256').update(b).digest('hex')
assert.equal(sha(speech),'fa9ce3b42a00ec759faf772770d8d4dadfe7630c8d98ee7e927de3118f29ad47')
const manifest=JSON.parse(file(clips+'manifest.json'))
for(const [k,v] of Object.entries(manifest)){
 const b=file(clips+k+'.pcm')
 assert.equal(sha(b),v.sha)
 v.pcm=b.toString('base64')
}
const encoded=b=>convert(Buffer.concat([Buffer.of(3),b]),true)
const expected={}
for(const start of [345,694]){
 const limit=new SpeakerLimit(),out=[]
 for(let j=start;j<start+150;j++){
  const b=Buffer.from(speech.subarray(j*960,(j+1)*960))
  limit.apply(b)
  out.push(convert(encoded(b),false).subarray(1))
 }
 expected[start]=out
 save(new URL(start+'.pcm',import.meta.url),Buffer.concat(out))
 for(const frame of out.slice(34,75)){
   for(let j=0;j<960;j+=480){
     let ss=0
     for(let i=j;i<j+480;i+=2)ss+=frame.readInt16LE(i)**2
     assert(Math.sqrt(ss/240)>65)
   }
 }
}
let clock=Date.now();Date.now=()=>clock
for(const lag of [30,76]){
const res={run:'recover-00000000',events:[],duplicates:0,late:0,recognized:[]}
const agent=conversation(JSON.stringify(manifest),res,0,speech)
const packets=[]
const input=Buffer.alloc(5400*960),flags=[]
for(const [at,key] of [[120,1],[635+lag,2],[1194,4],[1709+lag,5],[2100,6]])file(clips+'ask'+key+'.pcm').copy(input,(at+12)*960)
for(let n=0;n<5400;n++){
 clock+=20
 const age=flags[n-lag]&1?lag:0
 const frame=convert(Buffer.concat([Buffer.of(age),input.subarray(n*960,n*960+960)]),true)
 frame[243]|=(n===657+lag||n===1731+lag?1:8)<<4
 const [{control,pcm,evidence}]=unpack(frame,true,true,true)
 const [f,a]=agent.step(Buffer.concat([Buffer.of(control&255),pcm]),undefined,control,evidence)
 flags.push(f);packets.push(a)
 for(const [t,k] of [[600,345],[1674,694]])if(n>=t+10&&n<t+Math.min(85,57+lag)){
  assert(f&32&&f&1,'missing drive '+n)
  assert(convert(encoded(a),false).subarray(1).equals(expected[k][n-t]),'drive mismatch '+n)
 }
 if(n%3===2)await agent.classified()
}
await agent.close()
const values=k=>res.events.filter(e=>e[1]===k).map(e=>e[2])
assert.deepEqual(values('checkpoint'),[7,13])
assert.deepEqual(values('word').filter(k=>/^\d+$/.test(k)).map(Number),Array.from({length:50},(_,i)=>i+1))
assert.deepEqual(values('word').filter(k=>k.startsWith('reply')),['reply2','reply5'])
assert.deepEqual(res.events.filter(x=>x[1]==='input').map(x=>x[2]),[1,2,4,5,6])
assert.equal(flags.filter(x=>x&8).length,3)
assert.equal(values('fault').length,1)
assert.equal(values('resumeAudio').length,1)
assert.deepEqual(values('epoch'),[0,1,2])
const shift=40+values('resumeAudio')[0]
console.log('resume',lag,shift,res.events.filter(e=>e[1]==='fault'||e[1]==='resumeAudio'))
for(const [t,k,key] of res.events){
 if(k!=='word'||!(Number(key)>=45))continue
 const clip=file(clips+key+'.pcm')
 for(let j=0;j<clip.length;j+=960){
  const at=t+3+shift+j/960
  const raw=clip.subarray(j,j+960)
  if(!Array.from(new Int16Array(raw.buffer,raw.byteOffset,raw.length/2)).some(x=>Math.abs(x)>65))continue
  assert(flags[at]&1,'missing '+key+' at '+at)
  let dot=0,xx=0,yy=0
  for(let i=0;i<raw.length;i+=2){
    const x=raw.readInt16LE(i),y=packets[at].readInt16LE(i)
    dot+=x*y;xx+=x*x;yy+=y*y
  }
  assert(dot/Math.sqrt(xx*yy)>.95,'wrong PCM '+key+' at '+at)
 }
}
assert.equal(flags.filter(x=>x&64).length,6)
console.log('PASS',lag)
}
