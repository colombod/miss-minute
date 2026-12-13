import {createServer} from 'node:http'
import {WebSocketServer} from 'ws'
import * as sdk from '@openai/agents-realtime'
import {workspace} from '../lib/access.ts'
import {publicKey} from '../lib/paired.ts'
import {POST} from './turn.ts'
import {conversation} from '../lib/conversation.mjs'
import {Echo} from '../lib/echo.mjs'

const lead=10, silence=Buffer.alloc(960), empty=Buffer.alloc(961)
const sockets=new WebSocketServer({noServer:true,perMessageDeflate:false,maxPayload:961})
const server=createServer((_,res)=>res.writeHead(426,{'Cache-Control':'no-store'}).end())
server.on('upgrade',(req,socket,head)=>{
  const authorization=req.headers.authorization||''
  if(!workspace(authorization,publicKey)){
    socket.end('HTTP/1.1 401 Unauthorized\r\nCache-Control: no-store\r\nConnection: close\r\n\r\n')
    return
  }
  const check=req.headers['x-minute-check']==='1'
  sockets.handleUpgrade(req,socket,head,ws=>{
    const send=async (data:unknown)=>{
      const response=await POST(new Request('https://voice.invalid/api/turn?mode=live',{
        method:'POST',headers:{authorization,'content-type':'application/json'},body:JSON.stringify(data)
      }))
      if(!response.ok)throw Error('Voice service')
      return response.json()
    }
    const start=Date.now()
    let last=start,count=0,echo:Echo|undefined,agent:ReturnType<typeof conversation>|undefined
    const refs:Buffer[]=Array(lead+1).fill(silence)
    const timer=setInterval(()=>{
      if(Date.now()-last>6500||Date.now()-start>185000)ws.terminate()
    },1000)
    ws.on('error',()=>ws.terminate())
    ws.once('close',()=>{
      clearInterval(timer)
      echo?.close()
      agent?.close().catch(()=>console.warn('Close failed'))
    })
    ws.on('message',(packet,binary)=>{
      last=Date.now()
      if(!binary||!Buffer.isBuffer(packet)||packet.length!==961||packet[0]>1||++count>60+(last-start)/17||
         ws.bufferedAmount>32000||check&&(count>150||!packet.equals(empty))){
        ws.close(1008)
        return
      }
      if(check){ws.send(empty);return}
      try{
        if(!agent){
          echo=new Echo()
          agent=conversation(sdk,send,(event:string)=>console.info(event),false,lead)
        }
        if(packet[0])refs.fill(silence)
        const clean=echo!.frame(packet.subarray(1),refs.shift()!)
        const [flags,frame]=agent.step(Buffer.concat([packet.subarray(0,1),clean]))
        refs.push(frame as Buffer)
        ws.send(Buffer.concat([Buffer.from([Number(flags)]),frame as Buffer]))
        if(Number(flags)&4)ws.close(1000)
      }catch{ws.close(1011)}
    })
  })
})
export default server
