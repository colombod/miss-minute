import {test} from 'node:test'
import assert from 'node:assert/strict'
import {mkdtempSync,mkdirSync,copyFileSync,writeFileSync,rmSync} from 'node:fs'
import {tmpdir} from 'node:os'
import {join} from 'node:path'
import {spawn} from 'node:child_process'
import {once} from 'node:events'

// Run the actual frame loop in a temporary project. No badge, credentials
// or network access are needed. The fake SDK deliberately sends late audio.
test('tap flushes output, ignores stale deltas and commits only the next played reply',async t=>{
  const dir=mkdtempSync(join(tmpdir(),'minute-stream-'))
  t.after(()=>rmSync(dir,{recursive:true,force:true}))
  const sdk=join(dir,'node_modules/@openai/agents-realtime')
  mkdirSync(sdk,{recursive:true})
  mkdirSync(join(dir,'live'))
  mkdirSync(join(dir,'.private'))
  writeFileSync(join(dir,'.private/badge.token'),'fixture')
  mkdirSync(join(dir,'backend/lib'),{recursive:true})
  for(const file of ['speech.mjs','conversation.mjs'])
    copyFileSync(new URL('../backend/lib/'+file,import.meta.url),join(dir,'backend/lib',file))
  copyFileSync(new URL('session.mjs',import.meta.url),join(dir,'live/session.mjs'))
  writeFileSync(join(sdk,'package.json'),JSON.stringify({type:'module',main:'index.js'}))
  writeFileSync(join(sdk,'index.js'),`
    import {EventEmitter} from 'node:events'
    globalThis.fetch=async (url,{body})=>{
      const data=JSON.parse(body)
      if(data.op==='remember')console.error('checkpoint '+data.assistant)
      return Response.json({history:[],value:'test'})
    }
    export class RealtimeAgent {}
    export class RealtimeSession extends EventEmitter{
      count=0
      transport={sendEvent:()=>{}}
      async connect(){}
      close(){}
      interrupt(){this.emit('audio_interrupted')}
      sendAudio(){
        const n=++this.count
        const send=(type,fields)=>this.emit('transport_event',{type,...fields})
        if(n===1||n===4){
          const id=String(n)
          send('input_audio_buffer.speech_started',{item_id:id})
          send('conversation.item.input_audio_transcription.completed',{item_id:id,transcript:'hello'})
          send('response.created',{response:{id}})
          this.emit('audio',{responseId:id,data:Buffer.alloc(3840,n)})
          send('response.output_audio_transcript.done',{response_id:id,transcript:'answer-'+n})
          send('response.done',{response:{id,status:'completed'}})
        }
        if(n===3||n===5)this.emit('audio',{responseId:'1',data:Buffer.alloc(3840,9)})
      }
    }
  `)
  const child=spawn(process.execPath,['live/session.mjs'],{cwd:dir,env:{}})
  t.after(()=>{if(child.exitCode===null)child.kill()})
  let log=''
  child.stderr.on('data',data=>{log+=data})
  const read=async n=>{
    for(;;){
      const b=child.stdout.read(n)
      if(b)return b
      if(child.stdout.readableEnded)throw Error(log)
      await once(child.stdout,'readable')
    }
  }
  assert.equal((await read(1)).toString(),'R')
  const result=[]
  for(let i=0;i<9;i++){
    const buffer=Buffer.alloc(961)
    if(i===2)buffer[0]=1
    child.stdin.write(buffer)
    const frame=await read(961)
    result.push(frame[1])
  }
  const done=once(child,'exit')
  child.stdin.end()
  assert.equal((await done)[0],0)
  assert.deepEqual(result,[1,1,0,4,4,4,4,0,0])
  assert.match(log,/checkpoint answer-4/)
  assert.doesNotMatch(log,/checkpoint answer-1/)
})
