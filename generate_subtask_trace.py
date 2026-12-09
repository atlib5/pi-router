import yaml
import os
from pi_router.engines.rule_engine import RuleEngine
from pi_router.policy.engine import PolicyEngine
from pi_router.routing.session_router import SessionState
from pi_router.routing.subtask_router import SubTaskRouter
from pi_router.routing.spec_builder import SubTaskSpec

os.makedirs("traces", exist_ok=True)
trace_path = "traces/mock_heldout_run.jsonl"

with open("pi_router/cost/pricing.yaml") as f:
    pricing = yaml.safe_load(f)
policy = PolicyEngine("pi_router/policy/policy.yaml")
sub_router = SubTaskRouter(policy, pricing, trace_path)
engine = RuleEngine()

# Parent state
parent = SessionState(
    task_id="heldout-001-sub", task_path="src/util.py",
    current_provider="gemini", current_model="gemini-2.5-pro", current_effort="high",
    cache_warm=True, prefix_tokens=8000, output_tokens_assumed=500, cost_so_far_usd=0.0050,
    signals={}
)

# Sub-task spec
spec = SubTaskSpec(
    objective="Add a regression test for the case that just failed.",
    files=["src/util.py", "tests/test_util.py"],
    constraints=["Use pytest"],
    dependencies=[],
    acceptance_criteria=["New test fails on current code, passes after fix"],
    expected_deliverable="A patch adding the test",
    parent_context_summary="util.py's helper mis-handles empty input.",
)

sub_router.route(
    task_id="heldout-001-sub", parent_task_id="heldout-001",
    parent_state=parent, spec=spec,
    engine=engine, preferred_tier="mid"
)

print(f"✅ Added Sub-task routing decision to {trace_path}")
