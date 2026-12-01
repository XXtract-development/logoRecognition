---
stepsCompleted: ['step-01-preflight-and-context','step-02-generation-mode','step-03-test-strategy','step-04-generate-tests','step-05-validate-and-complete']
lastStep: 'step-05-validate-and-complete'
lastSaved: '2026-12-01'
inputDocuments: ['_bmad-output/specs/spec-dependabot-critical-high/SPEC.md']
---

# ATDD checklist: SPEC-dependabot-critical-high

Mode: AI generation, backend-style manifest checks (no browser).

| CAP | Priority | Test | PR-A state |
|---|---|---|---|
| 1 | P0 | .github/tests/test_dependency_security.py::Removed.test_cap1_* | red |
| 1 (export unchanged) | P1 | apps/web/src/utils/export.test.ts | green guard (baseline) |
| 2 | P0 | Removed.test_cap2_* | red |
| 3 | P0 | Pinned.test_cap3_vitest | red |
| 4 | P1 | added with PR-B | - |
| 5 | P1 | added with PR-C | - |

## Red run (PR-A)

`python3 -m unittest discover -s .github/tests -p test_dependency_security.py` — 5 tests, 5 failures.

```
FAIL: test_cap3_vitest (test_dependency_security.Pinned.test_cap3_vitest)
FAIL: test_cap1_jspdf (test_dependency_security.Removed.test_cap1_jspdf)
FAIL: test_cap1_no_references (test_dependency_security.Removed.test_cap1_no_references)
FAIL: test_cap2_dead_test_block (test_dependency_security.Removed.test_cap2_dead_test_block)
FAIL: test_cap2_happy_dom (test_dependency_security.Removed.test_cap2_happy_dom)
Ran 5 tests in 0.005s
FAILED (failures=5)
```

## PR-B: CAP-4 (vite 6.4.4), red phase 2026-12-01

- [ ] `test_cap4_vite_direct`: apps/web importer in the lockfile resolves vite 6.4.4; no other 6.x.
- [ ] `test_cap4_asset_names_not_required`: `assetFileNames` does not dereference `assetInfo.name` unguarded.
- Not unit-testable (evidence by command / ACC check): web type-check, tests, `vite build`; ACC bundle name changes on a cache-free request.

Command: `python3 -m unittest discover -s .github/tests -p test_dependency_security.py` -> 2 failing, 5 passing.

## PR-C: CAP-5 (sharp 0.35.5), red phase 2026-12-01

- [ ] `test_cap5_sharp_patched`: every sharp in the lockfile is >= 0.35.5.
- [ ] `test_cap5_docker_runtime_gate`: the runtime stage of the root Dockerfile fails the build unless sharp >= 0.35.5 and encodes a PNG.
- Not unit-testable (evidence by command / ACC check): api type-check and tests; changelog check; 0.33.5 vs 0.35.5 comparison; ACC app container healthy.

Command: `python3 -m unittest discover -s .github/tests -p test_dependency_security.py` -> 2 failing, 7 passing.
