import test from 'node:test'
import assert from 'node:assert/strict'
import {SpokenLookup, validStatus, corrected} from './logic.mjs'
import {readMailbox} from './mailbox.ts'

test('ordinary speech keeps the answer attached to its delegation', () => {
  const turn = new SpokenLookup()
  turn.observe('What is the next bus to Stockholm?')
  assert.deepEqual(turn.commentary('lookup-1', 'A'), {
    type: 'session.commentary.append', delegation_id: 'lookup-1', content: 'A'
  })
})

test('an explicit correction across transcript deltas suppresses only that lookup', () => {
  const turn = new SpokenLookup()
  for (const delta of ['St', 'op. Just', ' say pineapple.']) turn.observe(delta)
  assert.equal(turn.commentary('lookup-2', 'stale'), null)
  assert.ok(new SpokenLookup().commentary('lookup-3', 'fresh'))
})

test('partial speech or stale status after pineapple fails the voice check', () => {
  assert.ok(corrected('One two three. Pineapple.'))
  assert.ok(!corrected('One two three. Pineapple. Four.'))
  assert.ok(!corrected('Cobalt train. Pineapple.'))
  assert.ok(!validStatus('Checking with Wrath.'))
  assert.ok(validStatus('Wrath picked up the Cobalt train comparison.'))
})

test('the lab mailbox makes only a fixed destination GET and strips reply data', async () => {
  const result = await readMailbox('fake', async (url, init) => {
    assert.equal(url, 'https://miss-minute-agent.vercel.app/api/turn?handoff=status')
    assert.equal(init.method ?? 'GET', 'GET')
    assert.equal(init.headers.authorization, 'Bearer fake')
    assert.equal(init.redirect, 'error')
    return Response.json({agent: 'Wrath', phase: 'done', reply: 'private', other: 'ignored'})
  })
  assert.deepEqual(result, {agent: 'Wrath', phase: 'done'})
})

test('missing authorization and errors never become an empty mailbox', async () => {
  await assert.rejects(readMailbox(''), /Missing/)
  await assert.rejects(readMailbox('fake', async () => new Response(null, {status: 401})), /401/)
  for (const data of [{agent: 'Other', phase: 'none'}, {agent: 'Wrath', phase: 'invalid'}]) {
    await assert.rejects(readMailbox('fake', async () => Response.json(data)), /Invalid/)
  }
})
