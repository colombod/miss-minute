import {EventEmitter} from 'node:events'
import {liveConversation} from './lib/live.mjs'

// A continuous test source has its own sample clock. A burst of uplink
// appends must not change its cadence. The gateway replaces each voiced
// marker with one complete prerecorded frame, exactly as on the USB bench.
export function continuous(){
  const marker=Buffer.alloc(960,4).toString('base64')
  let current,previous,wait=0
  function create(){
    previous=current
    wait=current?120:0
    const ws=Object.assign(new EventEmitter(),{socket:new EventEmitter(),send(){},close(){}})
    ws.delta=(kind,delta)=>ws.emit('event',{type:'session.'+kind,delta})
    current=ws
    queueMicrotask(()=>ws.delta('started'))
    return ws
  }
  const live=liveConversation({adaptive:true,duplex:true,lab:true,create,
    send:async()=>({}),route:async()=>undefined,box:{},id:'fixture',log:()=>{}})
  return {
    step(...input){
      if(wait>0)previous.delta('output_audio.delta',marker)
      if(wait--<=0){
        if(wait===-1)current.delta('input_transcript.delta','fixture')
        current.delta('output_audio.delta',marker)
      }
      return live.step(...input)
    },
    close:live.close,classified:live.classified
  }
}
