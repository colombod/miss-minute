import {test} from 'node:test'
import assert from 'node:assert/strict'
import {EventEmitter} from 'node:events'
import {ReplyScope} from '../lib/reply-scope.mjs'
import {liveConversation} from '../lib/live.mjs'
import {unpack} from '../lib/wire.mjs'
import {convert} from '../lib/ima.mjs'

test('only a current offer can retire a scoped answer',()=>{
  const scope=new ReplyScope(2)
  scope.begin()
  assert.equal(scope.offer(0,1),96)
  assert.equal(scope.offer(1,0),0)
  assert.equal(scope.offer(2,1),32)
  scope.begin()
  assert.equal(scope.offer(3,1),32)
  assert.equal(scope.take(4,1),undefined)
  assert.equal(scope.offer(4,2),96)
  scope.capture(1);scope.capture(2);scope.capture(3)
  assert.equal(scope.take(259,255),undefined)
  assert.deepEqual(scope.take(258,254),[2,3])
  assert.equal(scope.take(258,254),undefined)
})
test('two spoken cuts retain correction, reject stale input, then continue listening',async()=>{
  const sockets=[]
  function create(){
    const s=Object.assign(new EventEmitter(),{socket:new EventEmitter(),close(){},sent:[],send(x){this.sent.push(x)}})
    s.emitDelta=(kind,delta)=>s.emit('event',{type:'session.'+kind,delta})
    s.voice=()=>s.emitDelta('output_audio.delta',Buffer.alloc(960*10,32).toString('base64'))
    sockets.push(s)
    return s
  }
  const live=liveConversation({adaptive:true,duplex:true,scoped:true,lab:true,create,
    gate:{reset(){},push:pcm=>({pcm,onset:true})},box:{},id:'test',send:async()=>({}),log:()=>{}})
  const tick=(age=0,evidence=8,sample=0)=>{
    const pcm=Buffer.alloc(961)
    pcm[0]=age;pcm.writeInt16LE(sample,1)
    const wire=convert(pcm,true)
    wire[243]|=evidence<<4
    const [frame]=unpack(wire,true,true,true)
    return live.step(Buffer.concat([Buffer.of(frame.control&255),frame.pcm]),undefined,frame.control,frame.evidence)[0]
  }
  try{
    sockets[0].emitDelta('started')
    for(let i=0;i<2;i++){
      const s=sockets[i]
      s.emitDelta('input_transcript.delta','count')
      s.voice()
      assert.equal(tick(),99)
      assert.equal(tick(1,12,45),35)
      assert.ok(tick(1,1,87)&8)
      assert.equal(sockets.length,i+2)
      s.voice()
      sockets[i+1].emitDelta('started')
      assert.equal(tick(2,1)&9,0)
      await new Promise(resolve=>setTimeout(resolve,20))
      tick()
      const audio=sockets[i+1].sent.filter(x=>x.type==='session.input_audio.append')
      assert.deepEqual(audio.slice(0,2).map(x=>Buffer.from(x.audio,'base64').readInt16LE()),[495,957])
      assert.equal(sockets.length,i+2)
    }
    sockets[2].emitDelta('input_transcript.delta','next question')
    sockets[2].voice()
    assert.equal(tick(),99)
    assert.equal(tick(255,1),0)
    assert.equal(sockets.length,4)
  }finally{await live.close()}
})

test('a pause preserves the last real offer for exactly one cut',()=>{
  for(const gap of [1,3,27,35]){
    const scope=new ReplyScope(3)
    scope.begin()
    assert.equal(scope.offer(100,1),96)
    for(let i=1;i<=gap;i++){
      assert.equal(scope.offer(100+i,0),0)
      scope.capture(i)
    }
    const now=101+gap
    assert.equal(scope.take(now,1),undefined)
    assert.deepEqual(scope.take(now,gap+1),Array.from({length:Math.min(gap,3)},(_,i)=>Math.max(gap-3,0)+i+1))
    assert.equal(scope.take(now,gap+1),undefined)
    assert.equal(scope.offer(now,2),96)
    assert.equal(scope.take(now+1,gap+2),undefined)
  }
})
