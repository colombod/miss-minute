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
const res={run:'pace-00000000',events:[],duplicates:0,late:0,recognized:[]}
const agent=conversation(JSON.stringify(manifest),res,0,null)
const input=Buffer.alloc(5400*960),flags=[]
for(const [at,key] of [[120,1],[627,2],[1194,4],[1701,5],[2025,6]])file(clips+'ask'+key+'.pcm').copy(input,(at+12)*960)
let clock=Date.now();Date.now=()=>clock
for(let n=0;n<5400;n++){
 clock+=20
 const age=flags[n-76]&1?76:0
 const frame=convert(Buffer.concat([Buffer.of(age),input.subarray(n*960,n*960+960)]),true)
 frame[243]|=(n===643||n===1717?1:8)<<4
 const [{control,pcm,evidence}]=unpack(frame,true,true,true)
 const [f,a]=agent.step(Buffer.concat([Buffer.of(control&255),pcm]),undefined,control,evidence)
 flags.push(f)
 if(n%3===2)await agent.classified()
}
await agent.close()
console.log(res.events)
assert.deepEqual(res.events.filter(x=>x[1]==='input').map(x=>x[2]),[1,2,4,5,6])
assert.equal(flags.filter(x=>x&8).length,2)
assert.equal(flags.filter(x=>x&64).length,5)
console.log('PASS')
