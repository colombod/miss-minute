import {LocalFront,NeuralGate} from './adapter.mjs'
import assert from 'node:assert/strict'
const w=new LocalFront(process.env.FRONT_PYTHON??'.private/neural-overlap/run')
const g=new NeuralGate()
try{
  await w.ready()
  const run=async()=>{
    const result=[]
    for(let i=0;i<16;++i){
      const samples=Buffer.alloc(1280)
      for(let j=0;j<320;j++)samples.writeInt16LE(((i*320+j)%31)*90,2*j)
      const {audio}=await w.push(i,samples)
      assert.equal(audio.length,960)
      result.push(audio)
    }
    return result
  }
  const first=await run()
  await assert.rejects(w.push(12,Buffer.alloc(1280)),/discontinuity/)
  w.reset()
  assert.deepEqual(await run(),first)
  for(let i=0;i<70;i++)g.push(Buffer.of(i))
  assert.equal(g.release().length,0)
  for(let i=0;i<70;i++){
    g.onset=i===69
    assert.equal(g.push(Buffer.of(i)).onset,i===69)
  }
  const voice=g.release()
  assert.equal(voice.length,60)
  assert.equal(voice[0][0],10)
  assert.equal(g.release().length,0)
  console.log('worker startup, ordering, state reset, pre-roll and release passed')
}finally{await w.finish()}
