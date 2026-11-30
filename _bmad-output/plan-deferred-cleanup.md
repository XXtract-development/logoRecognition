---
title: 'Three deferred fixes (apps/api)'
type: bugfix
ticket: 'SPEC-deferred-cleanup'
created: '2026-11-30'
status: ready-for-dev
baseline_revision: 'af5a775a3f28db0bd10266f2578883e18d8fa870'
route: 'oneshot'
route_source: 'auto'
risk: 'medium'
review: ''
review_source: ''
lenses_ran: []
review_loop_iteration: 0
context: ['_bmad-output/specs/spec-deferred-cleanup/SPEC.md']
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** A crashed or stalled logo scan stays open in the table until someone polls it; a stored scan result can be reused after the reference set changed; the bootstrap declaration guard compares a queue code without trimming or uppercasing it.

**Approach:** Implement `_bmad-output/specs/spec-deferred-cleanup/SPEC.md` CAP-1 (worker failed handler), CAP-2 (reference-set hash in the reuse key), CAP-3 (normalise the code in the guard). Public `logoResults` values do not change; no migration.

**Route gate:** intent gaps none (spec complete); irreversibles none (no migration, no push); footprint 3 source files, about 60 changed lines → oneshot.

</frozen-after-approval>

## Code Map

- `apps/api/src/services/pipeline/logo-scan-flow.ts`: `registerLogoScanWorker` ('failed' handler), `submitLogoScan` (reuse key, `findReusableScan` call), `sameRequest`, `runLogoScanJob` catch block (pattern to mirror: `failedState` + `saveOutcome` + `writeIfOpen`). Reuse `foutklasse`, `routeOf`, `stateFromRow`, `findScan`, `readState`, `terminal`.
- `apps/api/src/services/pipeline/logo-scan-store.ts`: `referencePoolVersion` (aggregate; add hash read in parallel, sorted by id, `id|storagePath` lines, sha256 hex), `ScanKey`, `findReusableScan`.
- `apps/api/src/services/flywheel/bootstrap-run.ts` line ~451: declaration guard in `searchAndQueueClassForReview`.
- Red tests: `apps/api/src/__tests__/routes/logo-scans-deferred.atdd.test.ts`, `apps/api/src/__tests__/services/flywheel-bootstrap-run.test.ts` (CAP-3 block). Do not change them.
- Do not change: `policyVersion()` in `gs1-mapping.ts`, `logoResults.policyVersion` (gs1-block), `buildLogoResults`.

## Tasks & Acceptance

1. CAP-1: `failCrashedJob(scanId, err)`. Redis terminal → return. Redis open → build failed state, `saveOutcome`; superseded → Redis superseded, else Redis failed. Redis gone → build from row (`findScan` → `stateFromRow`), save row only. Given a crashed open scan, when the worker reports failed, then the row is `failed` / `recognition_unavailable` with `stap1 {fase, fout ≤100}`.
2. CAP-2: `referencePoolVersion` returns `{ version, hash? }`; the hash failing does not void the version. `submitLogoScan` stores `policyVersion()+<hash|none>`, looks up only when a hash exists, and passes that value in the `findReusableScan` where. `sameRequest` compares the same combined value.
3. CAP-3: guard compares `t3777Code.trim().toUpperCase()`.
4. Versions and deferred-work lines (see Review step note below).

## Design Notes

Stored column keeps `policyVersion()` as prefix so existing rows are not misread; rows stored before this change are no longer reused (accepted in SPEC assumptions).

## Verification

- `cd apps/api && npx vitest run src/__tests__/routes/logo-scans-*.test.ts src/__tests__/services/flywheel-bootstrap*.test.ts src/__tests__/services/gs1-block*.test.ts --maxWorkers=2 --minWorkers=1`
- `cd apps/api && npx tsc --noEmit`
