from dataclasses import dataclass


@dataclass
class SubTaskSpec:
    objective: str
    files: list
    constraints: list
    dependencies: list
    acceptance_criteria: list
    expected_deliverable: str
    parent_context_summary: str

    def to_prompt(self) -> str:
        return f"""# Sub-task spec

## Objective
{self.objective}

## Parent context summary
{self.parent_context_summary}

## Relevant files
{chr(10).join(f'- {f}' for f in self.files) or '- (none specified)'}

## Constraints
{chr(10).join(f'- {c}' for c in self.constraints) or '- (none specified)'}

## Dependencies
{chr(10).join(f'- {d}' for d in self.dependencies) or '- (none specified)'}

## Acceptance criteria
{chr(10).join(f'- {a}' for a in self.acceptance_criteria) or '- (none specified)'}

## Expected deliverable
{self.expected_deliverable}
"""