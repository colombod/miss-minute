// Feed offline ESP-SR results through the actual wire codec and Silero gate.
import {readFileSync} from 'node:fs'
import {SpeechGate} from '../lib/vad.mjs'
import {convert} from '../lib/ima.mjs'
import {policy} from '../lib/voice-policy.mjs'

for(const name of process.argv.slice(2)){
  const input=readFileSync(new URL('../../.private/duplex-research/fd-'+name+'.pcm',import.meta.url))
  const events=readFileSync(new URL('../../.private/duplex-research/fd-'+name+'.events',import.meta.url))
  const local=[],soft=[]
  for(let i=0;i<events.length;i++){
    if((events[i]&1)&&!(events[i-1]&1))local.push(i*20+20)
    if((events[i]&2)&&!(events[i-1]&2))soft.push(i*20+20)
  }
  const gate=new SpeechGate(undefined,policy.duplexPreRoll),cuts=[]
  for(let i=0;i<input.length;i+=960){
    const block=Buffer.concat([Buffer.of(0),input.subarray(i,i+960)])
    const pcm=convert(convert(block,true),false).subarray(1)
    for(let k=0;k<960;k+=2)pcm.writeInt16LE(Math.max(-32768,Math.min(32767,pcm.readInt16LE(k)*policy.gain)),k)
    if(events[i/960]&4)pcm.fill(0)
    if(gate.push(pcm,false,!(events[i/960]&4)&&!!(events[i/960-1]&2)).onset)cuts.push(i/48)
    if((i/960)%3===2)await gate.chain
  }
  await gate.chain
  if(gate.failed)throw Error('Classifier failure')
  const expected=/talk|near/.test(name)?[2000,6400]:[]
  const delays=expected.map(t=>cuts.find(x=>x>=t&&x<t+800)-t)
  const extra=cuts.filter(x=>!expected.some(t=>x>=t&&x<t+2400))
  console.log(name,{local,soft,cuts,delays,extra})
  if(extra.length||delays.some(x=>!Number.isFinite(x)))process.exitCode=1
}
