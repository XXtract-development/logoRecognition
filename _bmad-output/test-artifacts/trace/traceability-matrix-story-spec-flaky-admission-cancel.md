---
runScope: 'story'
runKey: 'story-spec-flaky-admission-cancel'
targetType: 'story'
targetId: 'SPEC-flaky-admission-cancel'
targetLabel: 'Flaky test: admissie gecontroleerd voordat het geannuleerde werk klaar was'
workflowStatus: 'completed'
stepsCompleted: ['step-01-load-context', 'step-02-discover-tests', 'step-03-map-criteria', 'step-04-analyze-gaps', 'step-05-gate-decision']
lastStep: 'step-05-gate-decision'
lastSaved: '2026-11-30'
coverageBasis: 'acceptance_criteria'
oracleConfidence: 'high'
oracleResolutionMode: 'spec_artifact'
oracleSources: ['_bmad-output/specs/spec-flaky-admission-cancel/SPEC.md']
externalPointerStatus: 'not_used'
oracleGranularity: 'criteria'
sourceSha: 'fa10bc687e33e0740e5a52d9512fe95f522067bb'
collectionStatus: 'COLLECTED'
---

# Traceability Matrix & Gate Decision - SPEC-flaky-admission-cancel

**Target:** SPEC-flaky-admission-cancel (fix/flaky-admission-cancel, base fa10bc6, working tree at fa10bc687e33e0740e5a52d9512fe95f522067bb plus the uncommitted test changes)
**Date:** 2026-11-30
**Evaluator:** TEA trace (autonomous, headless)
**Coverage Oracle:** acceptance_criteria (SPEC CAP-1 to CAP-5; formal spec, no v7 epic R-lines)
**Oracle Confidence:** high
**Oracle Sources:** _bmad-output/specs/spec-flaky-admission-cancel/SPEC.md

## Run identity notes

- The target is a spec, not a v7 ticket or v6 story file. The gate type is `story` and the run key `story-spec-flaky-admission-cancel` names the spec id. This is a deviation from the skill's identity contract, recorded here.
- No live verification results file was used. `collectionStatus` is COLLECTED from the static test file plus the run artifacts listed below.
- Priorities are inferred (the SPEC states none): `priorityBasis: inferred` for every row.
- Constraints (no skip, xfail, retry or longer timeout; app/ unchanged; release.wait(2) and the 1000 ms budget unchanged) are checked as constraints, not as oracle rows. Checked: `git diff fa10bc6` adds no skip or xfail; `git diff --stat fa10bc6 -- apps/ml-service/app` is empty; the 1000 ms budget (line 81) and `release.wait(2)` (line 211) are unchanged.

---

## PHASE 1: REQUIREMENTS TRACEABILITY

### Coverage Summary

| Priority  | Total Criteria | FULL Coverage | Coverage % | Status |
| --------- | -------------- | ------------- | ---------- | ------ |
| P0        | 3              | 3             | 100%       | PASS   |
| P1        | 2              | 2             | 100%       | PASS   |
| P2        | 0              | 0             | n/a        | n/a    |
| P3        | 0              | 0             | n/a        | n/a    |
| **Total** | **5**          | **5**         | **100%**   | PASS   |

Test file: `apps/ml-service/tests/test_artwork_strict_runtime.py`. Helper `_drain_admitted` at line 185.

### Detailed Mapping

#### CAP-1 (P0): admissie-assert na het werk

- **Coverage:** FULL
- **Priority basis:** inferred
- **Tests:**
  - `test_actual_work_holds_admission_after_caller_cancellation` - `apps/ml-service/tests/test_artwork_strict_runtime.py:238`
    - **Then:** `assert not route._STRICT_TASKS` after the admitted work is drained
  - `test_forced_order_cancelled_work_finishes_last` - `apps/ml-service/tests/test_artwork_strict_runtime.py:309`
    - **Then:** `assert not route._STRICT_TASKS` after `release_first.set()` and `_drain_admitted`
- **Evidence for the 5 s failure deadline:** `apps/ml-service/tests/test_artwork_strict_runtime.py:190` (`asyncio.wait(..., timeout=5)`) and `:191` (assertion on unfinished work). No fixed sleep is used as a sync point in either test.
- **Gaps:** none.

#### CAP-2 (P0): geforceerde volgorde

- **Coverage:** FULL
- **Priority basis:** inferred
- **Tests:**
  - `test_forced_order_cancelled_work_finishes_last` - `apps/ml-service/tests/test_artwork_strict_runtime.py:286`
    - **Then:** `assert first_entered.is_set()` (the first request has entered the model before the second is sent)
  - same test - `apps/ml-service/tests/test_artwork_strict_runtime.py:294`
    - **Then:** `assert second_entered.is_set()` (second has entered before the cancel)
