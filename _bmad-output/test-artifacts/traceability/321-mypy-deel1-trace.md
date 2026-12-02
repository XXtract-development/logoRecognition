---
stepsCompleted: ['step-01-load-context', 'step-02-discover-tests', 'step-03-map-criteria', 'step-04-analyze-gaps', 'step-05-gate-decision']
lastStep: 'step-05-gate-decision'
lastSaved: '2026-12-02'
---

# Traceability: item 321 deel 1 (mypy)

## Gate: PASS

P0 3/3, P1 2/2, totaal 5/5. Basis e7320206. Sequentieel uitgevoerd, zonder hulpagents.

| Criterium | Prio | Test | Niveau | Dekking |
|---|---|---|---|---|
| mypy in CI controleert alle 49 bestanden | P0 | `.github/tests/test_ci_mypy.py` (beide tests) | CI-contract | FULL |
| Nul fouten in artwork.py en storage.py | P0 | `test_mypy_checks_all_files_and_cleaned_files_have_no_errors` | CI-contract | FULL |
| Gedrag ongewijzigd | P0 | `apps/ml-service/tests/` (966 passed, 14 skipped; basis 965 + 1 nieuwe) | unit | FULL |
| Hooguit 42 fouten elders | P1 | zelfde test, `MAX_ERRORS = 42` (basis: 76, dus rood) | CI-contract | FULL |
| API-contract van de artwork-routes ongewijzigd | P1 | `tests/test_artwork_route_contract.py`; eenmalig ook OpenAPI byte-gelijk | API | FULL |

Niet als test: `|| true` blijft staan (zichtbaar in de diff; deel 2 haalt het weg). "Echte bug melden" is een werkafspraak; geen echte bug gevonden.

## Heuristieken

- Endpoints: geen nieuwe. Auth: niet geraakt.
- Foutpaden: storage zonder verbinding houdt dezelfde AttributeError doordat `cast` niets uitvoert; daar is geen aparte test voor.

## Volgorde, eerlijk

De twee P1-tests zijn tijdens de trace toegevoegd, na de bouw. De ratel is aantoonbaar rood op de basis (76 fouten); de routetest is een karakterisering en was daar niet rood.
