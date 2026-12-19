# Controlled GPT Live Wi-Fi test on 0.7.12

> [Reference timing correction](../experiments/overlap-audit/README.md) found that speaker drive was already low before the mute command. The logged mute latency does not establish a causal speaker stop.

16 December 2026 · **Failed** · [Measurements](../contracts/evidence/live-0.7.12/second.json)

Production deployment `dpl_ELZ2Q9zEnNgdkoHLgv9odRAn3Afg` matched all 38 backend source hashes. Local checks included 65 passing backend tests. The badge used Normal echo suppression and volume 80. The Mac played recorded prompts at its existing volume of 88. The badge sent audio over Wi-Fi. USB carried control and telemetry. Lab mode excluded memory and actions. One badge conversation opened two GPT Live 1.1 sessions.

| Event | Badge sample time |
|---|---|
| Request to count to fifty | 3.319 s |
| “Stop. What is two plus two?” over the count | 15.113 s |
| Local mute and low reference | 15.480 s |
| Cut observed on badge | 15.720 s |
| Harness ended after the no-answer timeout | 36.967 s wall time |

Independent microphone correlation located the second prompt with a peak to median ratio of 24.5. Local mute was 367 ms after onset and the cut arrived after 607 ms, at 20 ms frame resolution. The reference was already falling between numbers. The 100 ms low-reference window cannot independently establish acoustic stop latency. Only one mute and one cut occurred, both aligned to the prompt.

Local Whisper on the selected output truncated at mute recognized one through six in two overlapping windows. Vercel estimated seven next. No output frames were selected after the cut. Unconstrained transcription across the following silence produced spurious words and was excluded. The next number was never spoken.

The badge reported 76 speech-positive frames strictly after the cut, zero queue losses and zero playout gaps. Vercel logged the replacement session ready 830 ms after the cut estimate. It logged no first recognized speech or accepted first audio on that session. The harness ended the link after waiting 20 seconds beyond the prompt. Both sides reported 1,845 frames. The first question went unanswered. The second question and both resume prompts depended on a reply and never ran.

Speech flags alone cannot establish what audio reached the replacement session. A follow-up offline check should measure energy and frame order from gate release through the handshake backlog, then distinguish missing input transcripts from output suppressed by the inputSeen check. No raw microphone recording was saved.

Meter SHA-256 `8fe48cf13384a7f9b42b779526be49daf45f7fa0a04ec57fdc354873a675e175`.

Regular 0.7.12 SHA-256 `db68e071e9ff0c5253cc256af6a5fa1ac4455869f94cbdd49bdc415c417b7211` passed app readback. All other flash regions matched. Boot `b0be6c45` reported NET 1 1 1, STATUS 1 1 0 and volume 80, with unchanged boot ID.
