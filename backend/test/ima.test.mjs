import test from 'node:test'
import assert from 'node:assert/strict'
import {convert} from '../lib/ima.mjs'
import {execFileSync} from 'node:child_process'
test('IMA block flags, silence, error bounds and firmware parity',()=>{
  const inputs=[],expected=[]
  for(let n=0;n<256;n++){
    const block=Buffer.alloc(961)
    block[0]=n
    for(let i=0;i<480;i++)block.writeInt16LE(Math.round(18000*Math.sin(i*n/1000)),1+i*2)
    const wire=convert(block,true),decoded=convert(wire,false)
    assert.equal(wire.length,244)
    assert.equal(decoded[0],n)
    if(!n)assert.deepEqual(decoded,block)
    let error=0
    for(let i=1;i<961;i+=2)error+=(block.readInt16LE(i)-decoded.readInt16LE(i))**2
    assert.ok(Math.sqrt(error/480)<650)
    inputs.push(block)
    expected.push(wire,decoded)
  }
  if(process.env.IMA_TEST)assert.deepEqual(execFileSync(process.env.IMA_TEST,{input:Buffer.concat(inputs)}),Buffer.concat(expected))
  assert.throws(()=>convert(Buffer.alloc(244,99),false))
})
