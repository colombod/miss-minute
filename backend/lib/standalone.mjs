// Answer requests for unavailable capabilities locally. This module has no
// access to a mailbox, credentials, history, tools or network.
export function standaloneReply(input) {
  const s=input.trim().replace(/[.!?]+$/u,'').replace(/^(?:please|could you|can you)\s+/i,'')
  if(/^(?:confirm send|send it|agent status|(?:list|which|what) (?:other )?agents(?: .*)?|(?:check )?(?:the )?handoff status)$/i.test(s)
    || /^(?:tell|ask|contact|message|send (?:a )?message to|hand off to|delegate to|chiedi a|manda un messaggio a)\s+(?:(?:my|the) )?(?:agent|wrath|wraith|rath|envy|constellation)\b/i.test(s)
    || /^(?:wrath|wraith) status$|^(?:what|where|how|has|did|any)\b.*\b(?:wrath|wraith|my agent)\b.*\b(?:work\w*|reply|said|update\w*|finished|doing)\b/i.test(s))
    return 'I can’t contact other agents or check their work in standalone mode.'
}
