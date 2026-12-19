import {meteredTurn} from './lib/metered-turn.ts'
import {publicKey} from './lib/paired.ts'
import {createServer} from 'node:http'
import {readFile,writeFile,rename,unlink,mkdir} from 'node:fs/promises'
import {handler} from './lib/turn.ts'
const base = new URL('../.private/',import.meta.url)
await mkdir(base,{recursive:true, mode:0o700})
import {workspace} from './lib/access.ts'
function session(id){
const file = new URL('local-'+id+'.json',base)
const store={
  async load(){
    try{return JSON.parse(await readFile(file,'utf8'))}
    catch(e){if(e.code==='ENOENT')return {turns:[],updated:0};throw e}
  },
  async save(state){
    const temp=new URL('local.tmp',base)
    await writeFile(temp,JSON.stringify(state),{mode:0o600})
    await rename(temp,file)
  },
  async reset(){await unlink(file).catch(e=>{if(e.code!=='ENOENT')throw e})}
}
return handler(store,publicKey,process.env.OPENAI_API_KEY,meteredTurn(id))
}
let busy=false
createServer(async(req,res)=>{
  if(req.url!='/api/turn')return res.writeHead(404).end()
  if(busy)return res.writeHead(409).end()
  busy=true
  try{
    const id=workspace(req.headers.authorization,publicKey)
    if(!id)return res.writeHead(401).end()
    const run=session(id)
    const chunks=[]
    let length=0
    for await(const part of req){
      length+=part.length
      if(length>576000)return res.writeHead(413).end()
      chunks.push(part)
    }
    const result=await run(new Request('http://localhost/api/turn',{method:req.method,
      headers:req.headers,body:length?Buffer.concat(chunks):undefined}))
    res.writeHead(result.status,Object.fromEntries(result.headers))
    res.end(Buffer.from(await result.arrayBuffer()))
  }catch{res.writeHead(500).end()}finally{busy=false}
}).listen(8787,'127.0.0.1',()=>console.log('Miss Minute voice ready on loopback port 8787'))
