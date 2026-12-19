import {check,ws} from './gate_d_asset.mjs'
import {readFileSync as file} from 'node:fs'
import assert from 'node:assert/strict'
await check()
const w=ws({Authorization:'Bearer '+file('.private/gate-d/device','utf8'),'X-Minute-Run':'ping-87ab10f9','X-Minute-Audio':'fd1','X-Minute-Codec':'ima3','X-Minute-Buffer':'adaptive','X-Minute-Sparse':'1'})
const done=new Promise((resolve,reject)=>{
  const timer=setTimeout(()=>reject(Error('timeout')),25000)
  w.once('error',reject)
  w.once('open',()=>w.send(Buffer.alloc(732)))
  w.once('message',b=>{console.log('received',b.length);assert([3,246,489,732].includes(b.length));clearTimeout(timer);w.terminate();resolve()})
})
await done
