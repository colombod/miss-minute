// Sequence numbers are absolute for one authenticated socket. An interruption
// identifies a recently rendered offer by age, never by a wrapping turn ID.
export class ReplyScope {
  current=0
  sent=0
  offers=new Set()
  frames=[]
  constructor(limit){this.limit=limit}
  begin(){
    ++this.current
    this.offers.clear()
    this.frames=[]
  }
  offer(seq,generation){
    this.offers.delete(seq-254)
    if(!generation)return 0
    const first=this.sent!==generation
    this.sent=generation
    if(generation===this.current)this.offers.add(seq)
    return 32|(first?64:0)
  }
  capture(pcm){
    if(!this.offers.size)return
    this.frames.push(pcm)
    if(this.frames.length>this.limit)this.frames.shift()
  }
  take(seq,age){
    if(age<1||age>254||!this.offers.has(seq-age))return
    const frames=this.frames
    this.begin()
    return frames
  }
}
