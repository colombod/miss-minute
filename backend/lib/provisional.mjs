import {policy} from './voice-policy.mjs'

// A local vote is authoritative for muting the DAC. Keep the upstream
// reply alive until the independent post-mute speech decision.
export const holdTicks=Math.ceil(policy.quietMs/20)
export function decide(owner,current,left,stop,speech,failed){
  if(stop||owner!==current)return 'cancel'
  if(speech||failed)return 'replace'
  return left<=1?'resume':'hold'
}

export class PlayoutHistory {
  items=[]
  last=-1
  offered(seq,generation,packet,receipt){
    while(this.items.length&&seq-this.items[0].seq>=policy.referenceLimit)this.items.shift()
    if(packet[0]&1)this.items.push({seq,generation,pcm:packet[1],receipt})
  }
  heard(seq){this.last=Math.max(this.last,seq)}
  detach(generation,now){
    const pending=this.items.filter(x=>x.generation===generation&&x.seq>this.last)
    this.items=[]
    if(!pending.length)return []
    // Keep original inter-word spacing. Each frame carries its old word
    // membership so a retransmission cannot count as a new word.
    const first=pending[0].seq
    const frames=Array(now-first).fill(null)
    for(const x of pending)frames[x.seq-first]=x
    return frames
  }
}
