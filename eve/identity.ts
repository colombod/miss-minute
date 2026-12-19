import {createHmac,timingSafeEqual} from 'node:crypto'

export function verifyCaller(header:string|null,key?:string,scope='create') {
  const match=/^Bearer (minute-eve-v1\.([a-f0-9]{32})\.(\d{10}))\.([a-f0-9]{64})$/.exec(header||'')
  if(!match||!key||key.length<40)return null
  const age=Math.floor(Date.now()/1000)-Number(match[3])
  if(age < -5||age>75)return null
  const digest=createHmac('sha256',key).update(match[1]+'\n'+scope).digest()
  return timingSafeEqual(digest,Buffer.from(match[4],'hex'))?match[2]:null
}
