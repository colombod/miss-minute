import {createHash, randomUUID, verify} from 'node:crypto'

export type Job = {id:string, phase:'draft'|'queued'|'claimed'|'done'|'unknown'|'cancelled',
  message:string, at:number, reply?:string}
export type Snapshot = {job?:Job, version?:string}
export interface Mailbox {
  privateRoute:boolean
  load():Promise<Snapshot>
  save(state:Snapshot):Promise<void>
}
export function workerWorkspace(auth:string|null,publicKey:string){
  const m=/^Bearer (mma1\.worker-wrath\.([0-9a-f]{32}))\.([a-zA-Z0-9_-]{86})$/.exec(auth||'')
  if(!m || !publicKey)return null
  const sig=Buffer.from(m[3],'base64url')
  return sig.toString('base64url')===m[3] && verify(null,Buffer.from(m[1]),publicKey,sig)?m[2]:null
}

const help='Wrath is the only connected agent. Say Ask Wrath followed by your message, then say Confirm send after the readback. Say Agent status to hear the reply.'
const draftTime=120000, queueTime=600000
const fresh=(job:Job,ms:number)=>Date.now()-job.at<ms

// Only current press-to-talk transcripts reach this parser. No model output,
// previous conversation or agent reply can trigger a dispatch.
export async function route(transcript:string, box:Mailbox):Promise<string|undefined>{
  const text=transcript.trim().replace(/^(?:hey |hi )?miss minutes?[,!:. ]+/i,'').trim()
  const cmd=text.toLowerCase().replace(/[.,!?:;]+/g,' ').replace(/\s+/g,' ').trim()
  const ask=/^(?:please\s+)?(?:ask|tell|message|send (?:a )?message to|hand off to|chiedi a|di[’']? a|manda un messaggio a)\s+(?:wrath|rath|my agent|the agent|il mio agente)\b[\s,:.\-–—]*(.+)$/is.exec(text)
  const confirm=/^(?:confirm send|send it|confirm send to (?:w?rath|my agent)|conferma invio|invia il messaggio)$/.test(cmd)
  const cancel=/^(?:cancel|cancel (?:the )?(?:handoff|message|draft)|annulla|annulla il messaggio)$/.test(cmd)
  const statusCmd=cmd.replace(/\b(?:w?rath|raff?|raph|wrath|rat)\b/g,'wrath')
  const status=/^(?:(?:w?rath|agent) status|(?:check )?(?:w?rath s|w?rath's|handoff|message) status|what did w?rath say|did w?rath (?:answer|reply)|stato (?:di )?w?rath|cosa ha detto w?rath)$/.test(statusCmd)
  if(!ask&&!confirm&&!cancel&&!status){
    if(/\b(?:hand ?off|agents?|delegate|w?rath)\b/i.test(cmd) &&
       /^(?:who|which|how|what|can |chi |quali |come |hand ?off|ask |message |send |tell |w?rath$)/i.test(cmd))return help
    return
  }
  const {job,version}=await box.load()
  const update=async(next:Job)=>box.save({job:next,version})
  const active=job?.phase==='queued'&&fresh(job,queueTime)
  if(ask){
    if(active||job?.phase==='claimed')return 'There is already a handoff in progress. Say Agent status.'
    const message=ask[1].trim()
    if(!/[\p{L}\p{N}]/u.test(message))return help
    if(message.length>220)return 'Please shorten the message for Wrath to 220 characters.'
    await update({id:randomUUID(),phase:'draft',message,at:Date.now()})
    return 'Draft to Wrath. '+message+' Say Confirm send, or Cancel.'
  }
  if(confirm){
    if(active||job?.phase==='claimed')return 'Already submitted. Say Agent status.'
    if(job?.phase!=='draft'||!fresh(job,draftTime))return 'No current draft. Say Ask Wrath followed by your message.'
    if(!box.privateRoute)return 'The private link to Wrath is offline. Nothing was sent.'
    await update({...job,phase:'queued',at:Date.now()})
    return 'Queued for Wrath. Say Agent status in a few seconds.'
  }
  if(cancel){
    if(job?.phase==='claimed')return 'The worker already picked this up. I cannot stop Wrath from here.'
    if(job?.phase!=='draft'&&!active)return 'There is no draft or queued message to cancel.'
    await update({...job,phase:'cancelled',message:'',at:Date.now()})
    return 'Cancelled before dispatch.'
  }
  if(!job)return 'No handoff yet. '+help
  switch(job.phase){
    case 'draft':return fresh(job,draftTime)?'Draft for Wrath. '+job.message+' Say Confirm send, or Cancel.':'The draft expired.'
    case 'queued':return active?'Waiting for the home worker.':'The message expired before pickup.'
    case 'claimed':return fresh(job,120000)?'The home worker picked it up. No reply yet.':'Delivery is uncertain. I will not resend automatically.'
    case 'done':return fresh(job,86400000)?'Wrath replied. '+job.reply:'The previous reply expired.'
    case 'unknown':return 'I could not verify the reply. I will not resend automatically.'
    case 'cancelled':return 'The message was cancelled.'
  }
}

export async function workerAction(input:unknown,box:Mailbox){
  if(!input||typeof input!=='object'||!('op' in input))throw Error('invalid operation')
  const {job,version}=await box.load()
  if(input.op==='claim'){
    if(job?.phase!=='queued'||!fresh(job,queueTime))return null
    if(!box.privateRoute||!('id' in input)||input.id!==job.id||
       !('digest' in input)||input.digest!==createHash('sha256').update(job.message).digest('hex'))return null
    await box.save({job:{...job,phase:'claimed',at:Date.now()},version})
    return {id:job.id}
  }
  if(input.op!=='finish'||!job||job.phase!=='claimed'||!('id' in input)||job.id!==input.id)
    throw Error('unmatched job')
  const reply='reply' in input&&typeof input.reply==='string'?input.reply.trim().slice(0,320):''
  await box.save({job:{...job,phase:reply?'done':'unknown',message:'',reply,at:Date.now()},version})
  return {ok:true}
}
