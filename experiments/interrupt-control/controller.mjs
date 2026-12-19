// Laboratory protocol. Each packet owns one 20 ms frame. The sink is
// synchronous and must report exactly how many samples it accepted.
export class Controller {
  tick=0
  epoch=1
  serial=0
  lastEdge=0
  pending=null
  head=0
  next=0
  offset=0
  queue=[]
  fault=null
  refused=0
  constructor(window=10) {
    if(!Number.isInteger(window)||window<1||window>240)throw RangeError('window')
    this.window=window
  }
  fail(reason) {
    this.fault=reason
    throw Error(reason)
  }
  capture() {
    this.tick++
    if(this.pending&&this.tick>=this.pending.expires)this.pending=null
    return this.tick
  }
  offer(epoch,id,pcm) {
    if(this.fault||epoch!==this.epoch||id<this.next)return false
    if(id!==this.next||pcm.length!==480)this.fail('invalid sequence or frame')
    if(this.queue.length===240)this.fail('source overrun')
    this.queue.push(pcm.slice())
    this.next++
    return true
  }
  suspect(epoch,edge) {
    if(this.fault||epoch!==this.epoch||edge!==this.tick||edge<=this.lastEdge)return null
    this.lastEdge=edge
    if(this.pending)return null
    if(this.queue.length+this.window>240){this.refused++;return null}
    return this.pending=Object.freeze({epoch,id:++this.serial,expires:this.tick+this.window})
  }
  decide({epoch,id},accept) {
    const p=this.pending
    if(this.fault||!p||epoch!==p.epoch||id!==p.id||this.tick>=p.expires)return false
    this.pending=null
    if(accept){
      this.epoch++
      this.queue=[]
      this.head=this.offset=this.next=0
    }
    return true
  }
  render(write) {
    if(this.fault||this.pending||!this.queue.length)return 0
    const part=this.queue[0].subarray(this.offset,this.offset+240-this.offset%240)
    let n
    try { n=write(part,this.epoch,this.head,this.offset) }
    catch { this.fail('unknown write boundary') }
    if(!Number.isInteger(n)||n<0||n>part.length)this.fail('unknown write boundary')
    this.offset+=n
    if(this.offset===480){this.queue.shift();this.head++;this.offset=0}
    return n
  }
}
