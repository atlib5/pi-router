# PREDICTIONS.md

### Scenario 1: The Slow Test Suite (Plugin-caused)
**Probability:** 0.65
**Reasoning:** The gap is already disclosed in our `KNOWN_GAPS.md`: step-up economics are bounded only by the cost ceiling, not by the break-even rule. Any flaky, slow, or timing-dependent test in the held-out SWE-rebench tasks can cause Pi's `turns_without_progress` counter to trigger. 

### Scenario 2: The Invisible Compaction (Pi-caused)
**Probability:** 0.45
**Reasoning:** This requires a held-out task long enough for Pi to trigger its context compaction, followed immediately by an LLM call. Pi's compaction rewrites the prefix, causing a provider cache miss, but our `cache_warm` field is caller-supplied and will not be invalidated. 

### Scenario 3: The Expired Cache (Provider-caused)
**Probability:** 0.55
**Reasoning:** The `cache_lifetime_seconds` in our `pricing.yaml` is currently a placeholder assumption (3600 seconds / 1 hour) pending verification. If a held-out task involves a Docker build or a long test run that creates an 8-12 minute gap between LLM calls, our estimator will misprice the call as a cache-read when the provider bills it as a cache-write.
