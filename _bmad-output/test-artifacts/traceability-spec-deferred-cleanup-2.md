---
workflowType: testarch-trace
stepsCompleted: ['step-01-load-context', 'step-02-discover-tests', 'step-03-map-criteria', 'step-04-analyze-gaps', 'step-05-gate-decision']
lastStep: 'step-05-gate-decision'
lastSaved: '2026-12-02'
date: 2026-12-02
---

# Traceability — SPEC-deferred-cleanup-2 (incl. PR #64 review fixes)

Specs: `_bmad-output/implementation-artifacts/spec-deferred-cleanup-2.md` en `_bmad-output/plan-pr64-review-findings.md`. Stack: backend (pytest, geen database). Prioriteit: P2, behalve de nulvector-rij (P1: valse 100%-match). Regelnummers = `def`-regel van de test in de huidige bestanden.

Bestanden: `G` = `apps/ml-service/tests/unit/test_query_embedding_guard.py`, `Z` = `.../test_query_embedding_zero_nan_pr64.py`, `R` = `.../test_restore_recyclable_refs_run_orchestration.py`.

| Criterium | Test | Dekking |
|---|---|---|
| CAP-1 vorm ≠ (512,), 2D, leeg → ValueError, alle 3 methoden | G:60 (7 vectoren × 3 methoden) | FULL |
| CAP-1 NaN/inf → "niet-eindig"; tekst/objectdtype → "niet numeriek" | G:60 | FULL |
| CAP-1 melding noemt verwachte/gekregen vorm | G:68 | FULL |
| CAP-1 vóór databaseverbinding | G:60 (`get_connection` faalt bij betreden) | FULL |
| CAP-1 lege codelijst blijft `[]` | G:74 | FULL |
| CAP-1 geldige vector gaat door guard, `$1` is float32-lijst (alle 3 methoden) | Z:127 (willekeurige genormaliseerde float64-vector; vergelijkt met `astype(float32)`) | FULL |
| Fix 1 nulvector geweigerd vóór verbinding (alle 3) | Z:80 | FULL |
| Fix 1 bijna-nul (float64 1e-50, −0.0, 1e-22) geweigerd | Z:97 | FULL |
| Fix 1 NaN-similarity-rij is geen match (beide referentiezoekfuncties) | Z:112 | FULL |
| Fix 1 NaN-rij in `find_similar_logos` blijft geen match | Z:105 | FULL |
| Fix 1 eindige similarity matcht nog steeds | Z:120 | FULL |
| CAP-2 dry-run geen writes, 0 | R:101 | FULL |
| CAP-2 tellingen restored/skip-load/skip-embed/skip-exists, REINDEX eenmaal | R:111 | FULL |
| CAP-2 REINDEX-fout niet fataal | R:125 | FULL |
| CAP-2 returncode 1 (niets gelukt), geen REINDEX | R:133 | FULL |
| CAP-2 returncode 0 alles aanwezig, geen REINDEX | R:141 | FULL |
| CAP-2 returncode 0 bij nul dode refs | R:149 | FULL |
| CAP-2 model laden alleen indien nodig | R:155, R:162 | FULL |
| Review 4 transactie per ref (3 betreden, niet actief bij load, wél actief bij write) | R:168 + asserts in nep-load/-write | FULL |
| Review 5 model/storage-argumenten naar `_load_and_embed` (identiteit) | assert in nep-load (fixture `env`), actief in alle apply-tests R:111–R:141 | FULL |

## Bewijs

Omgeving: wegwerp-venv (reviewer-scratchpad, python 3.11), `MODEL_PATH` naar tijdelijke map; geen database (`TEST_DATABASE_URL` ongezet, integratietest slaat over).

- Rood vóór fix (acc-code 26a69d9, eerste testversie): `pytest tests/unit/test_query_embedding_zero_nan_pr64.py tests/unit/test_restore_recyclable_refs_run_orchestration.py tests/unit/test_query_embedding_guard.py tests/unit/test_ivfflat_probes_19_14.py tests/unit/test_reference_pool_fingerprint_20_20.py` → **5 failed, 43 passed, 1 skipped**: de 3 nulvector-tests en 2 NaN-tests (een NaN-rij kwam als `similarity 1.0` terug: bevestigt bevinding 1 op de code). De daarna toegevoegde tests (bijna-nul, logos-NaN, transactie-telling) brengen het totaal op 58 + 1 skip.
- Eerder PR #64-bewijs gecorrigeerd: "7 failed, 1 passed" paste niet bij het gecommitte guardbestand. Gemeten door de reviewer op de code vóór PR #64: de testbestanden van PR #64 geven **22 failed, 1 passed** (de ene groene is de lege-codelijst-test). Dit cijfer komt van de reviewer en is hier niet opnieuw gemeten (UNVERIFIED; bevestigen door de twee PR #64-testbestanden tegen een checkout van `cf0826b` te draaien).
- Groen na fix: zelfde commando → **58 passed, 1 skipped**. `black==24.1.1 --check`, `isort==5.13.2 --check-only`, `ruff==0.1.14 check` schoon op de vijf gewijzigde bestanden.
- Mutaties (door deze run gedraaid op `scripts/restore_recyclable_refs.py`, daarna hersteld): `async with conn.transaction()` weg → 4 failed; `_load_and_embed(None, None, r)` → 5 failed; transactie om de hele lus → 5 failed. Door de Opus-review, op inspectie: nulvectorcheck weg, `isfinite`-skip weg, skip na klem, float32-cast weg → gevangen.
- Hele `tests` lokaal: failures/errors door ontbrekende `cv2`, `fastapi`, `torch`, `imagehash` in de wegwerp-venv (omgeving; geen enkele raakt `find_similar_*`). CI is gezaghebbend.

## Bekende restpunten (deferred-work, niet in dit gate)

- Nul-embedding aan referentiekant (`restore_recyclable_refs.py:102`) komt als actieve, nooit-matchende referentie binnen.
- Harvest-lussen vangen de `ValueError` van de guard niet per crop.
- Bevinding 8 (guard gebruikt `settings.EMBEDDING_DIM`, model knipt hard op 512): ongewijzigd, laag, open.
- Bevinding 7 (pgvector geeft NaN bij nulvector) blijft ongemeten op ACC; de fix is hiertegen defensief (vooraf weigeren én NaN = geen match).

## Gate: **PASS** (20/20 criteria FULL; 0 gaten, P0/P1 100%)
