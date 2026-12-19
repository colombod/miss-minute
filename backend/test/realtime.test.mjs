import {test} from 'node:test'
import assert from 'node:assert/strict'
import {once} from 'node:events'
import {WebSocketServer} from 'ws'
import {reply} from '../lib/realtime.ts'

async function simulate(t,finish,input=Buffer.alloc(48000),usage) {
  const mock=new WebSocketServer({host:'127.0.0.1',port:0})
  t.after(()=>mock.close())
  await once(mock,'listening')
  const seen=[]
  mock.on('connection',client=>{
    const send=e=>client.send(JSON.stringify(e))
    client.on('message',raw=>{
      const event=JSON.parse(raw.toString())
      seen.push(event)
      if(event.type==='session.update')send({type:'session.updated'})
      if(event.type==='response.create')finish(send)
    })
  })
  const result=reply(input,[{user:'one',assistant:'two'}],'fake','mock',
    'ws://127.0.0.1:'+mock.address().port,undefined,usage)
  return {seen,result}
}
test('replays both roles, commits one turn, waits for late transcript and joins audio',async t=>{
  const {seen,result}=await simulate(t,send=>{
    for(const delta of ['AAE=','AgM='])send({type:'response.output_audio.delta',delta})
    send({type:'response.output_audio_transcript.done',transcript:'answer'})
    send({type:'response.done',response:{status:'completed'}})
    send({type:'conversation.item.input_audio_transcription.completed',transcript:'question'})
  })
  assert.deepEqual(await result,{pcm:Buffer.from([0,1,2,3]),turn:{user:'question',assistant:'answer'}})
  assert.equal(seen[0].session.audio.input.turn_detection,null)
  assert.deepEqual(seen.filter(e=>e.item).map(e=>e.item.role),['user','assistant'])
  assert.deepEqual(seen.slice(-4).map(e=>e.type),['input_audio_buffer.append','input_audio_buffer.append',
     'input_audio_buffer.commit','response.create'])
})
test('rejects truncated output',async t=>{
  const {result}=await simulate(t,send=>send({type:'response.done',response:{status:'incomplete'}}))
  await assert.rejects(result,/incomplete/)
})
test('spoken inbox uses one text request, no audio input or transcription, and records usage',async t=>{
  const rows=[]
  const {seen,result}=await simulate(t,send=>{
    send({type:'response.output_audio.delta',delta:'AAE='})
    send({type:'response.output_audio_transcript.done',transcript:'Clock ready.'})
    send({type:'response.done',response:{status:'completed',usage:{input_tokens:64,output_tokens:30}}})
  },'Clock ready.',u=>rows.push(u))
  assert.equal((await result).pcm.length,2)
  assert.deepEqual(seen.map(x=>x.type),['session.update','response.create'])
  assert.equal(seen[0].session.audio.input.transcription,undefined)
  assert.deepEqual(seen[1].response.input,[])
  assert.match(seen[1].response.instructions,/"Clock ready\."$/)
  assert.deepEqual(rows,[{input_tokens:64,output_tokens:30}])
})
test('spoken inbox rejects empty audio even with a transcript',async t=>{
  const {result}=await simulate(t,send=>{
    send({type:'response.output_audio_transcript.done',transcript:'Clock ready.'})
    send({type:'response.done',response:{status:'completed'}})
  },'Clock ready.')
  await assert.rejects(result,/incomplete/)
})
test('a recovery response receives only the current question and no microphone waveforms or history',async t=>{
  const question='What is seven plus five?'
  const {seen,result}=await simulate(t,send=>{
    send({type:'response.output_audio.delta',delta:'AAE='})
    send({type:'response.output_audio_transcript.done',transcript:'Twelve.'})
    send({type:'response.done',response:{status:'completed'}})
  },{question})
  assert.equal((await result).turn.assistant,'Twelve.')
  assert.deepEqual(seen.map(x=>x.type),['session.update','response.create'])
  assert.equal(seen[0].session.max_output_tokens,160)
  assert.equal(seen[0].session.audio.input.transcription,undefined)
  assert.deepEqual(seen[1].response.input,[{type:'message',role:'user',content:[{type:'input_text',text:question}]}])
})
