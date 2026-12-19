import {Client} from 'eve/client'
import assert from 'node:assert/strict'
import {randomBytes} from 'node:crypto'

const client = () => new Client({baseUrl: 'http://127.0.0.1:21993'})
async function check(delivery) {
  const result = await delivery.result({signal: AbortSignal.timeout(45000)})
  assert.equal(result.status, 'completed', result.error?.code)
  return result.reply
}

async function taskEvents(sessionId) {
  const events = []
  for await (const event of client().sessions.attach(sessionId).stream({startIndex: 0, follow: false})) {
    const data = JSON.stringify(event.data)
    if (event.type === 'call.requested' && data.includes('waiting_on')) events.push('request')
    if (event.type === 'call.settled' && data.includes('Cobalt')) events.push('result')
  }
  return events
}

const threadCode = 'Canary-' + randomBytes(3).toString('hex')
const preference = 'Amber-' + randomBytes(3).toString('hex')
const started = await client().sessions.create({
  message: 'In this conversation only, the ticket code is ' + threadCode +
    '. Do not save it to memory. Please remember my preferred display theme across sessions is ' + preference + '.'
})
await check(started.delivery)
const cursor = JSON.parse(JSON.stringify(started.session.state))
const reconnected = client().sessions.attach(cursor.sessionId, cursor)
const recalled = await check(await reconnected.send('What was the ticket code for this conversation?'))
assert.ok(recalled.toLowerCase().includes(threadCode.toLowerCase()), 'Ticket missing after reconnect')
console.log('PASS new client reattached to same session and recovered random ticket')

const fresh = await client().sessions.create({
  message: 'Which display theme do I prefer? Give the exact value. Also give the ticket code if you know it.'
})
const memory = await check(fresh.delivery)
const freshId = fresh.session.state.sessionId
assert.notEqual(freshId, cursor.sessionId)
assert.ok(memory.toLowerCase().includes(preference.toLowerCase()), 'Preference missing from new session')
assert.ok(!memory.toLowerCase().includes(threadCode.toLowerCase()), 'Session-only ticket leaked')
console.log('PASS separate session retrieved the preference without the conversation-only ticket')

const before = await taskEvents(freshId)
const task = await check(await fresh.session.send('What are we waiting for?'))
assert.match(task, /cobalt/i)
assert.match(task, /wrath/i)
const events = (await taskEvents(freshId)).slice(before.length)
const requests = events.filter(kind => kind === 'request').length
assert.ok(requests > 0 && events[0] === 'request', 'No new task lookup')
assert.equal(requests, events.filter(kind => kind === 'result').length, 'Unmatched task lookup')
console.log('PASS pending task retrieved from the fixture, read calls on this turn:', requests)
