---
stepsCompleted: ['step-01-load-context','step-02-discover-tests','step-03-map-criteria','step-04-analyze-gaps','step-05-gate-decision']
lastStep: 'step-05-gate-decision'
lastSaved: '2026-12-01'
---

# Traceability: SPEC-dependabot-critical-high

## PR-A (CAP-1..CAP-3)

| Criterion | Priority | Evidence | Coverage |
|---|---|---|---|
| CAP-1 jspdf, jspdf-autotable gone from manifests and lockfile | P0 | test_dependency_security.py `test_cap1_jspdf` | FULL |
| CAP-1 no source or build reference | P0 | `test_cap1_no_references` | FULL |
| CAP-1 web type-check, tests, build; CSV export unchanged | P1 | `export.test.ts`; tsc, 201 web tests, vite build (2026-12-01) | FULL |
| CAP-2 happy-dom gone, dead test block gone | P0 | `test_cap2_happy_dom`, `test_cap2_dead_test_block` | FULL |
| CAP-2 web tests run under jsdom | P1 | 201 web tests | FULL |
| CAP-3 vitest family resolves to 2.1.9 only | P0 | `test_cap3_vitest` | FULL |
| CAP-3 web and api suites pass | P1 | web 201, api 1687 passed | FULL |

Red before build: 5 of 5 dependency tests failed. CI runs `.github/tests` in job "Test ML Service".

Gaps: none. Endpoint, auth and error-path heuristics: not applicable (dependency change).

## Gate (PR-A): PASS

P0 4/4 (100%), P1 3/3 (100%), overall 7/7.

## PR-B: CAP-4 (vite 6.4.4), 2026-12-01

| Criterion | Evidence | Status |
|---|---|---|
| apps/web vite resolves to 6.4.4 | `test_cap4_vite_direct` (red before build, green after) | FULL |
| type-check, tests, `vite build` pass | tsc exit 0; 201 web tests; `vite build` "vite v6.4.4", same file set as 6.0.3; CI step "Build web" | FULL |
| `assetFileNames` not dependent on `assetInfo.name` | `test_cap4_asset_names_not_required`; TS2345 gone | FULL |
| ACC runs the vite 6.4.4 build | image build log of the merge commit + cache-free request (after deploy) | PENDING (post-merge) |

Gate: PASS for merge (3/3 pre-merge criteria); the post-merge ACC check decides whether it stays.
