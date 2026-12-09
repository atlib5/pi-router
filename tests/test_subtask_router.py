import yaml, tempfile, os
from pi_router.engines.rule_engine import RuleEngine
from pi_router.policy.engine import PolicyEngine
from pi_router.routing.session_router import SessionState
from pi_router.routing.subtask_router import SubTaskRouter
from pi_router.routing.spec_builder import SubTaskSpec
from pi_router.tracing.logger import read_decisions


def load_pricing():
    with open("pi_router/cost/pricing.yaml") as f:
        return yaml.safe_load(f)


def test_subtask_trace_is_cold_and_written():
    with tempfile.NamedTemporaryFile("w+", suffix=".jsonl", delete=False) as f:
        path = f.name
    try:
        router = SubTaskRouter(
            policy=PolicyEngine("pi_router/policy/policy.yaml"),
            pricing=load_pricing(),
            trace_path=path,
        )
        parent = SessionState(
            task_id="parent", task_path="src/util.py",
            current_provider="gemini", current_model="gemini-2.5-pro",
            current_effort="high",
            cache_warm=True, prefix_tokens=50000,
            output_tokens_assumed=500, cost_so_far_usd=0.1,
        )
        spec = SubTaskSpec(
            objective="Add a unit test for the parser.",
            files=["src/parser.py", "tests/test_parser.py"],
            constraints=["Use pytest"],
            dependencies=[],
            acceptance_criteria=["Test passes on clean checkout"],
            expected_deliverable="A patch that adds the test",
            parent_context_summary="Parser handles JSON and YAML.",
        )
        decision = router.route(
            task_id="t3", parent_task_id="parent",
            parent_state=parent, spec=spec,
            engine=RuleEngine(), preferred_tier="mid",
        )
        assert "Sub-task spec" in decision.prompt
        records = read_decisions(path)
        assert records[0]["routing_level"] == "subtask"
        # The sub-task's cache is cold by definition. This is the trace
        # field an interviewer will point at when asking what a sub-task costs.
        assert records[0]["cache_warm"] is False
    finally:
        os.unlink(path)