// Pure local provider and recognition loop. Also save the counterfactual
// downlink after limiter and IMA coding, with neither interruption applied.
import {readFileSync as file,writeFileSync as save} from 'node:fs'
import {createHash} from 'node:crypto'
import assert from 'node:assert/strict'
import {conversation} from '../.private/flow-wifi/stage/conversation.mjs'
import {convert} from '../.private/flow-wifi/stage/lib/ima.mjs'
import {unpack} from '../.private/flow-wifi/stage/lib/wire.mjs'
import {SpeakerLimit} from '../.private/flow-wifi/stage/lib/speech.mjs'
import {setTimeout as wait} from 'node:timers/promises'
const home='.private/flow-wifi/',clips='.private/gate-c-voice/'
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
for(const start of [65,414]){
 const limit=new SpeakerLimit(),out=[]
 for(let j=start;j<start+450;j++){
  const b=Buffer.from(speech.subarray(j*960,(j+1)*960))
  limit.apply(b)
  out.push(convert(encoded(b),false).subarray(1))
 }
 expected[start]=out
 save(home+start+'.pcm',Buffer.concat(out))
}
const res={run:'flow-00000000',events:[],duplicates:0,late:0,recognized:[]}
const agent=conversation(JSON.stringify(manifest),res,0,speech)
const input=Buffer.alloc(2400*960),flags=[]
for(const [at,key] of [[120,1],[618,2],[1194,4],[1692,5],[2025,3]])file(clips+'ask'+key+'.pcm').copy(input,at*960)
const start=performance.now()
for(let n=0;n<2400;n++){
 if(n%3===0)await wait(Math.max(0,start+n*20-performance.now()))
 const age=flags[n-10]&1?10:0
 const frame=convert(Buffer.concat([Buffer.of(age),input.subarray(n*960,n*960+960)]),true)
 frame[243]|=(n===643||n===1717?1:8)<<4
 const [{control,pcm,evidence}]=unpack(frame,true,true,true)
 const [f,a]=agent.step(Buffer.concat([Buffer.of(control&255),pcm]),undefined,control,evidence)
 flags.push(f)
 for(const [t,k] of [[300,65],[1374,414]])if(n>=t+300&&n<t+343){
  assert(f&32&&f&1)
  assert(convert(encoded(a),false).subarray(1).equals(expected[k][n-t]))
 }
 if(n%3===2)await agent.classified()
}
await agent.close()
console.log(res.events)
assert.deepEqual(res.events.filter(x=>x[1]==='input').map(x=>x[2]),[1,2,4,5,3])
assert.equal(flags.filter(x=>x&8).length,2)
assert.equal(flags.filter(x=>x&64).length,5)
console.log('PASS')
