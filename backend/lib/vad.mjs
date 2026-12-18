import {policy} from './voice-policy.mjs'
import {createRequire} from 'node:module'
import * as ort from 'onnxruntime-node'

const require=createRequire(import.meta.url)
const zeros=()=>new ort.Tensor('float32',new Float32Array(128),[2,1,64])
const sr=new ort.Tensor('int64',[16000n])
const silence=Buffer.alloc(960)
let model
async function predict(samples,state){
  model??=ort.InferenceSession.create(require.resolve('@ricky0123/vad-node/dist/silero_vad.onnx'),
    {intraOpNumThreads:1,interOpNumThreads:1,executionProviders:['cpu']})
  const session=await model
  const {output,hn,cn}=await session.run({input:new ort.Tensor('float32',samples,[1,512]),
    sr,h:state.h??zeros(),c:state.c??zeros()})
  state.h=hn;state.c=cn
  return output.data[0]
}

// A ringing impact can score as speech. Check for a nearly pure tone
// using a second-order sinusoidal predictor on the 16 kHz window.
function tonal(x){
  let xx=0,xy=0,yy=0
  for(let i=1;i<x.length-1;i++){
    const y=x[i-1]+x[i+1]
    xx+=x[i]*x[i];xy+=x[i]*y;yy+=y*y
  }
  return xx>0&&xy*xy>.999*xx*yy
}

// One recurrent state per caller. Never await inference on the speaker clock.
export class SpeechGate {
  chain=Promise.resolve()
  pending=0
  constructor(classify=predict,preRoll=policy.preRoll,trialSustained=false){
    this.trialSustained=trialSustained
    this.classify=classify
    this.preRoll=preRoll
    this.reset()
  }
  reset(){
    this.correction=0
    this.state={}
    this.frames=[]
    this.samples=new Float32Array(512)
    this.sustained=this.offset=this.run=this.tick=this.until=this.rearm=0
    this.onset=false
    this.local=this.remote=-Infinity
  }
  confirm(tick){
    if(tick>this.rearm)this.onset=true
    this.rearm=tick+policy.rearm
    this.until=tick+policy.hold
    for(const f of this.frames)f.pass=true
    this.remote=-Infinity
  }
  match(){
    if(Math.min(this.local,this.remote)+policy.agreement>=this.tick)this.confirm(this.tick)
  }
  release(){
    // Only the unsent tail of a confirmed speech window is eligible.
    // reset() alone is used across a tap, socket change or abandoned call.
    const end=this.frames.findLastIndex(f=>f.pass||f.correcting)
    const begin=this.frames.findIndex(f=>f.pass||f.correcting)
    const pending=begin<0?[]:this.frames.slice(begin,end+1).map(f=>f.pass||f.correcting?f.pcm:silence)
    this.reset()
    return pending
  }
  enqueue(samples,paired){
    const state=this.state,tick=this.tick
    if(this.pending>=12){this.reset();return}
    this.pending++
    this.chain=this.chain.then(async()=>{
      if(state!==this.state)return
      const score=await this.classify(samples,state)
      if(state!==this.state||this.tick-tick>this.preRoll)return
      const active=tick<=this.until
      // Recurrent scores may peak after echo suppression has replaced
      // the entire window with zeros. Still advance model state, but
      // never count a muted window toward a new speech onset.
      const evidence=samples.some(v=>v!==0)
      const clear=evidence&&!tonal(samples)
      this.run=clear&&score>=policy.onset?this.run+1:0
      // Offline A/B trial only. Still requires the independent local vote.
      this.sustained=this.trialSustained&&paired&&clear&&score>=.75?this.sustained+1:0
      const eligible=this.run>=policy.windows||this.sustained>=6
      if(active?evidence&&score>=policy.sustain:eligible){
        if(!paired||active)this.confirm(tick)
        else{
          this.remote=tick
          this.match()
        }
      }
    }).catch(()=>{this.failed=true}).finally(()=>{this.pending--})
  }
  push(pcm,correcting=false,support=undefined,mutedSpeech=false){
    // 24 kHz to 16 kHz, maintaining the phase across 20 ms packets.
    this.tick++
    this.frames.push({pcm,correcting,pass:this.tick<=this.until})
    // A held reduction by itself says nothing about continued speech.
    // Require 120 ms of simultaneous device VAD, local reduction and
    // non-tonal residual audio. Use the same pre-roll and rearm as Silero.
    let clear=false
    if(support&&mutedSpeech){
      const x=new Int16Array(480)
      let power=0
      for(let i=0;i<x.length;i++){
        x[i]=pcm.readInt16LE(2*i)
        power+=x[i]*x[i]
      }
      clear=power>=480*400**2&&!tonal(x)
    }
    this.correction=clear?Math.min(6,this.correction+1):0
    if(this.correction===6)this.confirm(this.tick)
    if(support){
      this.local=this.tick
      this.match()
    }
    for(let i=0;i<960;i+=6){
      const a=pcm.readInt16LE(i),b=pcm.readInt16LE(i+2),c=pcm.readInt16LE(i+4)
      this.samples[this.offset++]=(2*a+b)/98304
      this.samples[this.offset++]=(b+2*c)/98304
      if(this.offset===512){
        this.enqueue(this.samples,support!==undefined)
        this.samples=new Float32Array(512)
        this.offset=0
      }
    }
    const f=this.frames.length>this.preRoll?this.frames.shift():null
    const onset=this.onset
    this.onset=false
    // Preserve the rest of the correction, including low-confidence syllables
    // and pauses, until ordinary listening resumes. The input is echo-filtered.
    return {onset,pcm:f&&(f.pass||correcting)?f.pcm:silence,speaking:!!f?.pass||this.tick<=this.until}
  }
}
