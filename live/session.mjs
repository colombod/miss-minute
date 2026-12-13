import {conversation} from '../backend/lib/conversation.mjs'
import {RealtimeAgent,RealtimeSession} from '@openai/agents-realtime'
import {readFileSync} from 'node:fs'

const diagnostic=process.argv.includes('--test')
const token=readFileSync(new URL('../.private/'+(diagnostic?'test-b':'badge')+'.token',import.meta.url),'utf8').trim()
const log=(...args)=>console.error(...args)
const send=async body=>{
  const result=await fetch('https://miss-minute-agent.vercel.app/api/turn?mode=live',{
    method:'POST',headers:{authorization:'Bearer '+token,'content-type':'application/json'},
    body:JSON.stringify(body),signal:AbortSignal.timeout(9000)
  })
  if(!result.ok)throw Error('Service '+result.status)
  return result.json()
}
let buffer=Buffer.alloc(0)
const {step,close}=conversation({RealtimeAgent,RealtimeSession},send,log,diagnostic)
process.stdin.on('data',data=>{
  buffer=Buffer.concat([buffer,data])
  while(buffer.length>=961){
    const [flags,frame]=step(buffer.subarray(0,961))
    buffer=buffer.subarray(961)
    process.stdout.write(Buffer.concat([Buffer.from([flags]),frame]))
  }
})
process.stdin.on('end',async()=>{
  await close()
  process.exit(0)
})
process.stdout.write('R')
