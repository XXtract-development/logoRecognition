---
stepsCompleted: ['step-01-preflight-and-context', 'step-02-generation-mode', 'step-03-test-strategy', 'step-04-generate-tests', 'step-04c-aggregate', 'step-05-validate-and-complete']
lastStep: 'step-05-validate-and-complete'
lastSaved: '2026-12-03'
inputDocuments: ['_bmad-output/plan-321-uncovered-checks-ci.md', '.github/tests/test_ci_mypy.py']
---

# ATDD checklist — item 321, uncovered checks in CI

Mode: AI generation, sequential. The API/E2E workers do not apply (the subject is a workflow file).
Tests are not skip-marked: the red run itself is the required evidence.

Test file: `.github/tests/test_ci_stale_checks.py` (unit level, P1), run by the existing CI step
`python -m unittest discover -s .github/tests -v`.

| AC | Test |
|----|------|
| trigger | test_pull_requests_to_acc_trigger_ci (guard, green before the change) |
| AC1 | test_ac1_api_postgres_integration_tests_run |
| AC2 | test_ac2_repository_level_ml_tests_run |
| AC3 | test_ac3_dependency_review_blocks_high_in_all_scopes |
| AC4 | test_ac4_secret_scan_covers_only_pr_commits_and_redacts |
| AC5 | blocking_step() in AC1-AC4, test_ac5_new_jobs_are_read_only |

## Red run

`python .github/tests/test_ci_stale_checks.py` before the change: 6 tests, 5 failing, 1 passing (trigger guard).

## Green

Add the steps and jobs to `.github/workflows/ci-cd.yml`.
