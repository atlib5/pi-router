# FAILURES.md

All figures come from runs/attempts.log and runs/*/. Held-out id used for plugin evidence: copier-org__copier-2646 (Best attempt2, 77 decision records).

## Predicted scenarios (probabilities from PREDICTIONS.md)

### 1. Slow Test Suite (plugin-caused), p = 0.65
Prediction: slow or flaky tests trigger turns_without_progress and cause step-ups.
What happened: in Best attempt2 the engine recommended the strong tier in 27 decisions (max turns_without_progress 13, max repeated edits 7, 0 failed tests). The policy blocked all 27 (rule no_switch_thought_signature), so 0 switches were executed.
Outcome, loose definition (signal caused step-up requests): 1.
Outcome, strict definition (a step-up was executed): 0.
Not verified: that slow tests (and not long edit sequences) caused the signal.

### 2. Invisible Compaction (Pi-caused), p = 0.45
Prediction: Pi compaction rewrites the prefix but the cache state is not invalidated.
What happened: no compaction event appears in any pi.txt of the committed runs (grep for "compact" returns 0 in A, B and Best).
Outcome: 0. Not observed, so the prediction was not tested either way.

### 3. Expired Cache (provider-caused), p = 0.55
Prediction: cache lifetime is a placeholder, so the estimator misprices cache state.
What happened: in Best attempt2 the plugin's cache_warm flag disagreed with the provider-reported cacheRead in 7 of 77 decisions (5 warm with cacheRead 0, 2 cold with cacheRead > 0). Cache lifetimes in pricing.yaml are unverified.
Outcome: 1. Not verified: whether the cause is a long gap or provider caching the plugin does not model.

## Brier score (mean of (p - outcome)^2)

Primary (scenario 1 loose, outcome 1):
- S1: (0.65 - 1)^2 = 0.1225
- S2: (0.45 - 0)^2 = 0.2025
- S3: (0.55 - 1)^2 = 0.2025
- Mean = 0.5275 / 3 = 0.1758

Alternative (scenario 1 strict, outcome 0):
- S1: (0.65 - 0)^2 = 0.4225
- Mean = (0.4225 + 0.2025 + 0.2025) / 3 = 0.2758

The definition for scenario 1 was chosen after seeing the traces; both scores are shown. Only three scenarios and one task with Best decision records, so the score is weak evidence.

## Misses explained
- S2 (p=0.45, outcome 0): no compaction occurred; sessions were short enough (65 to 153 turns) that Pi never compacted. The prediction was not falsified, only untested.
- S1 strict: the plugin wanted to step up but policy rule 6 blocked it, so the predicted effect (step-ups) was prevented by a failure that was not predicted (below).

## Failures NOT predicted
1. Gemini 400 "missing thought_signature" after a model switch (jobs 13-06-34; Best attempt1). Mitigated by policy rule 6, which blocks switching into Google after another provider's tool calls.
2. Free-tier daily quota: Hydrogen 20 requests/day/project, OpenRouter 50/day, Groq 8000 tokens/minute. Mitigated for A with 5-key rotation and 14 s pacing.
3. AgentTimeoutError at 3000 s: B and Best on copier (151 and 153 toolUse turns, 0 error stops, reward 0). Nemotron on NVIDIA is slow.
4. Laptop shutdown killed the first B attempt on copier (no result files).
5. pyinfra B and Best trials: environment never started (see runs/attempts.log, if logged).
