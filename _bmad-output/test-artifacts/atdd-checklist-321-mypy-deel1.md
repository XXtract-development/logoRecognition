---
stepsCompleted: ['step-01-preflight-and-context', 'step-02-generation-mode', 'step-03-test-strategy', 'step-04-generate-tests', 'step-04c-aggregate', 'step-05-validate-and-complete']
lastStep: 'step-05-validate-and-complete'
lastSaved: '2026-12-02'
inputDocuments: ['_bmad-output/plan-321-mypy-deel1.md', '_bmad/tea/config.yaml']
---

# ATDD: item 321 deel 1 (mypy)

- Stack: backend (Python ml-service), pytest/unittest. Modus: AI-generatie, sequentieel (opdracht: geen extra hulpagents).
- Tests niet als `skip` gemarkeerd: ze moeten aantoonbaar rood draaien.
- Kennisfragmenten niet geladen: een CI-configuratie plus typering kent geen factories, selectors of netwerk.

| Criterium | Test | Prioriteit | Rood voor de bouw |
|---|---|---|---|
| CI-opdracht lost de pakketwortel op | `.github/tests/test_ci_mypy.py::test_ci_command_resolves_the_package_root` | P0 | ja |
| mypy controleert alle bestanden, nul fouten in artwork.py en storage.py | `...::test_mypy_checks_all_files_and_cleaned_files_have_no_errors` | P0 | ja |
| Gedrag ongewijzigd | bestaande `apps/ml-service/tests/` (basis 965 passed, 14 skipped) | P0 | n.v.t. (karakterisering, groen) |
| API-contract ongewijzigd | OpenAPI-vergelijking voor/na (eenmalig, basis vastgelegd) | P1 | n.v.t. (groen) |
| Precies 42 fouten elders, `|| true` blijft | mypy-uitvoer + diff van ci-cd.yml (eenmalig) | P1 | n.v.t. |

## Rode runs

Commando: `python -m unittest discover -s .github/tests -p test_ci_mypy.py`

1. Op de basis, zonder mypy-installatie: 2 van 2 faalden (vlag ontbrak; mypy ontbrak, die tweede telt niet als bewijs).
2. Na alleen de CI-vlag, met mypy 1.8.0: 1 van 2 faalt, op `app/services/storage.py:56` en volgende. mypy-totaal toen: `Found 76 errors in 17 files (checked 49 source files)`.
