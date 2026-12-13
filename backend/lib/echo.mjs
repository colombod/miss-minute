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
  tail=0
  rise=0
  guard=0
  hold=0
  constructor(){
    if(!initialized){
      rtc.livekitInitialize(()=>{},false,'0.15.0')
      initialized=true
    }
    const result=request('newApm',{echoCancellerEnabled:true,noiseSuppressionEnabled:true,
      highPassFilterEnabled:true,gainControllerEnabled:false})
    this.handle=new rtc.FfiHandle(result.apm.handle.id)
    request('apmSetStreamDelay',{apmHandle:this.handle.handle,delayMs:60})
  }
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
      if(!this.tail)this.guard=7
      this.tail=12
    }
    if(this.tail){
      this.tail--
      const after=rms(clean)
      this.rise=after>Math.max(40,rms(raw)*.10)?this.rise+1:0
      if(this.rise>=2)this.hold=8
      else if(this.hold)this.hold--
      if(this.guard){this.guard--;return clean.fill(0)}
      if(!this.hold){
        if(after<=10)return clean.fill(0)
        for(let i=0;i<960;i+=2)clean.writeInt16LE(Math.floor(clean.readInt16LE(i)/3),i)
      }
    }else this.hold=this.rise=0
    return clean
  }
}
