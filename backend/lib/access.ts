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