- **Mechanism:** the counter is behind `threading.Lock` (line 264); separate release events `release_first` (line 259, waited at 269) and `release_second` (line 260, waited at 272); `release_first` is set only at line 307, after the second caller answered.
- **Gaps:** none.

#### CAP-3 (P1): geen openstaande taak na de test

- **Coverage:** FULL
- **Priority basis:** inferred
- **Tests:**
  - `test_forced_order_cancelled_work_finishes_last` - `apps/ml-service/tests/test_artwork_strict_runtime.py:309` (`assert not route._STRICT_TASKS` on the success path)
  - same test - `apps/ml-service/tests/test_artwork_strict_runtime.py:314-321` (`finally:` sets both release events, cancels and gathers the request tasks, drains the admitted work)
  - `test_actual_work_holds_admission_after_caller_cancellation` - `apps/ml-service/tests/test_artwork_strict_runtime.py:238-245` (same try/finally shape)
- **No PytestUnraisableExceptionWarning:** not an in-test assertion. Evidence is the run output: `pytest -W always` on the file (23 passed) and the 50x loops with `grep -c Unraisable` = 0 for both tests (scratchpad `flaky/final-*.txt`, `flaky/after-*.txt`).
- **Gaps:** none.

#### CAP-4 (P0): runtimegedrag ongewijzigd

- **Coverage:** FULL
- **Priority basis:** inferred
- **Tests:**
  - `test_forced_order_cancelled_work_finishes_last` - `apps/ml-service/tests/test_artwork_strict_runtime.py:298` (`len == 2`) and `:300` (`busy.status_code == 503`): 503 at the cap
  - same test - `apps/ml-service/tests/test_artwork_strict_runtime.py:304` (`len == 1`) and `:306` (`admitted.status_code == 200`): admitted at len 1
  - same test - `apps/ml-service/tests/test_artwork_strict_runtime.py:312-313` (`status_code == 200` and `t3777_code == "UNKNOWN"`): 200 UNKNOWN with nothing admitted
  - `test_actual_work_holds_admission_after_caller_cancellation` - `apps/ml-service/tests/test_artwork_strict_runtime.py:232, 234` (`len == 2`, 503)
- **Gaps:** none.

#### CAP-5 (P1): rode reproductie

- **Coverage:** FULL (run artifact)
- **Priority basis:** inferred
- **Evidence:** `_bmad-output/test-artifacts/spec-flaky-admission-cancel-red-run.txt`: `1 failed in 3.65s`, failing at `assert not route._STRICT_TASKS` with a pending admitted task (`artwork.py:113`), and the 10-run loop `RESULT runs=10 failures=10`.
- **Caveat:** the red run was recorded on the pre-fix version of the forced-order test, which used the old wait step (`await second; await asyncio.sleep(0); assert not route._STRICT_TASKS`). That file is historical evidence; the current test file no longer contains that step. The green counterpart is the 50x loop below.
- **Gaps:** none beyond the caveat.

### Constraint checks (not oracle rows)

- No skip, xfail or retry added (`git diff fa10bc6` grep: no matches for skip/xfail).
- No change under `apps/ml-service/app/` (`git diff --stat` empty).
- Existing budget and wait values unchanged: 1000 ms (line 81), `release.wait(2)` (line 211).
- Poll loops in the new test were 400 iterations; reduced to 100 to match the sibling test. Not a longer timeout.

### Run evidence

- Targeted file: `pytest tests/test_artwork_strict_runtime.py -q` gives 23 passed (run after the review fixes).
- 50x loop per test after the fix (`flaky/loop_runner.py`): `test_forced_order_cancelled_work_finishes_last` 50/50 green, 0 failures, 0 unraisable; `test_actual_work_holds_admission_after_caller_cancellation` 50/50 green, 0 failures, 0 unraisable.

### Rejected evidence

None. No test claims a criterion in its title without establishing it.

---

## PHASE 2: GATE DECISION

Thresholds (gate policy, skill defaults): P0 required 100%, P1 target 90%, P1 minimum 80%, overall minimum 80%.

| Check | Result | Threshold | Outcome |
| ----- | ------ | --------- | ------- |
| P0 coverage | 3/3 = 100% | 100% | met |
| Overall coverage | 5/5 = 100% | 80% | met |
| P1 coverage | 2/2 = 100% | target 90%, minimum 80% | target met |

**GATE: PASS.** Every P0 criterion is FULL, P1 meets target, overall meets minimum. Rule 4 applies.

Caveats for the reader:
- Priorities are inferred, not stated in the SPEC.
- CAP-5 rests on a historical run artifact, not a live test assertion.
- The 50x loop ran on this machine; CI results are not part of this trace.
