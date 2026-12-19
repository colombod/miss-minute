import {defineAgent} from 'eve'
import {openai} from 'eve/models/openai'

export default defineAgent({
  model:openai('gpt-6-luna'),
  reasoning:'low',
  // The gateway reserves $1 per session. Check total usage before every
  // follow-up, including tool calls, even if a window has been reset.
  limits:{sessionUsage:({total})=>total.inputTokens+total.outputTokens>=100_000}
})
