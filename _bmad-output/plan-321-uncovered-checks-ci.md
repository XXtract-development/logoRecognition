---
title: 'Item 321: run the uncovered tests and checks on PRs to acc'
type: chore
ticket: ''
created: '2026-12-03'
status: built
baseline_revision: '9fc62acc5ee36247bb96c19c172d2e66f4a85bdd'
route: oneshot
route_source: auto
risk: low
review: quick
review_source: pinned
lenses_ran: [quick]
review_loop_iteration: 0
context: []
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** The separate test and security workflows only trigger on `main`/`develop` (or are disabled), so on `acc` several things are checked by nothing: the API tests against a real Postgres, four repository-level Python test files, newly added vulnerable dependencies, and newly committed secrets.

**Approach:** Add exactly those to `.github/workflows/ci-cd.yml` so they run on PRs to `acc` and fail the run on any error. Only checks that are green today and need no secrets, paid service or product choice.

**Success signal:** The PR to `acc` shows these four checks executed and green.

</frozen-after-approval>

## Suggested Review Order

## Tasks & Acceptance

**Acceptance Criteria:**
- AC1: Given a PR or push to `acc`, when CI/CD Pipeline runs, then the API Postgres integration tests (`test:integration`) run in `test-node` and a failure fails the job.
- AC2: Given the same, then `tests/test_artwork_processing.py`, `test_localization_multiscale.py`, `test_localization_precision.py` and `test_pipeline_endpoint.py` run in `test-ml-service` and a failure fails the job.
- AC3: Given a pull request, then a dependency review fails on a newly introduced vulnerability of severity high or worse, in runtime and development scope.
- AC4: Given a pull request, then a secret scan of only the PR's commits fails on a finding, with values redacted from the log.
- AC5: None of the above has `continue-on-error`, `|| true` or a non-zero-swallowing option; no existing job, step, deploy workflow or other workflow file changes.

## Implementation Notes

Route gate: intent gaps none; irreversibles none (CI file and one test only, revertable); footprint small (under 100 lines, two files). Route oneshot.

Boundaries: no deletions, no changes to deploy/disabled/other workflows, no repository settings, no product code. Do not touch `codex/ghs-dense-symbol-training`, `.agents/`, `_bmad/`, `.claude/`, `.gitignore`, `skills-lock.json`.

Built directly (oneshot): `ci-cd.yml` got two steps and two jobs. Positive control for the secret scan on a throwaway repo: planted key -> exit 1, redacted. An empty or unreadable range would pass silently, hence the range count check and the `ERR` log check (gitleaks exits 0 when git fails; merge-commit additions need `--diff-merges=remerge`). Controls after review: merge-commit key exit 1, unreadable range exit 2, empty range exit 1, clean exit 0. "Blocking" means the run goes red: `acc` has no branch protection. `.github/tests` 53/53.

Measured 2026-12-03 (local): `pnpm test:integration` 4/4; the four Python files 42/42; the other nine `tests/test_*.py` files do not pass (4 collection errors, 19 failures) and stay out. Existing `security-scan` job is all `|| true` / `exit-code: 0` with findings; unchanged.

## Plan Change Log

## Review Triage Log

One Opus pass (quick lens, bundled per brief): 0 high, 9 patched, 2 false/rejected.

- false -- dependency graph does not read `pnpm-lock.yaml`: the compare API (what the action calls) lists `pnpm-lock.yaml` additions/removals for commits c89dd45, 8a94c0b, b9d8717.
- medium, patched -- PR could silence its own scan: config/ignore files removed, `--ignore-gitleaks-allow`.
- low, patched -- empty range passed: count must be > 0.
- medium, patched -- merge-commit additions unscanned (reproduced): `--diff-merges=remerge`.
- found while verifying, high, patched -- gitleaks exits 0 on a git error (reproduced): `ERR` lines fail the step.
- medium, patched -- skip markers would keep the ML step green: acceptance test forbids them.
- low, patched -- `pnpm --filter` with no match exits 0: `--fail-if-no-match`.
- medium, patched -- loose swallow/AC1/AC2 matching: exact command comparison, script pinned, shell overrides rejected.
- medium, patched -- AC3/AC4 accepted weakening inputs: exact `with` and script comparison.
- low, patched -- push to `acc` trigger unasserted: asserted.
- low, patched in trace only -- "no existing job/workflow changes" has no unit test: verified on the diff, recorded in the trace.
- false -- `.gitignore` swept into the commit: changed by the BMAD tooling, not part of this change; commit uses explicit paths.

## Verification

**Commands:**
- `python -m unittest discover -s .github/tests -v` -- expected: all pass
- `pnpm --filter @logo-recognition/api test:integration` -- expected: 4 passed
- `python -m pytest tests/test_artwork_processing.py tests/test_localization_multiscale.py tests/test_localization_precision.py tests/test_pipeline_endpoint.py -q` -- expected: 42 passed
