// Local authenticated integration, never uses an external host.
import {readFileSync} from 'node:fs'
import {once} from 'node:events'
import {WebSocket} from 'ws'
import assert from 'node:assert/strict'
import server from '../api/voice.ts'
import {convert} from '../lib/ima.mjs'
import {setTimeout as delay} from 'node:timers/promises'

const token=readFileSync(new URL('../../.private/test-a.token',import.meta.url),'utf8').trim()
const headers={Authorization:'Bearer '+token,'X-Minute-Check':'1'}
server.listen(0,'127.0.0.1')
await once(server,'listening')
const url='ws://127.0.0.1:'+server.address().port+'/api/voice'
async function check(options,run){
  const socket=new WebSocket(url,{headers:options,handshakeTimeout:2500})
  try{
    await once(socket,'open')
    await run(async packet=>{
      const response=once(socket,'message',{signal:AbortSignal.timeout(4000)})
      socket.send(packet)
      const [data]=await response
      return data
    })
  }finally{socket.terminate()}
}
try{
  await assert.rejects(check({...headers,Authorization:'Bearer invalid'},()=>{}),/401/)
  await check(headers,async send=>{
    const ping=Buffer.alloc(961)
    assert.deepEqual(await send(ping),ping)
  })
  await check({...headers,'X-Minute-Buffer':'adaptive','X-Minute-Lab':'1',
    'X-Minute-Audio':'fd1','X-Minute-Codec':'ima3','X-Minute-Sparse':'1'},async send=>{
    const pkt=convert(Buffer.alloc(961),true)
    let speech=0
    for(let i=0;i<10;i++){
      const data=await send(Buffer.concat([pkt,pkt,pkt]))
      assert.ok([3,246,489,732].includes(data.length))
      if(data.length===732)speech++
      await delay(60)
    }
    assert.ok(speech>=5)
  })
  console.log('Local WSS handler passed rejected token, silent ping, isolated duplex reply')
}finally{server.close()}
