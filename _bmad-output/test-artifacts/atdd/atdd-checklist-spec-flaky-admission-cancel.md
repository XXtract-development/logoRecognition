---
runScope: 'spec'
runKey: 'story-spec-flaky-admission-cancel'
testMode: 'red'
testEntry: 'bmad-tea-automate'
testOperation: 'create'
workflowStatus: 'completed'
stepsCompleted: ['step-01-preflight-and-context', 'step-02-generation-mode', 'step-03-test-strategy', 'step-04-generate-tests', 'step-05-validate-and-complete']
lastStep: 'step-05-validate-and-complete'
lastSaved: '2026-11-30'
storyId: 'spec-flaky-admission-cancel'
storyKey: 'spec-flaky-admission-cancel'
storyFile: '_bmad-output/specs/spec-flaky-admission-cancel/SPEC.md'
ticketRef: ''
atddChecklistPath: '_bmad-output/test-artifacts/atdd/atdd-checklist-spec-flaky-admission-cancel.md'
generatedTestFiles: ['apps/ml-service/tests/test_artwork_strict_runtime.py']
auto_validate: true
auto_heal_failures: false
max_healing_iterations: 0
use_mcp_healing: false
healing_rounds_used: 0
---

# ATDD red checklist: spec-flaky-admission-cancel

## Identity and route

- Input: `_bmad-output/specs/spec-flaky-admission-cancel/SPEC.md` (no v7 ticket, no story file). The spec's CAP list is the criterion registry.
- Stack: backend (pytest, ASGI tests). The skill's TypeScript/Playwright scaffold convention (`test.skip`) does not apply. The scaffold is an active pytest test that is expected to FAIL.
- Execution mode: sequential (one author, no worker subagents).
- Heal loop: disabled for this run (`auto_heal_failures: false`). Reason: the failing assertion is the wait step that CAP-1 requires to change; repairing it here would turn the red test green before the fix, which the spec forbids.

## Criterion mapping

| Criterion | Scaffold | Status |
|---|---|---|
| CAP-5 (rode reproductie) | `test_forced_order_cancelled_work_finishes_last` in `apps/ml-service/tests/test_artwork_strict_runtime.py` | verified red |
| CAP-1 to CAP-4 | not scaffolded here; bmad-build covers them with the same test (wait step) and the existing 503/admission assertions | open for build |
| CAP-3 (teardown) | not scaffolded as a separate test | open for build |

## Red evidence

- Command: `pytest tests/test_artwork_strict_runtime.py::test_forced_order_cancelled_work_finishes_last -q` from `apps/ml-service`.
- Result: 1 failed. Assertion `assert not route._STRICT_TASKS` at line 282, with a pending admitted task still in the set.
- Repeat: 10 of 10 runs fail at the same line (scratch loop driver).
- Full output: `_bmad-output/test-artifacts/spec-flaky-admission-cancel-red-run.txt`.

## Not run

- Full test suite: not run (one targeted run only, per team rule).
- Step 04c aggregation: not needed with one author.
