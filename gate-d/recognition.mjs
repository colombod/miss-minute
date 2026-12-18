import {spectralBank} from './spectral.mjs'
import FFT from 'fft.js'
import {createHash} from 'node:crypto'

// The scoring times open windows only. No expected answer is passed to rank().
export const starts=[2400,12360,18000,23880,33840,40500,96000]
export function recognizer(lines,result,preRollFrames=0){
  const n=65536, fft=new FFT(n),mic=new Float64Array(28800+160*preRollFrames),seen=new Set()
  const transform=x=>{
    const a=new Float64Array(n),out=new Float64Array(2*n)
    a.set(x);fft.realTransform(out,a);return out
  }
  function samples(b){
    const a=new Float64Array(Math.floor(b.length/6))
    for(let i=0;i<a.length;i++){
      const p=6*i
      a[i]=(b.readInt16LE(p)+b.readInt16LE(p+2)+b.readInt16LE(p+4))/3
    }
    return a
  }
  const spectral=/^(combo|recover)-/.test(result.run)?spectralBank(
    starts.map((_,i)=>samples(Buffer.from(lines['ask'+(i+1)].pcm,'base64')))):null
  const bank=spectral?[]:starts.map((_,i)=>{
    const x=samples(Buffer.from(lines['ask'+(i+1)].pcm,'base64'))
    if(mic.length+x.length-1>n)throw Error('Insufficient correlation padding')
    return {f:transform(x),length:x.length}
  })
  let size=0
  return {
    append(b){
      let sum=0,squares=0
      for(let i=0;i<b.length;i+=2){const x=b.readInt16LE(i);sum+=x;squares+=x*x}
      if(squares/480-(sum/480)**2>10000){
        const id=createHash('sha256').update(b).digest('hex')
        if(seen.has(id))result.duplicates++
        seen.add(id)
      }
      if(size===mic.length){mic.copyWithin(0,160);size-=160}
      mic.set(samples(b),size);size+=160
    },
    rank(at,epoch){
      if(spectral){
        const decision=spectral(mic.subarray(0,size))
        result.recognized.push({at,epoch,method:'spectral',...decision,bufferMs:size/8,
          rms:Math.sqrt(mic.reduce((sum,v)=>sum+v*v,0)/Math.max(size,1))})
        return decision.match
      }
      const a=transform(mic)
      const scores=bank.map(({f,length})=>{
        if(size<length)return 0
        const spectrum=new Float64Array(2*n),out=new Float64Array(n)
        for(let i=0;i<=n;i+=2){
          const x=a[i]*f[i]+a[i+1]*f[i+1],y=a[i+1]*f[i]-a[i]*f[i+1]
          const scale=1/(Math.sqrt(x*x+y*y)+1e-8)
          spectrum[i]=x*scale;spectrum[i+1]=y*scale
        }
        fft.completeSpectrum(spectrum)
        const scratch=new Float64Array(2*n)
        fft.inverseTransform(scratch,spectrum)
        const corr=out.subarray(0,size-length+1)
        for(let i=0;i<corr.length;i++)corr[i]=Math.abs(scratch[i*2])
        corr.sort()
        return corr.at(-1)/Math.max(1e-8,corr[corr.length>>1])
      })
      const confidence=Math.max(...scores),match=scores.indexOf(confidence)+1
      result.recognized.push({at,epoch,match,confidence})
      return confidence>=10?match:0
    },
    clear(){mic.fill(0);seen.clear()}
  }
}
