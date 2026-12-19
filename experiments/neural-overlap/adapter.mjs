import {spawn} from 'node:child_process'
import {once} from 'node:events'
import {policy} from '../../backend/lib/voice-policy.mjs'

const blank=Buffer.alloc(960)
// Injection point for liveConversation's gate option. Onsets only come
// from this worker, never from a remote evidence bit or a user transcript.
export class NeuralGate {
  constructor(){this.reset()}
  reset(){this.tail=[];this.onset=false;this.confirmed=false}
  push(clean){
    const onset=this.onset
    this.onset=false
    this.tail.push(clean)
    if(this.tail.length>policy.duplexPreRoll)this.tail.shift()
    this.confirmed=onset
    return {onset,pcm:blank,speaking:onset}
  }
  release(){
    const out=this.confirmed?this.tail:[]
    this.reset()
    return out
  }
}

// The caller owns an authenticated stream and must serialize input.
// The worker has no network endpoint and receives no credentials.
export class LocalFront {
  constructor(python){
    this.proc=spawn(python,['experiments/neural-overlap/online.py'],{
      stdio:['pipe','pipe','inherit'],
      env:{PATH:process.env.PATH,HOME:process.env.HOME,PYTHONPATH:process.env.PYTHONPATH??'',
        OMP_NUM_THREADS:'1',HF_HUB_OFFLINE:'1'}
    })
    this.done=once(this.proc,'exit')
    this.output=this.proc.stdout[Symbol.asyncIterator]()
    this.buffer=Buffer.alloc(0)
    this.sequence=0
  }
  async read(n){
    while(this.buffer.length<n){
      const next=await this.output.next()
      if(next.done)throw Error('interruption worker closed')
      this.buffer=Buffer.concat([this.buffer,next.value])
    }
    const result=this.buffer.subarray(0,n)
    this.buffer=this.buffer.subarray(n)
    return result
  }
  async ready(){
    if((await this.read(5)).toString()!=='READY')throw Error('worker initialization')
  }
  reset(){
    if(this.busy)throw Error('in-flight capture')
    this.proc.stdin.write(Buffer.alloc(4,255))
    this.sequence=0
  }
  async push(seq,channels){
    if(this.busy||seq!==this.sequence||channels.length!==1280)throw Error('capture discontinuity')
    this.busy=true
    const record=Buffer.allocUnsafe(1284)
    record.writeUInt32LE(seq)
    channels.copy(record,4)
    this.proc.stdin.write(record)
    const result=await this.read(968)
    if(result.readUInt32LE()!==seq)throw Error('stale worker result')
    this.sequence++
    this.busy=false
    return {decision:result.readUInt32LE(4),audio:result.subarray(8)}
  }
  async finish(){
    this.proc.stdin.end()
    const [exit]=await this.done
    if(exit!==0)throw Error('worker failure '+exit)
  }
}
