# MEMO

To: VP of Engineering, Copperline
From: Ikram, tooling team

## Recommendation
Do not roll out this router yet. On our test pool it saved nothing we can show, and the only configuration that passed a task was the pinned strong model. Keep sessions pinned to the strong model, and treat routing as unproven until it is tested on a pool whose models can switch mid-session.

## What we measured
Only one of five held-out tasks (copier-org__copier-2646) finished for all three configurations; the others were not run, and the reasons are in KNOWN_GAPS.md.
- Pinned strong model (Gemini 4 Hydrogen): passed, 65 calls, 20.6 minutes, $1.00 at reference prices.
- Pinned cheap model (Nemotron 3 Ultra): did not pass; killed by the 50-minute limit.
- Router (Best): did not pass; killed by the same limit; it made 0 switches. Its reference cost for the trial was $0.27, but it passed nothing, so there is no cost per passed task and no saving to report.
Actual spend was $0 (free tiers); figures are what the same tokens would cost at published prices (checked 2026-12-12).

## Why routing did not help here
Gemini rejects a request when tool calls from another model sit in the history, so the router cannot step up from the cheap model to the strong one mid-session. The policy blocks that switch, so the router stayed on the cheap model. Result: on this pool the router behaves like the cheap model.

## What an engineer sees
Every decision is a JSONL record: the engine's advice, the policy rule that fired, the stay and switch cost estimates, and the usage the provider reported. The /route command shows the latest decisions. /route off turns routing off and pins the strong model (not tested inside a run).

## Not delivered
Sub-task routing, the end-of-task receipt, and a hosted decision engine are not implemented. The evidence is one task, one attempt per configuration.
