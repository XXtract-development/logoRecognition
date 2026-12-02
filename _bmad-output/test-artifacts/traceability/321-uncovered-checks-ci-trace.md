---
stepsCompleted: ['step-01-load-context', 'step-02-discover-tests', 'step-03-map-criteria', 'step-04-analyze-gaps', 'step-05-gate-decision']
lastStep: 'step-05-gate-decision'
lastSaved: '2026-12-03'
---

# Traceability — item 321, uncovered checks in CI

Spec: [plan](../../plan-321-uncovered-checks-ci.md). Mode: sequential.
Tests: `.github/tests/test_ci_stale_checks.py` (6, unit level), run in CI by the step "Run CI environment contracts".

| AC | Priority | Automated test | Behaviour proof (local, 2026-12-03) | Coverage |
|----|----------|----------------|--------------------------------------|----------|
| AC1 API Postgres tests | P1 | test_ac1_..., trigger test | `pnpm --fail-if-no-match --filter @logo-recognition/api test:integration`: 4/4 | FULL |
| AC2 four ML test files | P1 | test_ac2_..., trigger test | pytest on the four files: 42 passed | FULL |
| AC3 dependency review | P1 | test_ac3_... | the compare API lists pnpm-lock changes; the action runs only on GitHub | FULL (config) |
| AC4 secret scan | P1 | test_ac4_... | merge-commit key exit 1, unreadable range exit 2, empty range exit 1, clean exit 0 | FULL |
| AC5 blocking, nothing else changed | P1 | blocking_step() in AC1-AC4, test_ac5_... | one-off structural compare with 9fc62ac: all old jobs and steps identical; only ci-cd.yml among workflows | FULL |

AC5's "nothing else changes" clause is a one-off check on this change, not a permanent test.

Heuristics: no endpoints or auth paths in scope; error paths covered for AC4 by the controls above.

Limits: AC3 has no negative control (it would need a PR that adds a vulnerable package). `acc` has no
branch protection, so "blocking" means a red run, not a refused merge.

## Gate

P0: none. P1: 5/5 FULL. Overall: 5/5.

**PASS**
