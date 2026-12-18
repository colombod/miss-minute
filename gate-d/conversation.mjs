import {policy} from './lib/voice-policy.mjs'
import {EventEmitter} from 'node:events'
import assert from 'node:assert/strict'
import {CountProgress} from './lib/count-progress.mjs'
import {liveConversation} from './lib/live.mjs'
import {recognizer,starts} from './recognition.mjs'

export function conversation(source,result,restored=0,speech=null){
const recover=result.run.startsWith('recover-')
let finish44=-1,inject=-1,continuous=false
const combo=recover||result.run.startsWith('combo-')
const passages=new Map(combo?[[7,345],[13,694]]:[])
const scoped=combo||result.run.startsWith('pace-')||result.run.startsWith('scoped-')||result.run.startsWith('flow-')
const count=new CountProgress()
count.last=restored
const manifest=JSON.parse(source)
const recognition=recognizer(manifest,result,(combo||result.run.startsWith('pace-'))?policy.duplexPreRoll:0)
const clips=new Map()
for(const [key,value] of Object.entries(manifest)){
  if(key.startsWith('ask'))continue
  const raw=Buffer.from(value.pcm,'base64'),padded=Buffer.alloc(Math.ceil(raw.length/960)*960)
  raw.copy(padded);clips.set(key,padded)
}
const sessions=[]
let tick=0,current,track=null,resume=0,play=null
const poison=Buffer.alloc(960,77).toString('base64')
const note=(type,value)=>result.events.push([tick,type,value])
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
      recognition.append(Buffer.from(message.audio,'base64'))
    }
    if(message.type==='session.instructions.append'){
      const m=/\. Say (\d+) first,/.exec(message.content)
      if(m){resume=Number(m[1]);note('checkpoint',resume)}
    }
  }
  note('epoch',ws.id)
  queueMicrotask(()=>ws.emitDelta('started'))
  return ws
}
const agent=liveConversation({count,scoped,adaptive:true,duplex:true,lab:true,create,
  send:async()=>({}),route:async()=>undefined,box:{},id:'local-only',
  log:s=>{
    if(s.startsWith('quiet resume '))note('resumeAudio',Number(s.split(' ').at(-1)))
    if(s.startsWith('cut estimate'))note('estimate',s)}})
function request(i){
  assert(i>=1&&i<=7)
  const prompt=manifest['ask'+i].text
  resume=0
  current.emitDelta('input_transcript.delta',prompt)
  note('input',i)
  if(!combo&&speech&&(i===1||i===4)){
    // Fixed 9 s uninterrupted passages. Only the simulated provider changes.
    const first=i===1?65:414
    track=null
    play={audio:speech.subarray(first*960,(first+450)*960),offset:0}
    assert.equal(play.audio.length,450*960)
    note('passage',first)
  }else if([1,4,6].includes(i)){
    const start=i===1?1:resume
    if(combo&&!(start>=1&&start<=50)){
      // Invalid recognition must fail scoring without killing the transport.
      // Never substitute the expected prompt or manufacture a checkpoint.
      note('rejected-resume',i)
      return
    }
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
  if(recover&&key==='44'){
    continuous=true
    // Last voiced offer of 44. Arm only after its physical DAC receipt.
    for(let i=0;i<audio.length;i+=2)if(Math.abs(audio.readInt16LE(i))>65)
      finish44=tick+3+Math.floor(i/960)
  }
  play={audio,offset:0}
}
function advance(){
  // Retired providers keep emitting deliberately invalid audio and text.
  for(const old of sessions.slice(0,-1)){
    old.emitDelta('input_transcript.delta','late')
    old.emitDelta('output_audio.delta',poison)
    result.late++
  }
  if(track&&tick===track.at){
    // Keep the response open with sustained audio after the completed
    // word. Emit no additional number or checkpoint during the passage.
    if(passages.has(track.next)){
      const first=passages.get(track.next)
      passages.delete(track.next)
      assert(!play)
      play={audio:speech.subarray(first*960,(first+150)*960),offset:0}
      assert.equal(play.audio.length,150*960)
      note('passage',first)
      // Allow the provider to finish the confirmation interval before
      // generating another count word, even at maximum fixture lag.
      track.at+=150+Math.ceil(policy.quietMs/20)
    }else{
      startWord(String(track.next++))
      track.at+=50
      if(track.next>50)track=null
    }
  }
  if(play){
    current.emitDelta('output_audio.delta',play.audio.subarray(play.offset,play.offset+960).toString('base64'))
    play.offset+=960
    if(play.offset===play.audio.length)play=null
  }else if(continuous){
    // Like Live, the provider continues streaming through pauses.
    current.emitDelta('output_audio.delta',Buffer.alloc(960).toString('base64'))
  }
}

return {
  step(...args){
    const at=tick*20-3540
    const windows=combo?[2400,13800,23880,35280,42000]:scoped?[2400,12360,23880,33840,40500]:restored?[2400,60000]:result.run.startsWith('resume-')?starts.slice(0,5):starts
    if(windows.includes(at)){
      const answer=recognition.rank(at,current.id)
      if(answer)request(answer)
    }
    advance()
    if(scoped&&args[3]===1)note('request',args[2]>>>1)
    if(inject===tick&&args[3]!==1&&!(args[2]&1)){
      const age=tick-finish44
      assert(age>0&&age<=254)
      note('fault',finish44)
      args[2]=age*2
      args[3]=1
    }else if(finish44>=0&&inject<0&&args[3]!==1&&(args[2]>>>1)&&tick-(args[2]>>>1)===finish44){
      inject=tick+1
    }
    const out=agent.step(...args)
    if(scoped&&(out[0]&64))note('start',current.id)
    if(out[0]&8)note('cut',current.id)
    if(out[0]&1){
      let sum=0
      for(let i=0;i<960;i+=2)sum+=out[1].readInt16LE(i)
      assert(Math.abs(sum)<480*1300,'Stale provider output')
    }
    tick++
    return out
  },
  checkpoint:()=>count.last,
  classified:agent.classified,
  async close(){recognition.clear();await agent.close()}
}
}
