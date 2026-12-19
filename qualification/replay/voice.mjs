import {createServer} from 'node:http'
import {WebSocketServer} from 'ws'
import {workspace} from '../lib/access.mjs'
import {publicKey} from '../lib/paired.mjs'
import {BatchOrder} from '../lib/wire.mjs'
import {replay} from '../lib/adapter.mjs'

const expected={buffer:'adaptive',codec:'ima3',sparse:'1',audio:'fd1',scope:'1',lab:'1'}
export function admit(h,key=publicKey){
  if(!workspace(h.authorization,key))return 401
  const keys=Object.keys(h).filter(k=>k.startsWith('x-minute-'))
  if(h['x-minute-check']==='1'&&keys.length===1)return 'check'
  if(keys.length!==6||!Object.entries(expected).every(([k,v])=>h['x-minute-'+k]===v))return 403
  return 'replay'
}
const server=createServer((_,res)=>res.writeHead(426).end())
const sockets=new WebSocketServer({noServer:true,perMessageDeflate:false,maxPayload:961})
server.on('upgrade',(req,socket,head)=>{
  const mode=req.url==='/api/voice'?admit(req.headers):403
  if(typeof mode==='number')return socket.end('HTTP/1.1 '+mode+' Forbidden\r\nConnection: close\r\n\r\n')
  sockets.handleUpgrade(req,socket,head,ws=>{
    const handler=mode==='replay'?replay():null,order=new BatchOrder()
    const timer=setTimeout(()=>ws.terminate(),handler?60000:5000)
    ws.once('close',()=>{clearTimeout(timer);handler?.close()})
    ws.on('error',()=>ws.terminate())
    ws.on('message',(packet,binary)=>{
      if(!handler||!binary||packet.length!==732)return ws.terminate()
      if(!order.submit(3,async()=>{
        if(ws.readyState!==1)return
        const data=handler.batch(packet)
        ws.send(data)
        await handler.classified()
      },()=>ws.terminate()))ws.terminate()
    })
  })
})
export default server
