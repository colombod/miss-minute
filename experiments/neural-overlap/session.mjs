import {liveConversation} from '../../backend/lib/live.mjs'
import {NeuralGate,LocalFront} from './adapter.mjs'

// One paired stream per conversation. The caller must supply a local provider.
// There is deliberately no network listener, token or cloud provider fallback.
export async function pairedSession({create,log=()=>{},python=process.env.FRONT_PYTHON??'.private/neural-overlap/run'}){
  if(typeof create!=='function')throw Error('missing local provider')
  const worker=new LocalFront(python)
  const gate=new NeuralGate()
  let agent,closed=false,inflight=null,epoch=0,expected=0
  try{
    await worker.ready()
    agent=liveConversation({gate,create,duplex:true,adaptive:true,lab:true,
      send:async()=>({}),route:async()=>undefined,id:'offline',box:{},log})
  }catch(e){
    await worker.finish().catch(()=>{})
    throw e
  }
  let closing
  function close(){
    if(!closing){
      closed=true
      closing=(async()=>{
        await inflight?.catch(()=>{})
        gate.reset()
        try{await agent.close()}finally{await worker.finish()}
      })()
    }
    return closing
  }
  async function submit(packet,receipt){
    // Receipt is the previous played packet's absolute sequence, never a VAD bit.
    if(closed||inflight||!Buffer.isBuffer(packet)||packet.length!==1284||
        packet.readUInt32LE()!==expected||expected>=0xffffffff||
        (receipt!==null&&(!Number.isSafeInteger(receipt)||receipt<0||
          receipt>=expected||expected-receipt>254))){
      await close()
      throw Error('invalid paired stream')
    }
    const seq=expected
    try{
      inflight=worker.push(seq,packet.subarray(4))
      const {decision,audio}=await inflight
      if(closed)throw Error('closed during capture')
      const control=receipt===null?0:(seq-receipt)*2
      gate.onset=!!decision
      const [flags,frame]=agent.step(Buffer.concat([Buffer.of(control&255),audio]),undefined,control,0)
      if(flags&4)throw Error('conversation ended')
      expected++
      if(flags&8)epoch++
      return {seq,epoch,flags,frame,decision}
    }catch(error){
      await close()
      throw error
    }finally{inflight=null}
  }
  return {submit,close}
}
