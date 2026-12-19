// Memory-only transport. No listener, playback, serial or provider client.
import {createInterface} from 'node:readline'
import {readFileSync} from 'node:fs'
import {generateKeyPairSync,sign} from 'node:crypto'
import {strict as assert} from 'node:assert'
import {admit} from './bench/api/voice.mjs'
import {replay} from './bench/lib/adapter.mjs'
import {convert} from './bench/lib/ima.mjs'
import {liveConversation} from './bench/lib/live.mjs'
globalThis.fetch=()=>{throw Error('Network forbidden')}
const {publicKey,privateKey}=generateKeyPairSync('ed25519')
const payload='mma1.miss-minute.'+'a'.repeat(32)
const authorization='Bearer '+payload+'.'+sign(null,Buffer.from(payload),privateKey).toString('base64url')
const ping={authorization,'x-minute-check':'1'}
const h={authorization,'x-minute-lab':'1','x-minute-audio':'fd1','x-minute-scope':'1','x-minute-codec':'ima3','x-minute-sparse':'1','x-minute-buffer':'adaptive'}
assert.equal(admit({},publicKey),401)
assert.equal(admit(ping,publicKey),'check')
assert.equal(admit(ping),401)
assert.equal(admit(h,publicKey),'replay')
assert.equal(admit({...h,...ping},publicKey),403)
for(const k of Object.keys(h))assert.ok(Number.isInteger(admit({...h,[k]:'bad'},publicKey)))
assert.throws(()=>liveConversation({adaptive:true,lab:true,oneShot:true,scoped:true,duplex:true}))
let clock=100000;Date.now=()=>clock
const expired=replay();clock+=60000;assert.throws(()=>expired.batch(Buffer.alloc(732)))
const missing=replay()
for(let i=0;i<750;i+=3){clock+=60;missing.batch(Buffer.alloc(732));await missing.classified()}
assert.throws(()=>missing.batch(Buffer.alloc(732)))
await missing.close()
const runner=replay()
const ask=new Map([2,5].map(k=>[k,readFileSync(new URL('ask'+k+'.pcm',import.meta.url))]))
let pos=0,pcm=null,cut=0,asked=0
for await(const line of createInterface({input:process.stdin})){
  if(line==='done'){runner.finish();assert.equal(cut,2);assert.equal(asked,2);await runner.close();break}
  const up=[]
  for(const [age,vote,prompt] of JSON.parse(line)){
    if(prompt){
      assert.equal(prompt,[2,5][asked++])
      pcm=ask.get(prompt);pos=-5*960
    }
    const src=Buffer.alloc(961);src[0]=age
    if(pcm&&pos>=0&&pos<pcm.length)pcm.copy(src,1,pos,pos+960)
    if(pcm)pos+=960
    const enc=convert(src,true)
    enc[243]|=(vote?1:8)<<4
    up.push(enc)
  }
  clock+=60
  const down=runner.batch(Buffer.concat(up))
  await runner.classified()
  let off=0
  const out=[]
  for(let i=0;i<3;i++){
    const flags=down[off]
    if(flags&8)cut++
    if(flags&1){
      const samples=convert(down.subarray(off,off+244),false)
      let ref=[0,0]
      for(let j=0;j<480;j++)ref[Math.floor(j/240)]+=Math.abs(samples.readInt16LE(1+j*2))/240
      out.push([flags,...ref]);off+=244
    }else{out.push([flags,0,0]);off++}
  }
  assert.equal(off,down.length)
  console.log(JSON.stringify(out))
}
