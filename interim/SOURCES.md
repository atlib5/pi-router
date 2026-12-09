# SOURCES.md
This file maps every mechanism in our Sim Hours scenarios to where it is documented or observed.

### Scenario 1: The Slow Test Suite (Plugin-caused)
- **Mechanism:** Step-ups are bounded only by the task cost ceiling; the break-even rule does not apply to step-ups, causing a cost spike if a test suite is slow.
- **Source:** Observed in `pi_router/policy/engine.py` (step-up logic) and disclosed in `KNOWN_GAPS.md`.

### Scenario 2: The Invisible Compaction (Pi-caused)
- **Mechanism:** Pi's context compaction rewrites the prefix, causing a cache miss, but the plugin's `cache_warm` flag remains true because it is caller-supplied.
- **Source:** Pi Extension API (compaction behaviour, `before_provider_request` hook); `pi_router/routing/session_router.py` (`state.cache_warm`).

### Scenario 3: The Expired Cache (Provider-caused)
- **Mechanism:** The plugin assumes a 1-hour cache lifetime (`cache_lifetime_seconds: 3600`), but the provider's actual implicit cache expires sooner, causing cache misses that the estimator mispriced as cache reads.
- **Source:** `pi_router/cost/pricing.yaml` (unverified assumption disclosed in `KNOWN_GAPS.md`); Gemini implicit-cache documentation.
