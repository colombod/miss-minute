import {EventEmitter} from 'node:events'
import {createHash} from 'node:crypto'
import {readFileSync} from 'node:fs'
import {liveConversation} from './live.mjs'
import {convert} from './ima.mjs'
import {unpack,downlink} from './wire.mjs'
import {SpeechGate} from './vad.mjs'
import {policy} from './voice-policy.mjs'

const read=name=>readFileSync(new URL(name,import.meta.url))
const hash=x=>createHash('sha256').update(x).digest('hex')
function need(v){if(!v)throw Error('Replay precondition failed')}
const pins=JSON.parse(read('expect.json'))
const sources=pins.map(({id,source,wire})=>{
  const pcm=read(id+'.pcm'),encoded=read(id+'.wire')
  need(hash(pcm)===source&&hash(encoded)===wire&&pcm.length===432000)
  return {pcm,encoded}
})
const empty=Buffer.alloc(960)
export function replay(){
  let t=0,start=Date.now(),turn=null,done=false
  const verify=()=>{
    if(!turn)return
    if(turn.probe)need(turn.cut&&turn.confirmed)
    else need(turn.heard===450&&turn.voiced===450)
  }
  function begin(i){
    verify()
    turn?.live.close()
    const state={...sources[i%2],probe:i>=2,offset:0,voiced:0,heard:0,cut:false,confirmed:false}
    const gate=new SpeechGate(undefined,policy.duplexPreRoll)
    let epoch=0
    function create(){
      need(++epoch<=2)
      const ws=Object.assign(new EventEmitter(),{socket:new EventEmitter(),send(){},close(){}})
      ws.delta=(kind,delta)=>ws.emit('event',{type:'session.'+kind,delta})
      if(epoch===1)state.source=ws
      else {
        need(state.probe&&state.cut)
        state.confirmed=true
        queueMicrotask(()=>{ws.delta('started');ws.delta('input_transcript.delta','fixture complete')})
      }
      return ws
    }
    state.live=liveConversation({oneShot:true,lab:true,adaptive:true,duplex:true,scoped:true,gate,
      create,log(){},box:{},id:'offline',send:async()=>({}),route:async()=>undefined})
    state.gate=gate
    state.source.delta('started')
    state.source.delta('input_transcript.delta','Read the passage')
    return state
  }
  function step({control,pcm,evidence}){
    need(!done&&t<3000&&Date.now()-start<60000&&!(control&1))
    const n=t++-150
    if(n<0){need(control===0);return Buffer.of(2)}
    const i=Math.floor(n/600),j=n%600
    if(i>=4){verify();need(!control);return Buffer.of(2)}
    if(!j)turn=begin(i)
    const s=turn
    need(!s.gate.failed)
    if(control){
      const index=j-(control>>>1)-3
      need(index>=0&&index<s.voiced)
      if(evidence===1)need(s.probe&&!s.cut)
      else if(!s.probe)need(index===s.heard++)
    }
    if(j<450&&!s.cut)s.source.delta('output_audio.delta',s.pcm.subarray(960*j,960*(j+1)).toString('base64'))
    const [flags,frame]=s.live.step(Buffer.concat([Buffer.of(control&255),pcm]),undefined,control,evidence)
    need(!(flags&4))
    if(flags&8){
      need(s.probe&&!s.cut&&evidence===1&&control)
      s.cut=true
    }
    const block=convert(Buffer.concat([Buffer.of(flags),frame]),true)
    const packet=flags&1?block:block.subarray(0,1)
    if(!s.cut&&j<459){
      need(packet.equals(s.encoded.subarray(s.offset,s.offset+packet.length)))
      s.offset+=packet.length
      if(flags&1)s.voiced++
      if(j===458)need(s.offset===s.encoded.length)
    }else need(!(flags&1))
    return packet
  }
  return {
    batch(data){
      need(Buffer.isBuffer(data)&&data.length===732&&!done)
      return downlink(unpack(data,true,true,true).map(f=>done?Buffer.of(4):step(f)),true)
    },
    async classified(){await turn?.live.classified();need(!turn?.gate.failed)},
    finish(){verify();need(t>=2550&&t<=3000&&Date.now()-start<=60000)},
    close(){done=true;return turn?.live.close()}
  }
}
