from pi_router.routing.spec_builder import SubTaskSpec


def test_spec_prompt_contains_all_required_sections():
    spec = SubTaskSpec(
        objective="Fix the bug.",
        files=["src/a.py"],
        constraints=["No new deps"],
        dependencies=["src/b.py"],
        acceptance_criteria=["test_a passes"],
        expected_deliverable="Patch",
        parent_context_summary="Bug in function f.",
    )
    text = spec.to_prompt()
    for section in [
        "Objective", "Parent context summary", "Relevant files",
        "Constraints", "Dependencies", "Acceptance criteria",
        "Expected deliverable",
    ]:
        assert section in text