import {spawnSync} from 'node:child_process'
import {setTimeout as delay} from 'node:timers/promises'

// Retry only a failed connection before the server confirms the session.
// Replaying speech once a turn has begun could repeat a request.
for (const mode of process.argv.slice(2)) {
  for (let attempt = 0; attempt < 2; attempt++) {
    const run = spawnSync(process.execPath, ['voice-probe.mjs', mode], {stdio: 'inherit', timeout: 60000})
    if (run.status === 0) break
    if (attempt || run.status !== 75) process.exit(1)
    console.log('Retrying before session start', mode)
    await delay(1200)
  }
}
