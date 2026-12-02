---
stepsCompleted: ['step-01-load-context','step-02-discover-tests','step-03-map-criteria','step-04-analyze-gaps','step-05-gate-decision']
lastStep: 'step-05-gate-decision'
lastSaved: '2026-12-02'
---
# Traceability item 321 deel 2

Bron: `_bmad-output/plan-321-mypy-deel2.md`. Sequentieel. Geen endpoints, auth of foutpaden nieuw.

| AC | Prio | Dekking | Bewijs |
|----|------|---------|--------|
| AC1 kale mypy-regel, blokkerend | P0 | FULL (contract) | `test_ci_mypy.py::test_ci_command_cannot_swallow_a_mypy_failure`; rood vooraf op `\|\| true` |
| AC2 exit 0, alle bestanden | P0 | FULL (contract) | `test_mypy_checks_all_files_and_passes`; rood vooraf (42 fouten), nu "no issues found in 49 source files" |
| AC3 geen CLEAN_FILES/MAX_ERRORS | P1 | FULL | namen komen niet meer voor in de test |
| AC4 bestaande tests gelijk | P0 | FULL (suite) | basis en na review: 966 passed, 14 skipped |
| AC5 OpenAPI byte-gelijk | P0 | FULL (eenmalige meting, geen blijvende test) | `app.openapi()` met `cmp` tegen basis 02b1aa9: gelijk |
| AC6 echte bug melden | P1 | FULL (review) | geen bug met effect; latente fout `connectedComponentsWithStats(mask, 8)` gemeld, uitvoer identiek gemeten |

Overig: `python -m unittest discover -s .github/tests` 47 OK; black, isort, ruff groen; `--warn-unused-ignores` schoon.

## Gate
P0 4/4 = 100%, P1 2/2 = 100%, totaal 6/6. **PASS**.

Beperking: AC5 en AC6 hebben geen herhaalbare test; het zijn eenmalige controles op deze wijziging.
