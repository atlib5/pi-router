# CLAIMS.md

Each claim is paired with its confidence level and the evidence backing it. Claims do not reach beyond the held-out runs.

### Claim 1: The policy engine enforces floors and ceilings before the engine's suggestion is applied.
- **Confidence:** 5/5 (Proven)
- **Evidence:** `pi_router/policy/engine.py` and `tests/test_policy.py` (23 passing tests prove sensitive paths are floored and cost ceilings block switches).
- **Scope:** Tested on mock data; will be verified in live Harbor runs.

### Claim 2: A model change made during an agent run takes effect at the next LLM call.
- **Confidence:** 5/5 (Proven)
- **Evidence:** `test_model_switch.js` output and `DESIGN.md` Section 6. The test successfully intercepts `before_provider_request` and updates Pi's internal model state.

### Claim 3: The router calculates stay vs. switch economics before changing models.
- **Confidence:** 4/5 (High)
- **Evidence:** `pi_router/cost/estimator.py` and `tests/test_estimator.py`. The estimator correctly calculates break-even points based on cache read/write ratios. 
- **Limitation:** The `cache_lifetime_seconds` assumption is currently unverified against live provider logs (disclosed in `KNOWN_GAPS.md`).

### Claim 4: The router saves money on held-out tasks compared to Configuration A.
- **Confidence:** 0/5 (Unproven)
- **Evidence:** Pending `RESULTS.md`. We will not claim savings until the Harbor runs are complete.
