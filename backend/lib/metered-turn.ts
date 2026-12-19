import {reserve} from './budget.ts'
import {mini} from './meter.mjs'
import {reply,type Turn} from './realtime.ts'

// Both the hosted function and loopback server must use the same persistent cap.
export function meteredTurn(id:string,route?:Parameters<typeof reply>[5],admit=reserve,invoke=reply) {
  return async (pcm:Buffer,history:Turn[],key:string)=>{
    const settle=await admit(id,'turn').catch(()=>{throw Error('budget_unavailable')})
    const seconds=pcm.length/48000
    const rows:Parameters<typeof settle>[0]=[]
    let success=false
    try {
      const result=await invoke(pcm,history,key,undefined,undefined,route,u=>{
        if(u)rows.push(mini(u))
      })
      success=true
      return result
    } finally {
      // Preserve partial usage if transcription or playback fails later.
      const transcription={model:'gpt-realtime-whisper',seconds,usd:seconds*.017/60,final:success}
      await settle([...rows,transcription],success&&rows.length===1)
    }
  }
}
