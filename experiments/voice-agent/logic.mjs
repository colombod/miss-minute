// One outstanding lookup in this lab. Suppress stale speech without changing the job.
export class SpokenLookup {
  #tail = ''
  interrupted = false
  observe(delta) {
    this.#tail = (this.#tail + delta).slice(-100)
    if (/\b(stop|cancel|never mind|nevermind|instead)\b/i.test(this.#tail)) {
      this.interrupted = true
    }
  }
  commentary(id, content) {
    if (this.interrupted) return null
    return {type: 'session.commentary.append', delegation_id: id, content}
  }
}

export function validStatus(text) {
  return /cobalt/i.test(text) && /train|timetable/i.test(text) && /wrath/i.test(text)
}

export function corrected(text) {
  return /pineapple[.!?\s]*$/i.test(text) && !/cobalt|twenty|\b20\b/i.test(text)
}
