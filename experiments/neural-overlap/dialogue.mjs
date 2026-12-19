// Fixed provider stand-in. Only a match against forwarded audio may provide input.
import {EventEmitter} from 'node:events'
import {readFileSync} from 'node:fs'
import {once} from 'node:events'
import {pairedSession} from './session.mjs'
import {convert} from '../../backend/lib/ima.mjs'
const folder='.private/gate-c-voice/'
const manifest=JSON.parse(readFileSync(folder+'manifest.json'))
const clips=new Map()
for(const key of Object.keys(manifest)){
  if(key.startsWith('ask'))continue
  const src=readFileSync(folder+key+'.pcm')
  const out=Buffer.alloc(Math.ceil(src.length/960)*960)
  src.copy(out)
  clips.set(key,out)
}
const sessions=[],incoming=[],events=[]
let now=0,current,track=null,play=null,checkpoint=0,tag='',stale=0
Date.now=()=>100000+now*20
const note=(type,value)=>events.push([now,type,value])
function create(){
  track=play=null
  tag=''
  const id=sessions.length
  const ws=Object.assign(new EventEmitter(),{socket:new EventEmitter(),id,started:false,
    ready:now+(id===0?0:id===1?42:60),close(){},
    emitDelta(kind,delta){this.emit('event',{type:'session.'+kind,delta})},
    send(message){
      if(message.type==='session.input_audio.append'){
        if(!ws.started||ws!==current)throw Error('wrong session')
        incoming.push(Buffer.from(message.audio,'base64'))
      }
      if(message.type==='session.instructions.append'){
        const m=/\. Say (\d+) first,/.exec(message.content)
        if(m){checkpoint=Number(m[1]);note('checkpoint',checkpoint)}
      }
    }})
  sessions.push(ws)
  note('epoch',id)
  return current=ws
}
function start(key){
  tag=key
  note('word',key)
  current.emitDelta('output_transcript.delta',key==='51'?'Fifty one. ':manifest[key].text+' ')
  play={audio:clips.get(key==='51'?'reply7':key),index:0}
}
function advance(prompt){
  if(!current.started&&now>=current.ready){
    current.started=true
    current.emitDelta('started')
    note('ready',current.id)
  }
  for(const old of sessions.slice(0,-1)){
    old.emitDelta('output_audio.delta',Buffer.alloc(960,77).toString('base64'))
    old.emitDelta('input_transcript.delta','late')
    stale++
  }
  if(prompt&&current.started){
    checkpoint=0
    note('input',prompt)
    current.emitDelta('input_transcript.delta',manifest['ask'+prompt].text)
    if([1,4,6].includes(prompt)){
      const n=prompt===1?1:checkpoint
      if(n>0&&n<=50)track={n,due:now}
      else note('missingCheckpoint',prompt)
    }else{
      track=null
      start('reply'+prompt)
    }
  }
  if(track&&now===track.due){
    start(String(track.n++))
    track.due+=50
    if(track.n>51)track=null
  }
  if(play){
    current.emitDelta('output_audio.delta',play.audio.subarray(play.index,play.index+960).toString('base64'))
    play.index+=960
    if(play.index>=play.audio.length)play=null
  }
}
const agent=await pairedSession({create,log:s=>{if(s.startsWith('handoff'))note('handoff',s)}})
process.stdout.write('READY\n')
let buf=Buffer.alloc(0)
try{
  for await(const data of process.stdin){
    buf=Buffer.concat([buf,data])
    while(buf.length>=1289){
      const receipt=buf.readInt32LE(1284)
      advance(buf[1288])
      const {seq,epoch,flags,frame,decision}=await agent.submit(buf.subarray(0,1284),receipt<0?null:receipt)
      if(flags&8)note('cut',epoch)
      if(flags&1&&frame.equals(Buffer.alloc(960,77)))throw Error('stale audio')
      const audio=convert(convert(Buffer.concat([Buffer.of(flags),frame]),true),false).subarray(1)
      const info=Buffer.from(JSON.stringify({seq,epoch,flags,decision,tag,events,stale,n:incoming.length}))
      const header=Buffer.alloc(4)
      header.writeUInt32LE(info.length)
      if(!process.stdout.write(Buffer.concat([header,info,audio,...incoming])))await once(process.stdout,'drain')
      events.length=incoming.length=0
      now++
      buf=buf.subarray(1289)
    }
  }
  if(buf.length)throw Error('short record')
}finally{await agent.close()}
