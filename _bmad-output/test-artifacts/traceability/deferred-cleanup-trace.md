# Traceability — SPEC-deferred-cleanup (30-11-2026)

A = apps/api/src/__tests__/routes/logo-scans-deferred.atdd.test.ts, B = services/flywheel-bootstrap-run.test.ts

| Criterion | Test (name starts with) | Coverage |
|---|---|---|
| 1.1 open row stored failed with stap1 (wachtrij; running k4aa) | A "1.1 open row", "1.1 a running k4aa scan" | FULL |
| 1.2 terminal Redis untouched | A "1.2" | FULL |
| 1.3 superseded / done row unchanged, Redis follows | A "1.3" (2) | FULL |
| 1.4 Redis state gone | A "1.4" | FULL |
| 1.5 database failure / Redis unreadable | A "1.5" (2) | FULL |
| 2.1 other id or path: no reuse | A "2.1" (2) | FULL |
| 2.2 same set: reused, public values unchanged | A "2.2" | FULL |
| 2.3 hash failing or hanging: no reuse, `+none` | A "2.3" (2) | FULL |
| 2.4 older matching row found | A "2.4" | FULL |
| CAP-3 guard normalises | B "SPEC-deferred-cleanup CAP-3" | FULL |

Red first: commit af5a775, 8 failed / 38 passed. After: targeted run (logo-scans*, flywheel-bootstrap*, gs1-*) 308 passed, 10 todo, 0 failed; `tsc --noEmit` clean.
Review: spec (15 findings) and diff (11 findings), one bundled Opus round each, all applied (diff note 11, one-time loss of reuse, is accepted in the spec).

**Gate: PASS** (10/10 criteria covered).
