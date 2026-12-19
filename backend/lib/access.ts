import {verify} from 'node:crypto'

// Only the pairing utility can mint a credential. The signed workspace ID is
// the only input to session routing. The request never chooses a storage path.
export function workspace(auth:string|null,publicKey:string):string|null{
  const match=/^Bearer (mma1\.miss-minute\.([0-9a-f]{32}))\.([a-zA-Z0-9_-]{86})$/.exec(auth||'')
  if(!match)return null
  const signature=Buffer.from(match[3],'base64url')
  if(signature.toString('base64url')!==match[3] ||
     !verify(null,Buffer.from(match[1]),publicKey,signature))return null
  return match[2]
}

// Separate expiring credential for an Observatory principal. Only the metered
// profile POST accepts it. It cannot consume the wearable's audio or send jobs.
export function profilePrincipal(auth:string|null,publicKey:string,now=Date.now()){
  const m=/^Bearer (mma1\.profile\.([0-9a-f]{32})\.(\d{10}))\.([a-zA-Z0-9_-]{86})$/.exec(auth||'')
  if(!m||Number(m[3])*1000<=now)return null
  const sig=Buffer.from(m[4],'base64url')
  return sig.toString('base64url')===m[4]&&verify(null,Buffer.from(m[1]),publicKey,sig)?m[2]:null
}
