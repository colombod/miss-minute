import {generateKeyPairSync,sign,randomBytes,createHash} from 'node:crypto'
import {writeFileSync} from 'node:fs'
const {publicKey,privateKey}=generateKeyPairSync('ed25519')
const id=()=>randomBytes(16).toString('hex')
const token=id=>{
  const subject='mma1.miss-minute.'+id
  return subject+'.'+sign(null,Buffer.from(subject),privateKey).toString('base64url')
}
const workspace=id(),admin=id()+id()
const save=(name,data)=>writeFileSync('.private/gate-d/'+name,data,{mode:0o600,flag:'wx'})
save('device',token(workspace))
save('foreign',token(id()))
save('admin',admin)
save('public.json',JSON.stringify({workspace,publicKey:publicKey.export({type:'spki',format:'pem'}),adminHash:createHash('sha256').update(admin).digest('hex'),expires:Date.now()+7*86400000}))
