// Synthetic PCM only. No microphone, speaker, private mailbox or dispatch.
import OpenAI from 'openai'
import {LiveWS} from 'openai/resources/live/ws'
import {readFileSync, writeFileSync} from 'node:fs'
import {Client} from 'eve/client'
import assert from 'node:assert/strict'
import {SpokenLookup, validStatus, corrected} from './logic.mjs'

const dir = new URL('../../.private/eve-audio/', import.meta.url)
function clip(name) {
  const pcm = readFileSync(new URL(name + '.pcm', dir))
  assert.ok(pcm.length > 24000 && pcm.some(byte => byte), 'Missing speech in ' + name)
  return pcm
}
const mode = process.argv[2] || 'interrupt'
assert.ok(['interrupt', 'status', 'steer', 'bridge'].includes(mode))
const empty = text => /wrath/i.test(text) && /nothing|no (?:pending|open|outstanding)|isn.t anything|aren.t any/i.test(text) && !/cobalt/i.test(text)
const counting = mode === 'interrupt'
const first = clip(counting ? 'count' : 'status')
const stop = clip('stop')
const eve = new Client({baseUrl: 'http://127.0.0.1:21993'})
if (!counting) await eve.health()

const start = Date.now()
const trace = (...args) => console.log(Date.now() - start, ...args)
const audio = [], input = [], transcripts = []
const socket = new LiveWS(new OpenAI({baseURL: 'https://api.openai.com/v1'}))
let timer, ready = false, ending = false, closed = false
let clock = 0, cut = 0, word = 0, lastWord = 0, delegatedAt = 0
let answeredAt = 0, heard = '', said = '', result = '', suppressed = false, lookup
const deadline = setTimeout(() => {
  trace('timeout')
  process.exitCode = 1
  socket.socket.platformSocket.terminate()
}, 48000)

socket.on('error', e => {
  trace('Live error', e.code ?? e.name, e.status ?? '')
  process.exitCode = 1
  end()
})
socket.socket.on('open', () => socket.send({type: 'session.start', session: {
  model: 'gpt-live-1.1',
  instructions: 'Speak English. Wait for the user. For counting, count once per second yourself, without delegation. When interrupted, stop and follow the correction immediately. For task status or anything about Wrath, always delegate to the backend. Do not guess or repeat a previous status. The backend returns one spoken sentence. Read that sentence verbatim, keeping the agent name, full task title and current state. Do not abbreviate the task title.',
  audio: {format: {type: 'audio/pcm', rate: 24000}, output: {voice: 'marin'}},
  delegation: {type: 'client'}
}}))

function end() {
  if (ending) return
  ending = true
  clearInterval(timer)
  if (ready && socket.socket.readyState === 1) socket.send({type: 'session.close'})
  else socket.socket.platformSocket.terminate()
}

// Use the same 20 ms cadence on every turn, including silence during a tool call.
function tick() {
  if (ending) return
  const frame = Buffer.alloc(960)
  const correctCount = counting && word && clock - word >= 1550
  const correctLookup = mode === 'steer' && delegatedAt && clock - delegatedAt >= 300
  if (!cut && (correctCount || correctLookup)) {
    cut = clock
    trace('correction', said)
  }
  const pcm = cut ? stop : first
  const offset = (clock - (cut || 300)) * 48
  if (offset >= 0 && offset < pcm.length) pcm.copy(frame, 0, offset)
  input.push(frame)
  socket.send({type: 'session.input_audio.append', audio: frame.toString('base64')})
  clock += 20
  const quiet = clock - lastWord > 2600
  const answered = result && ((mode === 'status' && validStatus(said)) || (mode === 'bridge' && empty(said)))
  const redirected = cut && clock - cut > 6200 && (counting || result) && corrected(said)
  // Leave time for the complete spoken sentence even if it omitted a required detail.
  const settled = answeredAt && clock - answeredAt >= 12000
  if (clock >= 40000 || (quiet && (answered || redirected || settled))) end()
}

let evidence
async function toolEvidence(sessionId) {
  let requested = false
  let settled = false
  for await (const event of eve.sessions.attach(sessionId).stream({startIndex: 0, follow: false})) {
    const data = JSON.stringify(event.data)
    if (event.type === 'call.requested' && data.includes('waiting_on')) requested = true
    if (event.type === 'call.settled' && data.includes(mode === 'bridge' ? 'none' : 'Cobalt') && data.includes('Wrath')) settled = true
  }
  return requested && settled
}

async function delegate(id) {
  if (counting || lookup) return
  delegatedAt = clock
  lookup = new SpokenLookup()
  const {delivery, session} = await eve.sessions.create({
    message: 'Report the current pending handoff from the task register. The voice transcript so far is ' + JSON.stringify(heard)
  })
  const answer = await delivery.result({signal: AbortSignal.timeout(28000)})
  if (answer.status !== 'completed') throw Error('agent failed')
  answeredAt = clock
  result = answer.reply
  trace('eve answer', result)
  evidence = toolEvidence(session.state.sessionId).catch(() => false)
  if (ending) return
  const message = lookup.commentary(id, result)
  if (message) socket.send(message)
  else {
    suppressed = true
    trace('dropped superseded answer')
  }
}

socket.on('event', e => {
  switch (e.type) {
    case 'session.started':
      ready = true
      trace('ready')
      timer = setInterval(tick, 20)
      break
    case 'session.output_audio.delta':
      audio.push(Buffer.from(e.delta, 'base64'))
      break
    case 'session.input_transcript.delta':
      heard += e.delta
      lookup?.observe(e.delta)
      transcripts.push([clock, 'in', e.delta])
      break
    case 'session.output_transcript.delta':
      if (!word && e.delta.trim()) word = clock
      lastWord = clock
      said += e.delta
      transcripts.push([clock, 'out', e.delta])
      break
    case 'session.delegation.created':
      trace('delegated', heard)
      delegate(e.delegation.id).catch(error => {
        trace('agent error', error.name)
        process.exitCode = 1
        end()
      })
      break
    case 'session.closed':
      closed = true
      trace('closed', e.usage)
      socket.close({code: 1000, reason: 'test finished'})
      break
  }
})
socket.socket.on('close', async code => {
  clearInterval(timer)
  clearTimeout(deadline)
  if (!ready) {
    trace('socket', code, 'failed before session.started')
    process.exitCode = 75
    return
  }
  trace('socket', code, 'heard', heard, 'said', said, 'bytes', Buffer.concat(audio).length)
  writeFileSync(new URL(mode + '-input.pcm', dir), Buffer.concat(input))
  writeFileSync(new URL(mode + '-output.pcm', dir), Buffer.concat(audio))
  writeFileSync(new URL(mode + '-trace.json', dir), JSON.stringify(transcripts))
  const status = delegatedAt && validStatus(result)
  const correction = cut && /pineapple/i.test(heard) && corrected(said)
  const passed = {
    interrupt: correction && /one|1/i.test(said),
    status: status && validStatus(said),
    bridge: delegatedAt && empty(result) && empty(said),
    steer: status && correction && suppressed && cut > delegatedAt
  }
  if (!counting && !(await evidence)) {
    trace('missing waiting_on evidence')
    process.exitCode = 1
  }
  if (!closed || !audio.length || !Buffer.concat(audio).some(byte => byte) || !passed[mode]) process.exitCode = 1
  console.log(process.exitCode ? 'FAIL' : 'PASS', mode)
})
