// Estimate the linear loudspeaker path on a pre-emphasized signal so
// that low frequencies cannot dominate adaptation. Only use the estimate
// after convergence and for a significant rise above residual echo.
export class Residual {
  history=new Float32Array(512+480)
  weights=new Float32Array(512)
  prev=0
  trained=0
  process(mic,ref){
    const x=this.history,w=this.weights
    x.copyWithin(0,480)
    for(let i=0;i<480;i++)x[512+i]=ref.readInt16LE(2*i)
    if(!x.some(Boolean)){this.prev=mic.readInt16LE(958);return null}
    let input=0,held=0,power=0
    const out=Buffer.alloc(960)
    for(let j=1;j<=512;j++)power+=(x[j]-.92*x[j-1])**2
    for(let i=0;i<480;i++){
      const end=512+i
      const y=mic.readInt16LE(i*2)
      let a=0,b=0
      for(let k=0;k<512;k++){
        a+=x[end-k]*w[k]
        b+=x[end-k-1]*w[k]
      }
      const err=y-a
      input+=y*y;held+=err*err
      out.writeInt16LE(Math.max(-32768,Math.min(32767,Math.round(err))),2*i)
      const rate=.4*(err-.92*(this.prev-b))/(power+512*90**2)
      this.prev=y
      for(let k=0;k<512;k++)w[k]+=rate*(x[end-k]-.92*x[end-k-1])
      if(i<479)power+=(x[end+1]-.92*x[end])**2-(x[i+1]-.92*x[i])**2
    }
    if(input>480*250**2&&held<input*.006)this.trained++
    return this.trained>=5&&held>input*.016&&held<input*1.1&&held>480*65**2?out:null
  }
}
