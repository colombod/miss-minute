# Miss Minute usage and spending

The delivery uses a **$20 ceiling** with two independent $10 limits. Neither ledger is an OpenAI balance. A staged call can consume allowance in both ledgers. Add distinct provider charges once. The limit assumes exclusive use of the provisioned credit through these paths. Unrelated applications, pre-existing deployments, direct SDK experiments, external worker compute and hosting are outside the gateway's control.

## Audit the delivery offline

Run `python3 -B qualification/resumed.py` for combined totals and `python3 -B qualification/reconcile.py` for the immutable initial snapshot from the extracted source directory. The [auditor](../qualification/reconcile.py) prices the historical requests independently from the recorded units, using exact fractions before rounding. It checks request order, the five summary dimensions, each execution against its hold, the rounded gateway settlements and both spending limits. The campaign estimate and nominal remainder are rounded once to nine USD decimal places. Earlier export rounding differed by one billionth of a dollar. Individual entries are unchanged. The auditor can detect an internally inconsistent snapshot. It cannot detect a missing call that was never logged or verify an invoice.

## Inspect or reserve

Run `python3 scripts/usage.py --token-file .private/badge.token` after deploying this gateway to the configured production domain. Use `--json` for line items. The client sends a bearer token only to that fixed HTTPS host and does not follow redirects. An older production alias cannot report this staged deployment's new interface. On a protected stage use the authenticated `GET /api/usage` route on the verified deployment itself. Keep both authentication values out of logs and command lines.

The response's `budget` contains global `limitUSD` and `remainingUSD`, workspace-specific `entries`, and `estimatedUSD` by model, feature, session and execution. Each session is one admitted gateway operation. Each line has an ordinal request ID, a model, applicable units and an unrounded USD estimate. Replacement voice connections are separate lines. Execution identifies a Vercel deployment or local run. These groupings overlap. The outer day and cursor fields cover legacy measurements only. Earlier records can lack execution IDs, status or token breakdowns. See the [campaign reconciliation](../qualification/results/usage.json).

Use one protected SQLite database for the entire qualification campaign, across all worktrees and restarts. The following example initializes a **new** campaign once. For an existing campaign skip initialization and use its original absolute path. Status is read without a reservation. The last command is a real 60-cent hold, required before starting the named trial. Do not execute it as a status check.

```sh
umask 077
python3 qualification/allowance.py .private/campaign.sqlite --initialize
python3 qualification/allowance.py .private/campaign.sqlite
python3 qualification/allowance.py .private/campaign.sqlite --reserve dialogue-01 60
```

A single immediate transaction rejects duplicate names, invalid amounts and overdrafts. A failed trial retains its hold. Stop the launcher if reservation fails. Serialize hardware and paid trials, use one output directory per trial, and budget the full combination of calls before a multi-step scenario. The campaign database holds cents by trial. The gateway stores provider usage separately. Preserve both records.

## Resumed work on the same gateway

The original direct qualification allocation remains fully held. A resumed gateway-only Live trial uses the existing gateway balance. The gateway already reserves $0.60 atomically before opening its upstream connection. This avoids reserving that same incremental request twice. Both original $10 caps remain unchanged. No direct SDK trial is permitted by this route.

[Trial accounting](../qualification/gateway_trial.py) records a unique launch in the original owner-only database, compares the prior and current authenticated global balance and workspace entries, and refuses an unresolved earlier launch. Run only against the pinned, metered deployment. A successful readback must add exactly one settled Live entry on that deployment with matching connection IDs, durations, rates, charge and balance movement. Preserve a discrepancy for investigation. A preflight without a launch requires identical balances and entries. The original delivery export remains a dated snapshot. The same serialized path supports a separate $1 profile reservation for an isolated test identity. It checks every Luna record and matches the gateway balance before allowing another operation.

The [combined accounting](../qualification/results/resumed.json) contains the incremental requests and cumulative summaries. The auditor sums exact unit costs across both parts, counts each line once and reproduces the gateway's upward rounding on the binary floating-point USD values. This can debit one extra microdollar when the exact amount is an integer. It never credits that difference back to the allowance. Generate a sanitized export with `python3 -B qualification/resumed.py --export /absolute/path/to/campaign.sqlite` only after every trial has settled. The exported session names replace private request identifiers.

## Gateway admission and recovery

[The gateway](../backend/lib/budget.ts) reserves integer microdollars in private Blob before calling the provider. Conditional writes serialize competing admissions. A conflict fails closed. It refuses admission after 3,000 entries, with four outstanding requests younger than 210 seconds, or when the next hold exceeds the remainder. Live limits include 185 seconds per client, 12 upstream starts, one startup retry and two recovery attempts. Each upstream socket has a separate meter. Check-only sockets do not start a provider. The legacy and direct live entry points are disabled.

| Operation | USD held | Settlement |
| --- | ---: | --- |
| Live | 0.60 | Active and paused seconds per connection, including retired connections, plus up to two text-only Mini recoveries |
| Profile | 1.00 | Eve usage events including tool follow-ups |
| Review | 0.10 | Responses usage for each reviewed workspace |
| One-turn audio | 0.50 | Realtime Mini categories and estimated Whisper audio duration |
| Spoken inbox item | 0.05 | Realtime Mini text input, text output and speech output per read |

Pending entries consume the reservation. Complete usage rounds **up** once per admitted request. Partial usage retains at least the reservation. Failed persistence leaves the original hold intact. Settlement retries only the conditional storage operation, at most three times. If usage is missing, reconcile against provider records before any administrative correction. Never reset the store to work around a limit. Voice closes with 1013 and HTTP audio admission returns 429 when unavailable. A failed or unacknowledged inbox read leaves the same item eligible. Only acknowledge after playback. Check the private store, available allowance and credential scope before another attempt.

## Pricing checked December 19, 2026

[Meter implementation](../backend/lib/meter.mjs). Prices are USD per million tokens unless specified. Recheck the linked sources before changing models or limits.

* [GPT Live 1.1](https://developers.openai.com/api/docs/models/gpt-live-1.1) costs $0.05 per active minute and $0.02 per paused minute. Final seconds supersede interim snapshots. A missing final uses the highest of elapsed, reported and 15 seconds and keeps the hold. There are no billable token counts for these calls.
* [GPT-6 Luna](https://developers.openai.com/api/docs/pricing) costs $0.10 for ordinary input, $0.01 for cached reads, $0.125 for 30-minute writes, $0.25 for 12-hour writes and $0.50 for output. Deduct reads and writes from ordinary input. Unknown retention uses the higher write rate. Beyond 272,000 input tokens double the input rates and use $0.75 for output. Reported reasoning is a subset of output.
* [GPT Realtime 2.1 Mini](https://developers.openai.com/api/docs/models/gpt-realtime-2.1-mini) costs $0.60, $0.06 and $2.40 for input, cached input and output text. Audio costs $10, $0.30 and $20 respectively. Invalid splits fail reconciliation. New inbox reads use a text-only instruction and return PCM with usage. Historical binary speech reads used an approximate $0.015 per generated minute and retain full holds.
* [Realtime Whisper](https://developers.openai.com/api/docs/models/gpt-realtime-whisper) is estimated at $0.017 per minute of submitted audio. Use signed 16-bit mono at 24 kHz, or 48,000 bytes per second. A duration estimate is separate from the provider's final invoice.
