import {Controller} from '../interrupt-control/controller.mjs'
import {SpeechGate} from '../../backend/lib/vad.mjs'
import {policy} from '../../backend/lib/voice-policy.mjs'
import {convert} from '../../backend/lib/ima.mjs'
import {unpack} from '../../backend/lib/wire.mjs'

// Host reference. The playback worker owns all state transitions. The
// asynchronous classifier can only send a decision for a specific ticket.
export class Session {
  output=new Controller(20)
  listening=true
  ticket=null
  captures=0
  recent=[]
  batch=[]
  gate=new SpeechGate(undefined,policy.duplexPreRoll)
  pauses=[]
  cuts=[]
  expired=[]
  vetoed=[]
  startOutput(){
    if(!this.listening||this.ticket)throw Error('output already active')
    this.listening=false
  }
  capture(pcm,edge,veto){
    const c=this.output
    const seq=c.capture()
    if(this.ticket&&!c.pending){
      this.expired.push(this.ticket.id)
      this.ticket=null
    }
    if(edge&&!this.listening&&!this.ticket){
      if(veto)this.vetoed.push(seq*20)
      else {
        const t=c.suspect(c.epoch,seq)
        if(t){
          this.ticket={...t,opened:seq}
          this.pauses.push({id:t.id,at:seq*20,epoch:t.epoch})
        }
      }
    }
    const raw=Buffer.alloc(961)
    raw[0]=12
    pcm.copy(raw,1)
    const block=convert(raw,true)
    block[243]|=((veto?4:0)|(edge?2:0)|(this.ticket?8:0))<<4
    this.batch.push(block)
    this.captures++
    return seq
  }
  async classify(){
    if(this.batch.length<3)return
    const t=this.ticket
    const c=this.output
    const g=this.gate
    for(const frame of unpack(Buffer.concat(this.batch),true,true,true)){
      const clean=Buffer.alloc(960)
      if(!(frame.evidence&4))for(let j=0;j<960;j+=2){
        clean.writeInt16LE(Math.max(-32768,Math.min(32767,frame.pcm.readInt16LE(j)*policy.gain)),j)
      }
      // The unblanked decoded frame stays in local pre-roll. Only the
      // veto-filtered copy reaches inference. No held-state support vote.
      this.recent.push({seq:g.tick+1,pcm:frame.pcm})
      if(this.recent.length>policy.duplexPreRoll)this.recent.shift()
      g.push(clean,false,false,false)
    }
    this.batch=[]
    await g.chain
    if(g.failed||g.tick!==c.tick)throw Error('classifier discontinuity')
    if(t&&g.remote>t.opened&&g.remote<=c.tick&&c.tick-g.remote<=policy.agreement){
      this.commit(t,g.remote)
    }
  }
  commit(t,scoreTick){
    const c=this.output
    if(this.listening||!this.ticket||this.ticket.id!==t.id||
       scoreTick<=this.ticket.opened||scoreTick>c.tick||!c.decide(t,true))return
    this.ticket=null
    this.listening=true
    const audio=this.recent.slice()
    this.cuts.push({id:t.id,at:c.tick*20,scoreAt:scoreTick*20,
      first:audio[0].seq,last:audio.at(-1).seq,
      contiguous:audio.every((f,i)=>f.seq===audio[0].seq+i&&f.pcm.length===960),
      nonempty:audio.some(f=>f.pcm.some(Boolean))})
    // Never submit these archived frames to a provider.
    return audio
  }
}
