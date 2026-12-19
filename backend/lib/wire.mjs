import {convert} from './ima.mjs'
// ima3 uses one byte for playback age and reserves 255 for physical stop.
// Internally use a full JS number so age 128+ cannot wrap into the tap bit.
export function unpack(packet,batched,compact,duplex=false){
  const frames=[]
  for(let offset=0;offset<packet.length;offset+=compact?244:961){
    const block=packet.subarray(offset,offset+(compact?244:961))
    const control=batched?(block[0]===255?1:block[0]*2):block[0]
    const pcm=compact?convert(block,false):block
    /** @type {{control:number,pcm:Buffer,evidence?:number}} */
    const frame={control,pcm:pcm.subarray(1)}
    if(duplex&&batched)frame.evidence=block[243]>>>4
    frames.push(frame)
  }
  return frames
}

// A stalled TCP connection can release several seconds of frames at once.
// Finish each batch's speech inference before submitting the next batch.
// The response for the current batch goes out immediately.
export class BatchOrder {
  queued=0
  chain=Promise.resolve()
  submit(frames,work,onError){
    if(this.queued+frames>240)return false
    this.queued+=frames
    this.chain=this.chain.then(work).catch(onError).finally(()=>{this.queued-=frames})
    return true
  }
}

// Zero PCM always has an all-zero IMA body. Preserve every control,
// including cut, idle and terminal, even for an otherwise silent batch.
export function downlink(blocks,sparse){
  return Buffer.concat(sparse?blocks.map(b=>b[0]&1?b:b.subarray(0,1)):blocks)
}

// One observer per badge socket. Record only what this endpoint saw.
export function voiceFailure(report){
  let recorded=false
  return (event,frames,quietMs)=>{
    if(recorded)return
    recorded=true
    report(event,frames,quietMs)
  }
}
