// Local provider adapter. Receives only a label matched by the harness
// against the actual audio forwarded by liveConversation. No network or SDK.
import {EventEmitter} from 'node:events'
import {readFileSync} from 'node:fs'
import {join} from 'node:path'
import assert from 'node:assert/strict'
import {liveConversation} from '../lib/live.mjs'
import {SpeechGate} from '../lib/vad.mjs'
import {convert} from '../lib/ima.mjs'
import {unpack} from '../lib/wire.mjs'

const dir=process.env.GATE_C_VOICE
const manifest=JSON.parse(readFileSync(join(dir,'manifest.json')))
const clips=new Map()
for(const key of Object.keys(manifest)){
  if(key.startsWith('ask'))continue
  const raw=readFileSync(join(dir,key+'.pcm'))
  const padded=Buffer.alloc(Math.ceil(raw.length/960)*960)
  raw.copy(padded)
  clips.set(key,padded)
}
const warm=new SpeechGate()
for(let i=0;i<5;i++)warm.push(Buffer.alloc(960),false,false)
await warm.chain
assert(!warm.failed)
const sessions=[],events=[],incoming=[]
let overshooting=false
let tick=0,current,track=null,resume=0,play=null,stale=0
if(process.argv.includes('--virtual-clock'))Date.now=()=>100000+tick*20
const poison=Buffer.alloc(960,77).toString('base64')
const note=(type,value)=>events.push([tick,type,value])
function create(){
  track=play=null
  const ws=Object.assign(new EventEmitter(),{socket:new EventEmitter(),close(){}})
  ws.id=sessions.length
  sessions.push(ws)
  current=ws
  ws.emitDelta=(kind,delta)=>ws.emit('event',{type:'session.'+kind,delta})
  ws.send=message=>{
    if(message.type==='session.input_audio.append'){
      assert.equal(ws,current)
      assert(ws.started)
      incoming.push(Buffer.from(message.audio,'base64'))
    }
    if(message.type==='session.instructions.append'){
      const m=/\. Say (\d+) first,/.exec(message.content)
      if(m){resume=Number(m[1]);note('checkpoint',resume)}
    }
  }
  note('epoch',ws.id)
  // 830 ms rounded up to a frame, then a slower 1.2 s handshake.
  ws.readyAt=tick+([0,42,60][ws.id]??60)
  ws.started=false
  return ws
}
const agent=liveConversation({adaptive:true,duplex:true,lab:true,create,
  send:async()=>({}),route:async()=>undefined,box:{},id:'local-only',
  log:s=>{if(s.startsWith('cut estimate'))note('estimate',s);if(s.startsWith('handoff '))note('handoff',s)}})
function request(i){
  assert(i>=1&&i<=7)
  overshooting=false
  const prompt=manifest['ask'+i].text
  resume=0
  current.emitDelta('input_transcript.delta',prompt)
  note('input',i)
  if([1,4,6].includes(i)){
    const start=i===1?1:resume
    assert(start>=1&&start<=50,'Missing live playback checkpoint')
    track={next:start,at:tick}
  }else{
    track=null
    startWord('reply'+i)
  }
}
function startWord(key){
  const audio=clips.get(key)
  assert(audio)
  current.emitDelta('output_transcript.delta',manifest[key].text+' ')
  note('word',key)
  play={audio,offset:0}
}
function advance(){
  if(!current.started&&tick>=current.readyAt){
    current.started=true
    current.emitDelta('started')
    note('ready',current.id)
  }
  // Retired providers keep emitting deliberately invalid audio and text.
  for(const old of sessions.slice(0,-1)){
    old.emitDelta('input_transcript.delta','late')
    old.emitDelta('output_audio.delta',poison)
    stale++
  }
  if(track&&tick===track.at){
    if(track.next===51){
      // A deliberately noncompliant provider keeps speaking after 50.
      current.emitDelta('output_transcript.delta','Fifty one. ')
      play={audio:clips.get('reply7'),offset:0}
      overshooting=true
      note('overshoot',51)
      track.next++
    }else startWord(String(track.next++))
    track.at+=50
    if(track.next>51)track=null
  }
  if(play){
    current.emitDelta('output_audio.delta',play.audio.subarray(play.offset,play.offset+960).toString('base64'))
    play.offset+=960
    if(play.offset===play.audio.length)play=null
  }
}
let block=Buffer.alloc(0)
process.stdout.write('READY\n')
for await(const data of process.stdin){
  block=Buffer.concat([block,data])
  while(block.length>=733){
    if(block[732])request(block[732])
    const out=[]
    for(const {control,pcm,evidence} of unpack(block.subarray(0,732),true,true,true)){
      advance()
      const [flags,frame]=agent.step(Buffer.concat([Buffer.of(control&255),pcm]),undefined,control,evidence)
      assert(!(flags&4),'Unexpected session end')
      if(flags&8)note('cut',current.id)
      if(overshooting)assert(!(flags&1),'Count overshoot')
      if(flags&1){
        // No post-limiter output may be attributable to the retired source.
        let sum=0
        for(let i=0;i<960;i+=2)sum+=frame.readInt16LE(i)
        assert(Math.abs(sum)<480*1300,'Stale provider output')
      }
      out.push(convert(Buffer.concat([Buffer.of(flags),frame]),true))
      tick++
    }
    block=block.subarray(733)
    await agent.classified()
    const info=Buffer.from(JSON.stringify({events,frames:incoming.length,epoch:current.id,stale}))
    const length=Buffer.alloc(4)
    length.writeUInt32LE(info.length)
    process.stdout.write(Buffer.concat([...out,length,info,...incoming]))
    incoming.length=events.length=0
  }
}
await agent.close()
assert(!block.length)
