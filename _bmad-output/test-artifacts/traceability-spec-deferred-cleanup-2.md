---
workflowType: testarch-trace
stepsCompleted: [load-context, discover-tests, map-criteria, analyze-gaps, gate-decision]
date: 2026-12-02
---

# Traceability — SPEC-deferred-cleanup-2

Spec: `_bmad-output/implementation-artifacts/spec-deferred-cleanup-2.md`. Prioriteit: P2 (testhygiëne/foutafhandeling, geen gebruikersgedrag).

| Criterium | Test | Dekking |
|---|---|---|
| CAP-1 vorm ≠ (512,), 2D, leeg → ValueError, alle 3 methoden | `test_query_embedding_guard.py:60` (parametrized 7 vectoren × 3 methoden) | FULL |
| CAP-1 NaN/inf → "niet-eindig" | idem :60 | FULL |
| CAP-1 niet-numeriek (tekst, objectdtype) → ValueError | idem :60 | FULL |
| CAP-1 melding noemt verwachte/gekregen vorm | :68 | FULL |
| CAP-1 vóór databaseverbinding | :60 (`get_connection` faalt bij betreden) | FULL |
| CAP-1 lege codelijst blijft `[]` | :74 | FULL |
| CAP-1 geldige vectoren ongewijzigd | bestaand `test_ivfflat_probes_19_14.py`, `test_reference_pool_fingerprint_20_20.py` | FULL |
| CAP-2 dry-run geen writes, 0 | `..._run_orchestration.py:74` | FULL |
| CAP-2 tellingen restored/skip-load/skip-embed/skip-exists | :84 | FULL |
| CAP-2 REINDEX alleen bij restored>0; REINDEX-fout niet fataal | :84, :98, :106, :114, :122 | FULL |
| CAP-2 returncode 1 / 0 (niets gelukt / alles aanwezig / geen dode refs) | :106, :114, :122 | FULL |
| CAP-2 model laden alleen indien nodig | :128, :135 | FULL |

## Bewijs

- Rood vóór fix (acc-code): `pytest tests/unit/test_query_embedding_guard.py` → 7 failed, 1 passed.
- Groen na fix: 37 passed, 1 skipped (de twee nieuwe bestanden + `test_ivfflat_probes_19_14` + `test_reference_pool_fingerprint_20_20`); `black --check app` schoon.
- Mutatie CAP-2 (REINDEX altijd) → 3 failed; reviewmutaties door Opus-review: 4/4 gevangen, 2 gaten (objectdtype, melding niet-eindig) daarna gedicht.
- Geen database gebruikt (`TEST_DATABASE_URL` ongezet; integratietest slaat over).
- Hele `tests/unit` lokaal: 11 failures identiek op ongewijzigde acc-code (omgeving: `imagehash`, `torch`, opencv-versie ontbreken lokaal); CI is gezaghebbend.

## Gate: **PASS** (12/12 criteria FULL; 0 gaten)
