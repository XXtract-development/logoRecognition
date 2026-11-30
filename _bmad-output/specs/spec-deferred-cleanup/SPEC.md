---
id: SPEC-deferred-cleanup
companions: []
sources:
  - ../../implementation-artifacts/deferred-work.md
---

> **Canonical contract.** Derived from `.memlog.md` (next to this file).

# Three deferred fixes (apps/api)

## Why

Pain: three review findings are still open. A crashed scan stays `pending`/`running` in `logo_scans` until somebody polls it; a stored result can be reused after the reference set changed; the bootstrap declaration guard compares a queue code unnormalised.

## Capabilities

- **CAP-1**
  - **intent:** When the logo-scan worker reports a job as failed (crash, stall), the scan row ends as failed like any other failed scan.
  - **success:**
    - 1.1 Open row: `status=failed`, `reason=recognition_unavailable`, `logoResults` = the failed result plus `stap1 = {route (k4aa only), fase: running ? 'lokalisatie' : 'wachtrij', fout: error message, max 100 chars}`.
    - 1.2 Redis state already terminal (done/failed/superseded): row and Redis are not touched.
    - 1.3 Row done or superseded while Redis is open: row unchanged; if superseded, Redis becomes superseded.
    - 1.4 Redis state gone: an open row is still marked failed, built from the row (the signal word is not restored; accepted, a failed result has no items).
    - 1.5 Database failure: the worker does not crash; Redis still becomes failed.
    - A stalled job that finishes after being marked failed loses its result; intended.
- **CAP-2**
  - **intent:** A stored scan result is reused only while the active reference set (ids and file paths) is the same as when it was made.
  - **success:**
    - 2.1 Same count and newest `createdAt`, other id or `storagePath` in the active set: not deduplicated.
    - 2.2 Unchanged set: deduplicated.
    - 2.3 Hash unavailable: admission succeeds, no reuse lookup, the row stores `<policyVersion>+none` (never looked up).
    - 2.4 An older matching row is found even when a newer row was made for another set.
- **CAP-3**
  - **intent:** The declaration guard in `searchAndQueueClassForReview` compares `t3777Code.trim().toUpperCase()` with the declared marks.
  - **success:** Calling it with `" vegan "` and declared mark `VEGAN` searches the GTIN instead of counting it as non-declaring.

## Constraints

- Public values (`logoResults.referenceVersion` and `.policyVersion`, `logoResults.v1.json`, the GET response) stay as they are.
- No Prisma migration. The internal column `logo_scans.policy_version` (VARCHAR 256) carries `<policyVersion>+<hash>`; hash = sha256 hex over the active rows sorted by id, one line `id|storagePath` each.
- The column value is part of the reuse lookup itself, not only a check afterwards.
- The hash is read inside `referencePoolVersion`'s call, in parallel with the aggregate and under the same 1 s deadline (admission has 3 s in total); a failing hash read does not make the pool version unavailable.
- Database calls stay tolerant: unavailable never becomes an exception.

## Non-goals

- Model, training data, reference rows, object storage.
- Detecting a file overwritten under the same path or re-embedded under the same id.
- A reference set that changes between admission and run (existing behaviour).
- Normalising `t3777Code` elsewhere: the lookups for candidate GTINs and seed image stay exact, so CAP-3 is a defensive fix of the guard, with no end-to-end claim for an unnormalised queue row. No alias mapping.

## Success signal

Tests for 1.1, 1.4, 2.1, 2.3 and CAP-3 fail before the change and pass after it; guard tests stay green, as do the existing api tests.

## Assumptions

- Losing reuse once for rows stored before this change is acceptable (every deploy already does this through the commit key).
