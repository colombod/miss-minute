// One counter per provider socket, including connections retired by a cut.
export function liveMeter(record,clock=Date.now){
  let start,latest,finished=false
  return {
    start(){start=clock()},
    observe(event){
      if(finished||start===undefined)return
      if(event.type==='session.usage.updated'||event.type==='session.closed'){
        const u=event.usage
        const paused=u?.paused_seconds??0
        if(Number.isSafeInteger(u?.seconds)&&u.seconds>=0&&u.seconds>=(latest?.seconds??0)&&
          Number.isSafeInteger(paused)&&paused>=0&&paused<=u.seconds&&
          (u.active_seconds===undefined||u.active_seconds===u.seconds-paused))latest=u
        if(event.type==='session.closed')this.finish(u===latest&&!!u)
      }
    },
    finish(final=false){
      if(finished||start===undefined)return
      finished=true
      const seconds=final?latest.seconds:Math.max(15,latest?.seconds??0,Math.ceil((clock()-start)/1000))
      const paused=Math.max(0,Math.min(seconds,latest?.paused_seconds??0))
      record({model:'gpt-live-1.1',seconds,paused,final,reportedSeconds:latest?.seconds??null,
        usd:((seconds-paused)*.05+paused*.02)/60})
    }
  }
}

function units(n){
  if(!Number.isSafeInteger(n)||n<0)throw Error('Missing or invalid usage')
  return n
}
export function luna(u){
  const input=units(u.input_tokens??u.inputTokens),output=units(u.output_tokens??u.outputTokens)
  const cached=units(u.input_tokens_details?.cached_tokens??u.cacheReadTokens??0)
  const details=u.input_tokens_details
  const write=units(details?.cache_write_tokens??u.cacheWriteTokens??0)
  const split=details?.cache_write_tokens_details
  const write30m=split?units(split.ttl_30m_tokens):0
  const write12h=split?units(split.ttl_12h_tokens):0
  if(split&&write30m+write12h!==write)throw Error('Invalid retention breakdown')
  if(cached+write>input)throw Error('Invalid cached usage')
  const long=input>272000
  return {model:'gpt-6-luna',input,output,cached,write,write30m,write12h,writeUnspecified:split?0:write,reasoning:u.output_tokens_details?.reasoning_tokens??null,
    usd:((input-cached-write)*.1+cached*.01+write30m*.125+(write-write30m)*.25)*(long?2:1)/1e6+output*(long?.75:.5)/1e6}
}
export function mini(u){
  const d=u.input_token_details,o=u.output_token_details,c=d.cached_tokens_details
  const i=units(d.text_tokens),a=units(d.audio_tokens),ot=units(o.text_tokens),oa=units(o.audio_tokens)
  const ct=units(c?.text_tokens??0),ca=units(c?.audio_tokens??0)
  if(ct>i||ca>a||(d.cached_tokens??ct+ca)!==ct+ca||(u.input_tokens??i+a)!==i+a||
      (u.output_tokens??ot+oa)!==ot+oa||d.image_tokens||c?.image_tokens)throw Error('Invalid cache split')
  return {model:'gpt-realtime-2.1-mini',input:i+a,cached:ct+ca,output:ot+oa,audioIn:a,audioOut:oa,textIn:i,textOut:ot,cachedText:ct,cachedAudio:ca,
    usd:((i-ct)*.60+(a-ca)*10+ct*.06+ca*.30+ot*2.4+oa*20)/1e6}
}
