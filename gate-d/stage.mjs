import {readFileSync as read, writeFileSync, mkdirSync, readdirSync} from 'node:fs'
import {createHash} from 'node:crypto'
import {stripTypeScriptTypes} from 'node:module'
const files=[]
const add=(file,data)=>files.push({file,data})
for(const folder of ['','api/'])for(const name of readdirSync('gate-d/'+folder)){
  if((name.endsWith('.mjs')||name.endsWith('.json'))&&!['stage.mjs','identity.mjs','test.mjs'].includes(name))add(folder+name,read('gate-d/'+folder+name,'utf8'))
}
add('public.json',read('.private/gate-d/public.json','utf8'))
for(const name of ['access','store','outbox']){
 let code=read('backend/lib/'+name+'.ts','utf8').replace(/import type .*\nexport const session=.*$/ms,'').replace("'./store.ts'","'./store.mjs'")
 add('lib/'+name+'.mjs',stripTypeScriptTypes(code))
}
for(const name of ['provisional','reply-scope','duplex-check','live','live-turn','count-progress','speech','voice-policy','vad','guard','review','ima','wire']){
 let code=read('backend/lib/'+name+'.mjs','utf8')
 if(name==='live')code=code.replace(/    consult:async[\s\S]*?    report:/,'    consult:async()=>undefined,\n    report:').replace(/^import .* from '(?:openai[^']*|\.\/eve.mjs)'$/gm,'').replace('()=>new LiveWS(new OpenAI())','()=>{throw Error("No provider")}').replace('return consult(id,text,signal)','throw Error("No lookup")')
 add('lib/'+name+'.mjs',code)
}
for(const {file,data} of files){
 if(file==='lib/live.mjs'&&/fetch\(|LiveWS|new OpenAI/.test(data))throw Error('External call in simulation')
 if(/from ['"]openai|new LiveWS|process\.env\.OPENAI|from ['"]\.\/eve/.test(data))throw Error(file)
}
const dst='.private/gate-d/stage/'
mkdirSync(dst+'api',{recursive:true})
mkdirSync(dst+'lib',{recursive:true})
for(const {file,data} of files)writeFileSync(dst+file,data)
const digest=createHash('sha256').update(JSON.stringify(files)).digest('hex')
writeFileSync('.private/gate-d/'+digest+'.json',JSON.stringify(files))
console.log(digest)
