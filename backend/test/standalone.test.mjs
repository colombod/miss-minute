import {test} from 'node:test'
import assert from 'node:assert/strict'
import {readFileSync,readdirSync} from 'node:fs'
import {LiveTurns} from '../lib/live-turn.mjs'
import {standaloneReply} from '../lib/standalone.mjs'

test('standalone has no worker endpoint, dispatch client or private network dependency',()=>{
  const base=new URL('../',import.meta.url)
  assert.deepEqual(readdirSync(new URL('api/',base)).sort(),['dream.ts','inbox.ts','turn.ts','usage.ts','voice.ts'])
  for(const dir of ['api/','lib/']){
    for(const name of readdirSync(new URL(dir,base))){
      if(!/\.(ts|mjs)$/.test(name)||name==='eve-client.mjs')continue
      const src=readFileSync(new URL(dir+name,base),'utf8')
      assert.doesNotMatch(src,/TS_AUTHKEY|MINUTE_DIRECTORY|MINUTE_HANDOFF_TRANSPORT|amplifier-srv|\/api\/(?:wrath|tunnel|directory)|minute\/wrath\/|miss-minute-constellation-|worker-wrath|tailscale\.com/i,name)
    }
  }
})
test('old send, confirm and status requests cannot dispatch or call the profile',async()=>{
  for(const text of ['Ask my agent to check trains','Tell Envy to reply with silver moon','Tell Wrath hello','Agent status','Confirm send.','What is Wraith working on?']){
    const replies=[]
    const unexpected=()=>assert.fail('unexpected external call')
    const turns=new LiveTurns({route:unexpected,box:{load:unexpected,save:unexpected},consult:unexpected,
      review:unexpected,report:(_,line)=>replies.push(line),log:unexpected})
    turns.input(text,0)
    turns.delegate('model-request')
    turns.tick(2000,true)
    await new Promise(resolve=>setImmediate(resolve))
    assert.equal(replies.length,1)
    assert.match(replies[0],/can’t contact other agents/)
    assert.equal(turns.turn.key,undefined)
  }
})
test('normal questions, counting, profile requests and task lists still work',async()=>{
  for(const text of ['Tell me a story','Count to fifty','What does envy mean?','Which constellation is Orion?','Remember my favorite color','List tasks'])
    assert.equal(standaloneReply(text),undefined)
  const replies=[]
  const t=new LiveTurns({consult:async()=> 'Pear',review:async()=>({line:'Two tasks'}),
    report:(_,line)=>replies.push(line),log:event=>assert.equal(event,'eve result')})
  for(const input of ['What is my favorite fruit?','List tasks']){
    t.input(input,0);t.tick(2000,true)
    await new Promise(resolve=>setImmediate(resolve))
  }
  assert.deepEqual(replies,['Pear','Two tasks'])
})
