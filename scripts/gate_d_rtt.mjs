import {ws} from './gate_d_asset.mjs'
import {readFileSync as file} from 'node:fs'
const w=ws({Authorization:'Bearer '+file('.private/gate-d/device','utf8'),'X-Minute-Run':'ping-87ab10f9','X-Minute-Audio':'fd1','X-Minute-Codec':'ima3','X-Minute-Buffer':'adaptive','X-Minute-Sparse':'1'})
const pending=[],data=[]
w.once('open',()=>{
  let count=0
  const t=setInterval(()=>{
    if(count++===1000){clearInterval(t);return}
    pending.push(performance.now())
    w.send(Buffer.alloc(732))
  },60)
})
w.on('message',()=>{
 data.push(Math.round(performance.now()-pending.shift()))
 if(data.length===1000){
   data.sort((a,b)=>a-b)
   console.log([500,950,990,999].map(i=>data[i]))
   w.terminate()
 }
})
setTimeout(()=>{if(data.length!==1000)process.exit(1)},90000).unref()
