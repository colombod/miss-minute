// Minimal persistent storage double for profile-restart.mjs. No remote access.
import assert from 'node:assert/strict'
import {randomUUID,createHash} from 'node:crypto'
import {readFileSync,writeFileSync} from 'node:fs'

export class BlobPreconditionFailedError extends Error {}
function file(key,options){
  assert.equal(options.storeId,'fixture')
  assert.equal(options.access,'private')
  assert.match(key,/^eve\/memory\/file\/memscope1_[a-zA-Z0-9_-]+\/MEMORY\.md$/)
  return createHash('sha256').update(key).digest('hex')+'.json'
}
function load(path){
  try{return JSON.parse(readFileSync(path,'utf8'))}
  catch(error){if(error.code!=='ENOENT')throw error}
}
export async function get(key,options){
  assert.equal(options.useCache,false)
  const record=load(file(key,options))
  return record?{statusCode:200,stream:new Response(record.content).body,blob:{etag:record.etag}}:null
}
export async function put(key,content,options){
  const path=file(key,options),old=load(path)
  if(options.ifMatch!==old?.etag||!!old!==options.allowOverwrite)throw new BlobPreconditionFailedError()
  const etag=randomUUID()
  writeFileSync(path,JSON.stringify({content,etag}),{mode:0o600})
  return {etag}
}
