// Diagnostic input is interleaved by 20 ms frame, mic then speaker.
// No recording is written to disk or sent to a service.
import {Echo} from '../lib/echo.mjs'
import {readFileSync,writeFileSync} from 'node:fs'
const audio=readFileSync(0)
if(audio.length%1920||audio.length>1250*1920)throw Error('Timing input')
const echo=new Echo(),out=[]
let previous=Buffer.alloc(960)
for(let i=0;i<audio.length;i+=1920){
  out.push(echo.frame(audio.subarray(i,i+960),previous))
  previous=audio.subarray(i+960,i+1920)
}
echo.close()
writeFileSync(1,Buffer.concat(out))
process.exit(0)
