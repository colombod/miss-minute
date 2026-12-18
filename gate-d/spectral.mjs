import FFT from 'fft.js'

// Closed vocabulary of recorded test prompts only. Compare the pattern of
// spectral energy over time, independent of phase, DC and overall volume.
// 25 ms Hann frames every 10 ms, 16 bands spanning 125 to 3125 Hz.
const bands=16, fft=new FFT(256)
const hann=Float64Array.from({length:200},(_,i)=>.5-.5*Math.cos(2*Math.PI*i/199))
function features(x){
  const frames=Math.max(0,1+Math.floor((x.length-200)/80))
  const y=new Float64Array(frames*bands)
  const frame=new Float64Array(256),spec=new Float64Array(512)
  for(let t=0;t<frames;t++){
    for(let i=0;i<200;i++)frame[i]=hann[i]*x[t*80+i]
    fft.realTransform(spec,frame)
    for(let b=0;b<bands;b++){
      let power=0
      for(let j=8+b*12;j<20+b*12;j+=2)power+=spec[j]**2+spec[j+1]**2
      y[t*bands+b]=Math.sqrt(Math.sqrt(power))
    }
  }
  return y
}
function template(x){
  const y=features(x),mean=new Float64Array(bands)
  for(let i=0;i<y.length;i++)mean[i%bands]+=y[i]*bands/y.length
  let energy=0
  for(let i=0;i<y.length;i++)energy+=(y[i]-=mean[i%bands])**2
  if(!energy)throw Error('Empty fixture')
  return y.map(v=>v/Math.sqrt(energy))
}
function best(x,y){
  // The centered template is orthogonal to each band mean, so only
  // the norm of the sliding mic window needs a mean correction.
  const sums=new Float64Array(bands)
  let squares=0,score=0,offset=null
  for(let end=0;end<x.length;end+=bands){
    for(let b=0;b<bands;b++){
      const v=x[end+b],old=end>=y.length?x[end+b-y.length]:0
      sums[b]+=v-old
      squares+=v*v-old*old
    }
    const start=end+bands-y.length
    if(start<0)continue
    let energy=squares,dot=0
    for(const s of sums)energy-=s*s*bands/y.length
    if(energy<=1e-10*squares)continue
    for(let i=0;i<y.length;i++)dot+=x[start+i]*y[i]
    const similarity=dot/Math.sqrt(energy)
    if(similarity>score){score=similarity;offset=start/bands*10}
  }
  return {score,offset}
}
export function spectralBank(clips){
  const bank=clips.map(template)
  return mic=>{
    const x=features(mic)
    const candidates=bank.map(y=>best(x,y))
    const scores=candidates.map(c=>c.score)
    const [confidence,runnerUp]=[...scores].sort((a,b)=>b-a)
    const index=scores.indexOf(confidence)
    // Reject weak or ambiguous matches. No script position or count
    // state is available here, including on the very first turn.
    const match=confidence>=.4&&confidence-runnerUp>=.1?index+1:0
    return {match,confidence,scores,offsetMs:candidates[index].offset}
  }
}
