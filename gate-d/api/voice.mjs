import {createServer} from 'node:http'
import {device} from '../auth.mjs'
import {WebSocketServer} from 'ws'
import {get,put} from '@vercel/blob'
import {continuous} from '../continuous.mjs'
import {SpeechGate} from '../lib/vad.mjs'
import {convert} from '../lib/ima.mjs'
import {unpack,BatchOrder,downlink} from '../lib/wire.mjs'
import {randomBytes,createHash} from 'node:crypto'
import {conversation} from '../conversation.mjs'

const server=createServer((req,res)=>res.writeHead(426).end())
const wss=new WebSocketServer({noServer:true,perMessageDeflate:false,maxPayload:961})
const assets=new Map()
async function load(name){
  if(!assets.has(name)){
    const download=Promise.all(Array.from({length:name.startsWith('a')?4:1},async(_,i)=>{
      const result=await get('asset-'+name+'-'+i,{access:'private',useCache:false})
      if(result?.statusCode!==200)throw Error('Missing fixture')
      return Buffer.from(await new Response(result.stream).arrayBuffer())
    })).then(parts=>Buffer.concat(parts)).catch(e=>{assets.delete(name);throw e})
    assets.set(name,download)
  }
  return assets.get(name)
}
const refuse=(socket,status)=>socket.end('HTTP/1.1 '+status+'\r\nConnection: close\r\nContent-Length: 0\r\n\r\n')
server.on('upgrade',async(req,socket,head)=>{
  socket.on('error',()=>{})
  if(!device(req))return refuse(socket,'401 Unauthorized')
  const h=req.headers
  let run=h['x-minute-run']
  if(run==='battery')run='battery-'+randomBytes(4).toString('hex')
  if(!/^(recover|combo|pace|flow|scoped|ping|battery|a65|a72|a80|speech|noise|session|slow50|slow100|slow200|jitter|stall|tap|drop|repeat|outage|resume)-[a-f0-9]{8}$/.test(run)||
    h['x-minute-codec']!=='ima3'||h['x-minute-audio']!=='fd1'||h['x-minute-sparse']!=='1'||
    h['x-minute-buffer']!=='adaptive'||!/^[012]$/.test(h['x-minute-epoch']??'0'))return refuse(socket,'400 Invalid')
  const mode=run.split('-')[0],epoch=Number(h['x-minute-epoch']||0)
  const paced=mode==='recover'||mode==='combo'||mode==='pace'
  const scoped=paced||mode==='scoped'||mode==='flow'
  if(scoped&&h['x-minute-scope']!=='1')return refuse(socket,'400 Missing scope')
  const scripted=scoped||mode==='session'||mode==='resume'
  try{
    const warm=new SpeechGate()
    for(let i=0;i<5;i++)warm.push(Buffer.alloc(960),false,false)
    const source=await load(scripted?'lines':mode.startsWith('a')?mode:'speech')
    const speech=(mode==='recover'||mode==='combo'||mode==='flow')?await load('speech'):null
    if(speech&&createHash('sha256').update(speech).digest('hex')!=='fa9ce3b42a00ec759faf772770d8d4dadfe7630c8d98ee7e927de3118f29ad47')throw Error('Incorrect speech fixture')
    await warm.chain
    if(warm.failed)throw Error('VAD failed')
    if(mode==='outage'&&epoch===1)await new Promise(r=>setTimeout(r,2000))
    let restored=0
    if(mode==='resume'&&epoch){
      const entry=await get('progress-'+run,{access:'private',useCache:false})
      const state=await new Response(entry.stream).json()
      if(state.epoch!==epoch-1||!Number.isInteger(state.last)||state.last<1||state.last>=50)throw Error('Missing checkpoint')
      restored=state.last
    }
    if(socket.destroyed)return
    wss.handleUpgrade(req,socket,head,ws=>{
      const order=new BatchOrder()
      let tick=0,cursor=0,previous=0,cut=0,served=0,peak=0,prior=Date.now(),fault=false
      const result={run,epoch,restored,region:process.env.VERCEL_REGION,events:[],recognized:[],flags:[],duplicates:0,late:0}
      const agent=scripted?conversation(source,result,restored,speech):continuous()
      const timer=setTimeout(()=>ws.terminate(),328000)
      const pending=new Set()
      function save(){
        return put('result-'+run+'-'+epoch,JSON.stringify({...result,tick,cut,served,peak,fault}),{
          access:'private',allowOverwrite:true,addRandomSuffix:false,contentType:'application/json'
        }).catch(()=>console.error('result persistence failed'))
      }
      ws.on('error',()=>ws.terminate())
      ws.once('close',()=>{
        clearTimeout(timer)
        for(const t of pending)clearTimeout(t)
        agent.close().catch(()=>{})
        if(mode!=='ping')void save()
      })
      const start=Date.now()
      ws.on('message',(packet,binary)=>{
        if(!binary||packet.length!==732||ws.bufferedAmount>65536||(served+=3)>60+(Date.now()-start)/17)return ws.close(1008)
        const now=Date.now()
        peak=Math.max(peak,now-prior);prior=now
        async function batch(){
          if(ws.readyState!==1)return
          const responses=[]
          for(const {control,pcm,evidence} of unpack(packet,true,true,true)){
            const [flags,frame]=agent.step(Buffer.concat([Buffer.of(control&255),pcm]),undefined,control,evidence)
            if(flags&8)cut++
            let audio=frame
            if(!scripted&&flags&1){
              if(mode.startsWith('a')&&cursor>=source.length)throw Error('track ended')
              audio=source.subarray(cursor,cursor+960)
              cursor+=960
              if(!mode.startsWith('a'))cursor%=source.length
            }
            if(scripted)result.flags.push(flags)
            responses.push(convert(Buffer.concat([Buffer.of(flags),audio]),true))
            tick++
          }
          if(mode==='resume'&&!epoch&&tick===1995){
            fault=true
            await put('progress-'+run,JSON.stringify({epoch,last:agent.checkpoint()}),{access:'private',addRandomSuffix:false,allowOverwrite:false})
            await save()
            ws.terminate()
            return
          }
          if(tick===300&&(mode==='repeat'||(!epoch&&['drop','tap','outage'].includes(mode)))){
            fault=true;ws.terminate();return
          }
          const data=downlink(responses,true)
          const delay=mode.startsWith('slow')?Number(mode.slice(4)):mode==='jitter'?(tick*37)%85:mode==='stall'&&tick===300?500:0
          if(delay)fault=true
          previous=Math.max(previous,Date.now()+delay)
          const send=()=>{if(ws.readyState===1)ws.send(data)}
          const wait=previous-Date.now()
          if(wait>0){
            const t=setTimeout(()=>{pending.delete(t);send()},wait)
            pending.add(t)
          }else send()
          await agent.classified()
          if(scoped&&tick===(paced?5370:2370))await save()
          if(scripted&&tick===5880)void save()
        }
        if(!order.submit(3,batch,()=>ws.close(1011)))ws.close(1013)
      })
    })
  }catch{refuse(socket,'503 Fixture unavailable')}
})
export default server
