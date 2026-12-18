// The badge reports the distance to the preceding DAC frame in bits 1..7.
// A zero means it played silence. Legacy clients have a fixed credit window.
export class Playout {
  frames=[]
  constructor(lead,silence){this.lead=lead;this.silence=silence}
  reference(control){
    if(control&1)this.frames.length=0
    const age=this.lead?this.lead+1:control>>>1
    return age&&age<=this.frames.length?this.frames.at(-age):this.silence
  }
  push(frame){
    this.frames.push(frame)
    if(this.frames.length>254)this.frames.shift()
  }
}
