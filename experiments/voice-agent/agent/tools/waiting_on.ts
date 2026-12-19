import {defineTool} from 'eve/tools'
import {z} from 'zod'
import {readMailbox} from '../../mailbox.ts'

// Never accept a URL, workspace or credential from the model.
export default defineTool({
  description: 'Read the pending request for Wrath from the configured lab task register.',
  inputSchema: z.object({}),
  async execute() {
    if (process.env.MINUTE_LAB_REGISTER === 'vercel') {
      return readMailbox(process.env.MINUTE_TEST_TOKEN)
    }
    return {agent: 'Wrath', phase: 'claimed', expected: 'Cobalt train timetable comparison', reply: null}
  }
})
