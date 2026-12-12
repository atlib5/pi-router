# pi-router: a cache-aware model router plugin for Pi

## Platform
- Pi: @earendil-works/pi-coding-agent. The adapter installs @latest; the latest published version when this was written was 1.10.0. The runs did NOT use a pinned Pi version (see KNOWN_GAPS.md).
- Harbor: 0.28.0. Agent adapter: pi_router/harbor_pi:PiFixedNvm (A and B), PiRouted (Best), PiPaced (A with key rotation and pacing).
- Adapter patches Harbor's Pi install: Node from a nodejs.org tarball (nvm install failed on the task image), and the smoke test pi -- --version replaced with command -v pi.

## Install the plugin
The adapter uploads plugin/router.ts and a JSON config built from pi_router/policy/policy.yaml and pi_router/cost/pricing.yaml into the container and passes it to Pi with --extension. There is no separate install step.

## Run a configuration through Harbor
Keys stay outside the repo (~/.keys/). For one task id:
  PYTHONPATH=. harbor run -t swe-rebench/<id> --agent pi_router.harbor_pi:PiRouted --agent-setup-timeout-multiplier 5 --model <model> --ae KEY=value
Save a finished job into runs/ (keys scrubbed, logged in runs/attempts.log):
  python3 scripts/save_run.py <A|B|Best> <job folder name>
Build RESULTS.md and traces/ from runs/ only:
  python3 scripts/build_results.py

## Credit
No code was forked from pi-jev-router or any other router; the policy, estimator, rule engine and plugin are written by the author (checked with grep for jev in plugin/ and pi_router/). Adapter parts patch Harbor's own Pi agent class (Harbor is third-party).

## Layout
POLICY.md (policy.yaml), DESIGN.md, HELDOUT.md, RESULTS.md, FAILURES.md, CLAIMS.md, KNOWN_GAPS.md, MEMO.md, PREDICTIONS.md, runs/, traces/, plugin/router.ts (plugin), pi_router/ (Python reference implementation and tests).
