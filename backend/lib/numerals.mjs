import {readFileSync} from 'node:fs'
import {createHash} from 'node:crypto'

const bank=readFileSync(new URL('./numerals.pcm',import.meta.url))
if(bank.length!==99*48000||createHash('sha256').update(bank).digest('hex')!==
    'b4dd1965c33f5cb009fb3f82b89c463a257675c16c1d09f37f1f0a1381d450c0')throw Error('Invalid numeral bank')

const names='zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen'.split(' ')
const tens='zero ten twenty thirty forty fifty sixty seventy eighty ninety'.split(' ')
function parse(text){
  if(/^[1-9]\d?$/.test(text))return Number(text)
  const [a,b]=text.split(' ')
  if(!b&&names.includes(a))return names.indexOf(a)
  const d=tens.indexOf(a),u=b?names.indexOf(b):0
  if(d>=2&&u>=0&&u<10)return d*10+u
}
function normalize(text){
  return text.toLowerCase().replace(/([a-z])-([a-z])/g,'$1 $2').replace(/[.,!?]/g,' ').replace(/\s+/g,' ').trim()
}
export function pacedTarget(text){
  const words=normalize(text).replace(/^(?:please |can you |could you )/,'')
  const m=words.match(/^count (?:up )?(?:from (?:one|1) )?(?:to|through) (.+?) (?:at )?(?:one|1) (?:number|digit|count) (?:per|a|each|every) (?:one |1 )?(?:second|sec)(?: please)?$/)
  if(!m||m[1].split(' ').length>2)return
  return parse(m[1])
}

// One bounded, clocked source. Only an explicit English pacing request selects
// it. Ordinary answers and unrecognized instructions stay with the live model.
export class Numerals {
  target=0
  plan(text,count){
    const target=pacedTarget(text)
    if(target)return {first:1,target}
    const words=normalize(text)
    if(!this.target||count.uncertain||!count.last||count.last>=this.target)return
    const m=words.match(/^(?:please )?(?:resume|continue|pick up)(?: (?:the |your )?count(?:ing)?)?(?: (?:from )?where (?:you|we) left off)?(?: (?:through|to) ([a-z0-9]+(?: [a-z]+)?))?(?: please)?$/)
    if(m&&(!m[1]||parse(m[1])===this.target))return {first:count.last+1,target:this.target}
  }
  begin(plan,count){
    this.target=plan.target
    count.last=plan.first-1
    count.target=plan.target
    count.request=''
    count.running=true
    count.stopped=false
    count.resetSegment()
    let n=plan.first
    return ()=>{
      if(n>plan.target)return
      const value=n++
      return {text:String(value)+' ',pcm:bank.subarray((value-1)*48000,value*48000)}
    }
  }
}
