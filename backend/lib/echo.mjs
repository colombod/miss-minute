import {Residual} from './residual.mjs'
import {policy} from './voice-policy.mjs'
// Port of scripts/duplex.py. LiveKit's Node SDK does not yet expose the
// WebRTC APM wrapper, so pin its bindings and use synchronous 10 ms blocks.
import rtc from '@livekit/rtc-ffi-bindings'
let initialized=false
function request(name,fields){
  const msg=new rtc.FfiRequest({message:{case:name,value:fields}})
  const answer=rtc.FfiResponse.fromBinary(rtc.livekitFfiRequest(msg.toBinary())).message
  if(answer.case!==name||answer.value.error)throw Error('APM '+name)
  return answer.value
}
function rms(b){
  let sum=0
  for(let i=0;i<b.length;i+=2)sum+=b.readInt16LE(i)**2
  return Math.sqrt(sum/(b.length/2))
}
export class Echo{
  residual=null
  tail=0
  rise=0
  history=new Float32Array(120*11)
  pending=[]
  // Check for a delayed copy of our own speaker even during AEC convergence.
  // Search 0..200 ms at 6 kHz, independent of the Wi-Fi buffer depth.
  correlation(audio,reference){
    const h=this.history
    h.copyWithin(0,120)
    const near=new Float32Array(120)
    let power=0
    for(let i=0;i<120;i++){
      let m=0,r=0
      for(let j=0;j<8;j+=2){
        m+=audio.readInt16LE(i*8+j)
        r+=reference.readInt16LE(i*8+j)
      }
      near[i]=m
      h[h.length-120+i]=r
      power+=m*m
    }
    if(!this.tail||!power)return 0
    let best=0
    for(let lag=0;lag<=1200;lag++){
      let cross=0,energy=0
      for(let i=0;i<120;i++){
        const f=h[i+lag]
        energy+=f*f
        cross+=near[i]*f
      }
      if(energy>120*80*80)best=Math.max(best,cross*cross/(energy*power))
    }
    return Math.sqrt(best)
  }
  hold=0
  constructor(adaptive=true,detectOverlap=false){
    if(adaptive&&detectOverlap)this.residual=new Residual()
    if(!initialized){
      rtc.livekitInitialize(()=>{},false,'0.15.0')
      initialized=true
    }
    const result=request('newApm',{echoCancellerEnabled:true,noiseSuppressionEnabled:true,
      highPassFilterEnabled:true,gainControllerEnabled:false})
    this.handle=new rtc.FfiHandle(result.apm.handle.id)
    request('apmSetStreamDelay',{apmHandle:this.handle.handle,delayMs:adaptive?policy.echoDelayMs:60})
  }
  cut(){this.candidate=null;this.pending=[];this.rise=this.hold=0}
  close(){this.handle.dispose()}
  frame(raw,reference){
    if(raw.length!==960||reference.length!==960)throw Error('Invalid PCM length')
    // Aligned owned copies. Both streams are modified in place.
    const clean=Buffer.from(raw),far=Buffer.from(reference)
    for(const offset of [0,480]){
      for(const [name,b] of [['apmProcessReverseStream',far],['apmProcessStream',clean]]){
        request(name,{apmHandle:this.handle.handle,dataPtr:rtc.livekitRetrievePtr(b)+BigInt(offset),
          size:480,sampleRate:24000,numChannels:1})
      }
    }
    if(rms(reference)>20){
      if(!this.tail)this.warmup=7
      this.tail=13
    }
    const alternate=this.residual?.process(raw,reference)
    const before=rms(raw),after=rms(clean)
    const similarity=this.correlation(raw,reference)
    // Only open during playback for sustained independent sound. Preserve
    // the two onset frames, including a quiet first consonant.
    const overlap=this.tail>0
    if(overlap)this.tail--
    const warm=this.warmup>0
    if(warm)this.warmup--
    const likelyEcho=(warm&&before>650)||(before>2200&&after>750)||
      similarity>.89||(similarity>.58&&after<before*.16)
    const active=after>Math.max(28,before*.10)&&!likelyEcho
    this.rise=active?this.rise+1:0
    if(this.rise>=3)this.hold=7
    else if(this.hold)this.hold--
    this.pending.push({clean,overlap,likelyEcho,alternate})
    if(this.pending.length<3)return Buffer.alloc(960)
    const frame=this.pending.shift()
    this.candidate=frame.overlap&&frame.alternate&&this.pending.every(f=>f.alternate)?frame.alternate:null
    if(frame.overlap&&(!this.hold||frame.likelyEcho))return frame.clean.fill(0)
    return frame.clean
  }
}
