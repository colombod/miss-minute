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

// Exercise the exact incorrectly selected prompt on the initial turn.
// Replace it with a real count request in the next window to prove recovery.
const res={run:'combo-00000001',events:[],duplicates:0,late:0,recognized:[]}
const agent=conversation(JSON.stringify(manifest),res,0,speech)
const input=Buffer.alloc(960*960)
for(const [at,key] of [[120,6],[690,1]])file(clips+'ask'+key+'.pcm').copy(input,(at+12)*960)
let clock=Date.now();Date.now=()=>clock
for(let n=0;n<960;n++){
 clock+=20
 const [flags]=agent.step(Buffer.concat([Buffer.of(0),input.subarray(n*960,n*960+960)]),undefined,0,8)
 if(n<867)assert.equal(flags&9,0)
 if(n%3===2)await agent.classified()
}
await agent.close()
assert.deepEqual(res.recognized.map(x=>x.match),[6,1])
assert(res.recognized.every(x=>x.scores.length===7&&x.rms>0))
assert.deepEqual(res.events.filter(x=>x[1]==='rejected-resume'),[[297,'rejected-resume',6]])
assert.equal(res.events.some(x=>x[1]==='checkpoint'),false)
assert.deepEqual(res.events.find(x=>x[1]==='word'),[867,'word','1'])
console.log('PASS invalid resume, no invented playback, next input accepted')
