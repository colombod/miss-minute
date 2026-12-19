import {test} from 'node:test'
import assert from 'node:assert/strict'
import {EventEmitter} from 'node:events'
import {liveConversation} from '../lib/live.mjs'
import {CountProgress} from '../lib/count-progress.mjs'

function staged(t,send=async()=>({})){
  t.mock.timers.enable({apis:['Date'],now:100000})
  const sockets=[],logs=[],count=new CountProgress()
  function create(){
    const s=Object.assign(new EventEmitter(),{socket:new EventEmitter(),sent:[],send(x){this.sent.push(x)},close(){}})
    s.emitDelta=(kind,delta)=>s.emit('event',{type:'session.'+kind,delta})
    sockets.push(s)
    return s
  }
  const live=liveConversation({adaptive:true,duplex:true,scoped:true,lab:true,count,create,
    gate:{reset(){},push:pcm=>({pcm,onset:true})},box:{},id:'test',route:async()=>undefined,send,log:x=>logs.push(x)})
  t.after(()=>live.close())
  const emit=(...args)=>sockets.at(-1).emitDelta(...args)
  const tick=(age=0,evidence=8,sample=1)=>{
    t.mock.timers.tick(20)
    const b=Buffer.alloc(961)
    b.writeInt16LE(sample,1)
    return live.step(b,undefined,age*2,evidence)[0]
  }
  emit('started')
  return {emit,tick,logs,sockets,count,voice:n=>emit('output_audio.delta',Buffer.alloc(960*n,10).toString('base64'))}
}
test('scoped resume after 6–11 accepts late receipts once, not the next unplayed number',t=>{
  const {tick,emit,voice,count,sockets}=staged(t)
  count.last=5;count.target=50
  emit('input_transcript.delta','Resume counting')
  emit('output_transcript.delta','6 7 8 9 10 11 12')
  // Voiced run lengths from the six electrical regions. Delay frame 2 until the word ends. Omit the final two tail receipts on 11.
  for(const [j,n] of [20,27,16,24,23,30].entries()){
    voice(n)
    for(let i=0;i<n;i++)assert.ok(tick(i===0||j===5&&i===n-1?0:j===0&&i===2?2:1)&1)
    tick(j===5?0:1)
    if(j===0)tick(n) // late frame 2, after duplicate frame 1
    if(j!==5)for(let k=0;k<15;k++)tick()
  }
  voice(10);tick()
  assert.ok(tick(1,1)&8);tick()
  emit('started');emit('input_transcript.delta','How many days in a week?')
  emit('output_transcript.delta','Seven.')
  emit('input_transcript.delta','Continue the count through fifty')
  assert.match(sockets.at(-1).sent.filter(x=>x.type==='session.instructions.append').at(-1).content,/Say 12 first/)
})
test('unrecognized replacement has a bounded failure signal and keeps sending mic',t=>{
  const {tick,emit,voice,logs,sockets}=staged(t)
  emit('input_transcript.delta','Count');voice(10);tick()
  tick(1,1,71);tick(0,8,72);emit('started')
  const flags=Array.from({length:260},(_,i)=>tick(0,8,73+i))
  assert.equal(flags.filter(f=>f===130).length,1)
  assert.equal(logs.filter(l=>l==='handoff unrecognized').length,1)
  assert.ok(!logs.includes('handoff recognized'))
  const pcm=sockets[1].sent.filter(x=>x.type==='session.input_audio.append').map(x=>Buffer.from(x.audio,'base64').readInt16LE())
  assert.deepEqual(pcm,Array.from({length:262},(_,i)=>(71+i)*11))
  emit('input_transcript.delta','Resume');voice(10)
  assert.ok(tick()&1)
  assert.ok(!logs.includes('handoff recognized'))
})

test('first transport observation survives subsequent idle timeout and 1006',async()=>{
  const {voiceFailure}=await import('../lib/wire.mjs')
  const seen=[]
  const first=voiceFailure((...info)=>seen.push(info))
  first('socket error',4023,100)
  first('idle timeout',4023,7100)
  first('abnormal close',4023,7300)
  assert.deepEqual(seen,[['socket error',4023,100]])
})

