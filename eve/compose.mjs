import {readFileSync,writeFileSync} from 'node:fs'
writeFileSync('agent/instructions.md',['SOUL.md','AGENTS.md'].map(path=>readFileSync(path,'utf8')).join('\n'))
