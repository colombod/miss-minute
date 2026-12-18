import {createHash} from 'node:crypto'
import {workspace} from './lib/access.mjs'
import cfg from './public.json' with {type:'json'}
export const hash=b=>createHash('sha256').update(b).digest('hex')
function allowed(){
  return Date.now()<cfg.expires&&!['OPENAI_API_KEY','TS_AUTHKEY','AI_GATEWAY_API_KEY','EVE_SIGNING_KEY'].some(k=>process.env[k])
}
export const device=req=>allowed()&&workspace(req.headers.authorization,cfg.publicKey)===cfg.workspace
export const admin=req=>allowed()&&hash((req.headers.authorization||'').replace(/^Bearer /,''))===cfg.adminHash
