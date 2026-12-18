import {EventEmitter} from 'node:events'
import {liveConversation} from './live.mjs'

// Requires an authenticated fd1 + lab + check connection. No account,
// memory, assistant SDK, external agent or real microphone in this path.
export function duplexCheck(){
  const audio=Buffer.alloc(960,4).toString('base64')
  let previous,started=0,tick=0
  function create(){
    const retired=previous
    const ws=new EventEmitter()
    previous=ws
    const emit=(kind,delta)=>ws.emit('event',{type:'session.'+kind,delta})
    // Clock simulated playback on physical 20 ms frames. During handoff
    // the sender can deliver four retained microphone frames per tick.
    const resumeAt=started++?tick+121:0
    let emitted=-1
    const socket=new EventEmitter()
    const send=message=>{
      if(message.type!=='session.input_audio.append')return
      // Send deliberately late speech on the superseded source.
      if(retired&&tick<resumeAt)retired.emit('event',{type:'session.output_audio.delta',delta:audio})
      if(tick<resumeAt||emitted===tick)return
      if(emitted<0)emit('input_transcript.delta','fixture')
      emitted=tick
      emit('output_audio.delta',audio)
    }
    queueMicrotask(()=>emit('started'))
    return Object.assign(ws,{socket,send,close(){}})
  }
  const agent=liveConversation({adaptive:true,duplex:true,lab:true,create,
    send:async()=>({}),route:async()=>undefined,box:{},id:'fixture',log:()=>{}})
  return {...agent,step(...args){tick++;return agent.step(...args)}}
}
