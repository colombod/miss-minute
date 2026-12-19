import OpenAI from 'openai'
import {execFileSync} from 'node:child_process'
import {createReadStream} from 'node:fs'
import {fileURLToPath} from 'node:url'
const name=process.argv[2]
if(!/^(?:workcheck|room|local|adaptive|badge-fixed|badge-quiet|badge-extended|badge-bench|buffered|canary|default|authorized-wrath)-(work|dialog|count|interrupt|tap|handoff|draft|save|recall|job)$/.test(name))throw Error('Only lab captures')
const root=fileURLToPath(new URL('../../.private/eve-audio/'+name,import.meta.url))
execFileSync('ffmpeg',['-y','-loglevel','error','-f','s16le','-ar','24000','-ac','1','-i',root+'.pcm',root+'.wav'])
const out=await new OpenAI().audio.transcriptions.create({file:createReadStream(root+'.wav'),model:'gpt-4o-mini-transcribe',language:'en'})
console.log(name,out.text)
