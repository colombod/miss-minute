// Fixed binary pipe over USB. Simulated source only. Never opens a socket.
import {createHash} from 'node:crypto'
import {readFileSync} from 'node:fs'
import {duplexCheck} from '../lib/duplex-check.mjs'
import {convert} from '../lib/ima.mjs'
import {unpack} from '../lib/wire.mjs'
import {SpeechGate} from '../lib/vad.mjs'

const held=process.env.GATE_A_SOURCE
const source=readFileSync(held||new URL('../../.private/eve-audio/sweep.pcm',import.meta.url))
const voice=[]
// Keep spoken sections, filtering long silences so an empty check cannot pass.
if(held){
  if(source.length!==15150*960||createHash('sha256').update(source).digest('hex')!==process.env.GATE_A_HASH)
    throw Error('Wrong qualification source')
}
for(let off=held?0:52*48000;off<(held?source.length:88*48000);off+=960){
  const body=source.subarray(off,off+960)
  if(body.length!==960)throw Error('Missing far end')
  let power=0
  for(let j=0;j<960;j+=2)power+=body.readInt16LE(j)**2
  if(held||power>480*180**2)voice.push(convert(Buffer.concat([Buffer.of(3),body]),true))
}
if(voice.length<100)throw Error('Insufficient speech')
const warm=new SpeechGate()
for(let i=0;i<5;i++)warm.push(Buffer.alloc(960),false,false)
await warm.chain
if(warm.failed)throw Error('Speech model unavailable')
let agent,block=Buffer.alloc(0),idx=0
process.stdout.write('READY\n')
for await(const data of process.stdin){
  block=Buffer.concat([block,data])
  while(block.length>=732){
    agent??=duplexCheck()
    const out=[]
    for(const {control,pcm,evidence} of unpack(block.subarray(0,732),true,true,true)){
      const [flags]=agent.step(Buffer.concat([Buffer.of(control&255),pcm]),undefined,control,evidence)
      if(flags&4)throw Error('Unexpected shutdown')
      if(held&&(flags&1)&&idx>=voice.length)throw Error("No replay permitted")
      const b=flags&1?Buffer.from(voice[idx++%voice.length]):Buffer.alloc(244)
      b[0]=flags
      out.push(b)
    }
    block=block.subarray(732)
    process.stdout.write(Buffer.concat(out))
    await agent.classified()
  }
}
await agent?.close()
if(block.length)throw Error('Truncated input')
