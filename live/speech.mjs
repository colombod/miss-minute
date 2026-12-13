// The echo canceller already rejected the speaker reference. Do not require
// another speech classifier before forwarding the remaining microphone audio.
export class Playback {
  gain=1
  remaining=0
  active=0

  observe(input,speaking){
    if(!speaking){
      this.active=this.remaining=0
      this.gain=1
      return
    }
    let power=0,peak=0
    for(const sample of input){
      power+=sample*sample
      peak=Math.max(peak,Math.abs(sample))
    }
    const rms=Math.sqrt(power/input.length)
    this.active=rms>=90 && peak<12*rms?this.active+1:0
    if(this.active>=1)this.remaining=22
    else if(this.remaining)this.remaining--
  }

  apply(audio){
    const target=this.remaining ? .12 : 1
    if(this.gain===target)return
    // Ramp rather than stepping the DAC level. The host passes the actual
    // attenuated output to the echo canceller on the following USB frame.
    const delta=target<this.gain?-.88/240:.88/3840
    for(let i=0;i<audio.length;i+=2){
      this.gain=delta<0?Math.max(target,this.gain+delta):Math.min(target,this.gain+delta)
      audio.writeInt16LE(Math.round(audio.readInt16LE(i)*this.gain),i)
    }
  }
}