test('a permanently missing interior receipt must not direct a stale restart at six',t=>{
  const {tick,emit,voice,count,sockets}=staged(t)
  count.last=5;count.target=50
  emit('input_transcript.delta','Resume counting')
  emit('output_transcript.delta','6 7')
  for(let n=6;n<=7;n++){
    voice(20)
    for(let i=0;i<20;i++)tick(i===0||n===6&&i===2?0:1)
    tick(1)
    if(n===6)for(let i=0;i<14;i++)tick()
  }
  assert.ok(tick(2,1)&8);tick()
  emit('started');emit('input_transcript.delta','Continue counting')
  const instruction=sockets.at(-1).sent.filter(x=>x.type==='session.instructions.append').at(-1)
  assert.match(instruction.content,/uncertain/)
  assert.equal(count.last,5)
})
test('disconnect during handoff transfers only unsent frames and ignores stale recognition',t=>{
  const {tick,emit,voice,sockets,logs}=staged(t)
  emit('input_transcript.delta','Count');voice(10);tick()
  tick(1,1,71);tick(0,8,72)
  for(let i=73;i<90;i++)tick(0,8,i)
  emit('started')
  tick(0,8,90)
  sockets[1].socket.emit('close')
  sockets[1].emitDelta('input_transcript.delta','stale')
  emit('started')
  for(let i=91;i<110;i++)tick(0,8,i)
  assert.ok(!logs.includes('handoff recognized'))
  emit('input_transcript.delta','Stop')
  assert.equal(logs.filter(l=>l==='handoff recognized').length,1)
  const pcm=sockets.slice(1).flatMap(s=>s.sent.filter(x=>x.type==='session.input_audio.append')
    .map(x=>Buffer.from(x.audio,'base64').readInt16LE()))
  assert.deepEqual(pcm,Array.from({length:39},(_,i)=>(71+i)*11))
})

test('two scoped interruptions route scripted answers and resume 6 then 12 through 50',t=>{
  const {tick,emit,voice,sockets,logs,count}=staged(t)
  const input=text=>emit('input_transcript.delta',text)
  function play(text,interrupt){
    emit('output_transcript.delta',text+' ')
    voice(12)
    for(let i=0;i<12;i++)assert.ok(tick(i?1:0)&1)
    tick(1)
    if(interrupt){
      assert.ok(tick(2,1)&8)
      tick()
      emit('started')
    }else for(let i=0;i<15;i++)tick()
  }
  input('Count from one to fifty, one number per second.')
  for(let n=1;n<=50;n++){
    const cut=n===5||n===11
    play(String(n),cut)
    if(!cut)continue
    input(n===5?'What is two plus two?':'How many days in a week?')
    play(n===5?'Four.':'Seven.',false)
    input('Resume counting')
    const instruction=sockets.at(-1).sent.filter(x=>x.type==='session.instructions.append').at(-1)
    assert.ok(instruction.content.includes('Say '+(n+1)+' first'))
  }
  assert.equal(sockets.length,3)
  assert.equal(logs.filter(l=>l==='handoff recognized').length,2)
  assert.equal(count.stopped,true)
  voice(12)
  assert.equal(tick()&1,0)
})

test('silent replacement transcript cannot become a completed exchange, next audible turn can',async t=>{
  const saved=[]
  const {tick,emit,voice}=staged(t,async op=>{if(op.op==='remember')saved.push(op.assistant);return {}})
  async function settle(){
    for(let i=0;i<130;i++)tick()
    await new Promise(resolve=>setImmediate(resolve))
    tick()
    await new Promise(resolve=>setImmediate(resolve))
  }
  emit('input_transcript.delta','Count')
  voice(10);tick();tick(1,1);tick();emit('started')
  emit('input_transcript.delta','Two plus two?')
  emit('output_transcript.delta','Four.')
  emit('output_audio.delta',Buffer.alloc(960*10).toString('base64'))
  await settle()
  assert.deepEqual(saved,[])
  emit('input_transcript.delta','What is three plus two?')
  emit('output_transcript.delta','Five.')
  voice(10)
  for(let i=0;i<10;i++)assert.ok(tick(i?1:0)&1)
  tick(1)
  await settle()
  assert.deepEqual(saved,['Five.'])
})

test('recognized interruption with silence gets one repeat signal and keeps the mic open',async t=>{
  const {tick,emit,voice,sockets}=staged(t)
  emit('input_transcript.delta','Count')
  voice(10);tick();tick(1,1);tick();emit('started')
  emit('input_transcript.delta','Two plus two?')
  const flags=[]
  for(let i=0;i<350;i++){
    if(i%10===0)emit('output_audio.delta',Buffer.alloc(960*10).toString('base64'))
    flags.push(tick())
    if(i===110)await new Promise(resolve=>setImmediate(resolve))
  }
  assert.equal(flags.filter(f=>f===130).length,1)
  assert.ok(flags.every(f=>!(f&4)))
  assert.equal(sockets.length,2)
  emit('input_transcript.delta','What is two plus two?')
  voice(10)
  assert.ok(tick()&1)
})
