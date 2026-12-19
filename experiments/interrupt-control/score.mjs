import {readFileSync} from 'node:fs'
import {createHash} from 'node:crypto'
import assert from 'node:assert/strict'
import {Controller} from './controller.mjs'
import {SpeechGate} from '../../backend/lib/vad.mjs'
import {policy} from '../../backend/lib/voice-policy.mjs'
import {convert} from '../../backend/lib/ima.mjs'
import {unpack} from '../../backend/lib/wire.mjs'

// Observe the production classifier's clear-window counter without changing
// inference, preprocessing, threshold, recurrent state or the tonal check.
class Probe extends SpeechGate {
  set run(value){this.count=value;if(value===1)this.edge=true}
  get run(){return this.count}
}
const fixtures=JSON.parse(readFileSync(new URL('fixtures.json',import.meta.url)))
const inputs=fixtures.map(({files,...item})=>{
  const [pcm,events]=Object.entries(files).map(([file,hash])=>{
    const data=readFileSync(new URL('../../.private/'+file,import.meta.url))
    assert.equal(createHash('sha256').update(data).digest('hex'),hash)
    return data
  })
  if(events)assert.equal(pcm.length,events.length*960)
  return {...item,pcm,events}
})
async function score({name,pcm,events,onsets}){
  const c=new Controller(policy.agreement)
  const g=new Probe(undefined,policy.duplexPreRoll)
  let previous=false,rearm=0,lastEcho=-Infinity,paired=false
  const pauses=[],remote=[],local=[],cuts=[]
  let batch=[]
  function propose(source){
    if(c.tick<rearm||c.pending)return
    const t=c.suspect(c.epoch,c.tick)
    if(t){
      pauses.push({ms:c.tick*20,source,ticket:t.id})
      rearm=c.tick+policy.rearm
    }
  }
  const frames=Math.ceil(pcm.length/960)
  for(let i=0;i<frames+policy.duplexPreRoll+3;i++){
    c.capture()
    const flags=events?.[i]??(name==='ask4'&&i<frames?1:0)
    const raw=Buffer.alloc(961)
    raw[0]=12
    for(let k=0;k<480&&i*960+k*2+1<pcm.length;k++){
      const v=pcm.readInt16LE(i*960+k*2)
      raw.writeInt16LE(events?v:Math.round(v/policy.gain),1+k*2)
    }
    const block=convert(raw,true)
    const speech=!!(flags&1)&&!(flags&4)
    const rising=speech&&!previous
    if(rising){local.push(c.tick*20);propose('local')}
    previous=speech
    // Lab nibble only. A held output is never a speech vote.
    const bits=(flags&5)|(rising?2:0)|(c.pending?8:0)
    block[243]=(block[243]&15)|(bits<<4)
    batch.push(block)
    if(batch.length<3)continue
    for(const {pcm:audio,evidence} of unpack(Buffer.concat(batch),true,true,true)){
      const amp=Buffer.alloc(960)
      if(evidence&4)lastEcho=c.tick
      else for(let j=0;j<960;j+=2){
        amp.writeInt16LE(Math.max(-32768,Math.min(32767,audio.readInt16LE(j)*policy.gain)),j)
      }
      const result=g.push(amp,false,(evidence&5)===1,false)
      paired ||= result.onset
    }
    batch=[]
    await g.chain
    assert.ok(!g.failed)
    if(g.edge){
      remote.push(c.tick*20)
      propose('remote')
      g.edge=false
    }
    paired ||= g.onset
    const fallback=c.tick-lastEcho>policy.duplexPreRoll&&g.tick-g.remote<=policy.agreement
    const t=c.pending
    if(t&&(paired||fallback)&&c.decide(t,true)){
      if(!paired)g.confirm(g.tick)
      const voiced=g.release().filter(x=>x.some(Boolean)).length
      cuts.push({ms:c.tick*20,ticket:t.id,route:paired?'paired':'remote',voiced})
    }
    paired=false
  }
  const delays=onsets.map((at,i)=>{
    const p=pauses[i],cut=cuts.find(x=>x.ticket===p?.ticket)
    return {at,pause:p?p.ms-at:null,cut:cut?cut.ms-at:null}
  })
  const ok=pauses.length===onsets.length&&cuts.length===onsets.length&&
    cuts.every(x=>x.voiced>0)&&delays.every(x=>x.pause!==null&&x.pause>=0&&x.pause<300&&x.cut!==null)
  return {name,ok,delays,pauses,cuts,local,remote}
}
const results=[]
for(const item of inputs)results.push(await score(item))
console.log(JSON.stringify({passed:results.every(x=>x.ok),results},null,2))
