# CLAIMS.md

Scope: five held-out ids, but only copier-org__copier-2646 has completed trials for all three configs. Everything below is from that one task unless stated. No claim reaches beyond it.

| # | Claim | Confidence | Evidence |
|---|---|---|---|
| 1 | A (gemini-4-hydrogen, pinned) passed copier: 65 calls, 0 error turns, 20.6 min, $1.0037 per passed task at reference prices, 78.6% cache hit. | High for this one run | RESULTS.md; runs/A/copier-org__copier-2646/attempt1 |
| 2 | B (Nemotron, pinned) and Best did not pass copier; both ended with AgentTimeoutError at 3000 s with 0 error stops (151 and 153 toolUse turns). | High that it happened; low that it generalises | RESULTS.md; runs/attempts.log; runs/B and runs/Best |
| 3 | Best made 0 model switches on copier: 27 of 77 decisions wanted the strong tier and were blocked by policy rule 6. | High | traces/Best_copier-org__copier-2646.jsonl |
| 4 | Switching into Gemini after non-Gemini (or other Gemini) tool calls fails with HTTP 400 missing thought_signature. | Medium: two observations, one on a held-out id (Best attempt1, invalid) and one debug run | runs/Best/copier-org__copier-2646/attempt1_invalid; jobs/2026-12-12__13-06-34 (debug, not committed) |
| 5 | A setModel call in turn_start applies to the same turn's request. | Medium: two forced-switch debug runs | DESIGN.md; jobs/2026-12-12__13-06-34 and 13-19-12 (debug) |
| 6 | Hydrogen free tier allows 20 requests per day per project, so A needed 5 keys and pacing. | Medium: one quota message; limit may change | KNOWN_GAPS.md; runs/attempts.log |
| 7 | On this pool and this one task, routing did not pay: Best behaved like B and did worse than A. | Low: one task, one attempt per config | RESULTS.md |
| 8 | Best's cheaper reference cost ($0.2681 vs $1.0037 for A) says nothing about savings, because Best passed 0 tasks and cost per passed task is undefined. | High | RESULTS.md |

## Weakest claim
Claim 7. It rests on one task, one completed attempt per config, and a pool where the policy blocked every step-up. It does not show that routing fails in general.

## Not claimed
No claim is made about hermes-webui, pyinfra, fusesoc or ytmusicapi (not run), about sub-task routing (not implemented), the receipt (not implemented), or any hosted decision engine (none exists).
