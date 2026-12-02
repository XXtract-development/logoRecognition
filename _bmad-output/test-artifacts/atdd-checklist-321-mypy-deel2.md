---
stepsCompleted: ['step-01-preflight-and-context','step-02-generation-mode','step-03-test-strategy','step-04-generate-tests','step-04c-aggregate','step-05-validate-and-complete']
lastStep: 'step-05-validate-and-complete'
lastSaved: '2026-12-02'
inputDocuments: ['_bmad-output/plan-321-mypy-deel2.md', '.github/tests/test_ci_mypy.py']
---
# ATDD item 321 deel 2

Backend, AI-generatie, sequentieel. CI-contract in unittest (geen API/E2E, dus geen test.skip: de test moet rood draaien en daarna groen).

| AC | Dekking | Prio |
|----|---------|------|
| AC1 | test_ci_command_cannot_swallow_a_mypy_failure (+ geen continue-on-error) | P0 |
| AC2 | test_mypy_checks_all_files_and_passes | P0 |
| AC3 | de test zelf bevat geen CLEAN_FILES/MAX_ERRORS meer | P1 |
| AC4 | eenmalige vergelijking, basis 966 passed / 14 skipped op 02b1aa9 | P0 |
| AC5 | eenmalige vergelijking van app.openapi() (58012 bytes) | P0 |
| AC6 | review + melding | P1 |

## Rood
`python -m unittest discover -s .github/tests -p test_ci_mypy.py` -> Ran 3 tests, FAILED (failures=2): `|| true` aanwezig; mypy 1.8.0 "Found 42 errors in 15 files (checked 49 source files)".
