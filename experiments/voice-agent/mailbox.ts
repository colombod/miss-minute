import {z} from 'zod'

const status = z.object({
  agent: z.literal('Wrath'),
  phase: z.enum(['none', 'draft', 'queued', 'claimed', 'done', 'unknown', 'cancelled'])
})

export async function readMailbox(token?: string, request = fetch) {
  if (!token?.trim()) throw new Error('Missing lab workspace token')
  const response = await request('https://miss-minute-agent.vercel.app/api/turn?handoff=status', {
    headers: {authorization: 'Bearer ' + token.trim()},
    redirect: 'error',
    cache: 'no-store',
    signal: AbortSignal.timeout(8000)
  })
  if (!response.ok) throw new Error('Mailbox unavailable, HTTP ' + response.status)
  // Strip reply text and any other fields before forwarding to the model.
  const parsed = status.safeParse(await response.json())
  if (!parsed.success) throw new Error('Invalid mailbox status')
  return parsed.data
}
