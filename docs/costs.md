# Miss Minute usage and spending

Run `python3 scripts/usage.py` from the directory containing the private badge token, or pass `--token-file` with its local path. Use `--json` for line items. The client sends a bearer token only to the fixed gateway over HTTPS and does not follow redirects. Keep the token out of command arguments, screenshots and Git.

The authenticated `GET /api/usage` response includes a budget object. Its entries belong to this workspace. The remaining allowance is shared across the deployment. Session, feature and model totals are **different views of the same charges**. Adding these views would count a charge three times. One session ID represents an admitted request, including replacement voice sockets. The separate day and cursor fields cover legacy measurement records only.

The gateway reserves against a persistent $10 allowance in private Blob. A separate $10 ceiling covers qualification. For staged requests going through this gateway both ledgers can hold funds against the same call. The $20 total assumes no other consumers of the provisioned credit. Neither number is the provider's account balance. The gateway cannot police unrelated applications using the same account.

## How admission works

The gateway reads the global record, checks the sum of settled charges and pending reservations, then conditionally writes its reservation before a provider call. An overlapping write that loses the race cannot spend. Four concurrent recent holds or 3,000 entries stop admission. The gateway also limits a live socket to 185 seconds and twelve upstream starts. These are safety bounds. Interrupted or rejected sessions do not automatically start an unlimited retry loop.

| Operation | Reservation in USD | Reconciliation |
| --- | ---: | --- |
| Live voice | 0.60 | One final duration per upstream connection. Missing final retains at least the reservation. |
| Profile | 1.00 | Eve usage events including tool follow-ups |
| Review | 0.10 | Responses usage for each reviewed workspace |
| One-turn audio | 0.50 | Text and audio token categories plus transcription duration |
| Spoken inbox item | 0.05 | Estimate from PCM duration. Retain the full hold because PCM has no token details. |

An outstanding entry with no charge still consumes its reservation. Interrupted persistence cannot silently free credit. Consult the provider's usage and costs before reconciling any outstanding hold. Do not delete the ledger on deployment. The record stores units and costs without prompts or audio. A budget rejection on voice closes the socket with code 1013. Inbox requests receive 429. Unacknowledged items remain eligible for delivery.

## Rate assumptions

The rate functions live in `backend/lib/meter.mjs`. [GPT Live](https://developers.openai.com/api/docs/models/gpt-live-1.1) uses seconds rather than token counts. Active minutes cost $0.05 and paused minutes $0.02. An incomplete report uses at least 15 seconds. [Luna](https://developers.openai.com/api/docs/pricing) uses $0.10 input, $0.01 cached read, up to $0.25 cache write and $0.50 output per million short-context tokens. Eve's input total already includes reads and writes. The implementation uses the higher write tariff and applies the long-context rates separately.

[Realtime Mini](https://developers.openai.com/api/docs/models/gpt-realtime-2.1-mini) separates text and audio inputs, cached components and outputs. [Whisper](https://developers.openai.com/api/docs/models/gpt-realtime-whisper) uses duration. Speech synthesis uses an approximate $0.015 per generated minute. The worker on the private network has its own provider and accounting. Gateway estimates exclude external agent compute and infrastructure. Recheck rates before changing models or increasing the allowance.
