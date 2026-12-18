import {createHmac} from 'node:crypto'
export function signCaller(id, key, time = Math.floor(Date.now()/1000),scope = 'create') {
  if(!/^[a-f0-9]{32}$/.test(id)||!key||key.length<40)throw Error('Missing eve identity')
  const body = 'minute-eve-v1.'+id+'.'+time
  return body+'.'+createHmac('sha256',key).update(body+'\n'+scope).digest('hex')
}
