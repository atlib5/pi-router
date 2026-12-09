import yaml
import os
from pi_router.engines.rule_engine import RuleEngine
from pi_router.policy.engine import PolicyEngine
from pi_router.routing.session_router import SessionRouter, SessionState

# Ensure traces directory exists
os.makedirs("traces", exist_ok=True)
trace_path = "traces/mock_heldout_run.jsonl"

# Clear old trace
if os.path.exists(trace_path):
    os.remove(trace_path)

with open("pi_router/cost/pricing.yaml") as f:
    pricing = yaml.safe_load(f)
policy = PolicyEngine("pi_router/policy/policy.yaml")
router = SessionRouter(policy, pricing, trace_path)
engine = RuleEngine()

# Turn 1: Initial task, no failures (stays cheap)
s1 = SessionState(
    task_id="heldout-001", task_path="src/util.py",
    current_provider="groq", current_model="groq-llama-3.1-8b-instant", current_effort="low",
    cache_warm=False, prefix_tokens=1500, output_tokens_assumed=500, cost_so_far_usd=0.0,
    signals={"failed_tests": 0, "repeated_region_edits": 0, "turns_without_progress": 0}
)
router.route(engine, s1)

# Turn 2: A test fails (steps up to mid)
s2 = SessionState(
    task_id="heldout-001", task_path="src/util.py",
    current_provider="groq", current_model="groq-llama-3.1-8b-instant", current_effort="low",
    cache_warm=True, prefix_tokens=2500, output_tokens_assumed=500, cost_so_far_usd=0.0001,
    signals={"failed_tests": 1, "repeated_region_edits": 0, "turns_without_progress": 0}
)
router.route(engine, s2)

# Turn 3: More failures and stuck turns (steps up to strong)
s3 = SessionState(
    task_id="heldout-001", task_path="src/util.py",
    current_provider="gemini", current_model="gemini-2.5-flash", current_effort="medium",
    cache_warm=False, prefix_tokens=4000, output_tokens_assumed=500, cost_so_far_usd=0.0004,
    signals={"failed_tests": 1, "repeated_region_edits": 2, "turns_without_progress": 3}
)
router.route(engine, s3)

# Turn 4: Task succeeds (steps down)
s4 = SessionState(
    task_id="heldout-001", task_path="src/util.py",
    current_provider="gemini", current_model="gemini-2.5-pro", current_effort="high",
    cache_warm=True, prefix_tokens=6000, output_tokens_assumed=500, cost_so_far_usd=0.0020,
    signals={"failed_tests": 0, "repeated_region_edits": 0, "turns_without_progress": 0}
)
router.route(engine, s4)

print(f"✅ Generated 4 decisions in {trace_path}")
