import ort from 'onnxruntime-node'
import {createRequire} from 'node:module'
const resolve=createRequire(import.meta.url).resolve

// Only screen possible interruptions while the loudspeaker is active. The
// recognizer sees 60 ms windows. Keep up to 240 ms so speech retains its onset.
export async function speechGate(){
  const model=await ort.InferenceSession.create(resolve('@ricky0123/vad-node/dist/silero_vad.onnx'),
    {intraOpNumThreads:1,interOpNumThreads:1,logSeverityLevel:3})
  const zero=()=>new ort.Tensor('float32',new Float32Array(128),[2,1,64])
  const sr=new ort.Tensor('int64',[16000n])
  let h=zero(),c=zero(),held=[],hits=0,passed=false,active=false
  return async function filter(samples,speaking){
    if(!speaking){
      if(active){held=[];hits=0;passed=false;active=false;h=zero();c=zero()}
      return [samples]
    }
    active=true
    if(passed)return [samples]
    held.push(samples)
    if(held.length%3!==0)return []
    const input=new Float32Array(960)
    let k=0
    for(const frame of held.slice(-3)){
      const src=new Int16Array(frame)
      for(let i=0;i<480;i+=3){
        input[k++]=(2*src[i]+src[i+1])/98304
        input[k++]=(src[i+1]+2*src[i+2])/98304
      }
    }
    const result=await model.run({input:new ort.Tensor('float32',input,[1,960]),sr,h,c})
    h=result.hn
    c=result.cn
    hits=result.output.data[0]>.52?hits+1:0
    if(hits>=2){
      passed=true
      const frames=held
      held=[]
      return frames
    }
    if(held.length>=12){
      held.splice(0,3)
      return [new ArrayBuffer(2880)]
    }
    return []
  }
}
