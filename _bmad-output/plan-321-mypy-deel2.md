---
title: 'Item 321 deel 2: mypy zonder fouten en zonder || true'
type: chore
ticket: ''
created: '2026-12-02'
status: built
baseline_revision: '02b1aa9'
route: oneshot
route_source: pinned
risk: medium
review: thorough
review_source: pinned
lenses_ran: [blind-hunter, edge-case-hunter, verification-gap, intent-alignment]
review_loop_iteration: 0
context: []
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** Na deel 1 (02b1aa9) staan er in CI nog 42 mypy-fouten in 15 bestanden van `apps/ml-service/app`, afgeschermd met `|| true` en een tijdelijke grens van 42.

**Approach:** Los de 42 fouten op zonder gedrag te veranderen, haal `|| true` en de grens weg zodat mypy zelf de job laat mislukken.

</frozen-after-approval>

## Tasks & Acceptance

- AC1. Given de CI-stap "Run type checking", when die draait, then is het commando een kale `mypy ...` zonder `||`, en een fout laat de stap mislukken.
- AC2. Given hetzelfde commando met `--platform linux`, then exit 0, alle .py-bestanden onder `app/` gecontroleerd, nul fouten.
- AC3. Given `.github/tests/test_ci_mypy.py`, then geen CLEAN_FILES en geen MAX_ERRORS meer.
- AC4. Given de bestaande tests, then dezelfde aantallen passed/skipped als de basis.
- AC5. Given de OpenAPI-beschrijving van de hele app, then byte-gelijk aan de basis.
- AC6. Een fout die een echte bug blijkt wordt gemeld; alleen hersteld als het gedrag al vastligt.

## Implementation Notes

Route-poort: (1) geen open intentievragen, (2) niets onomkeerbaars (typering en een CI-vlag), (3) voetafdruk ruim 15 bestanden maar alleen typering. Route oneshot, vastgezet door de opdracht van de coordinator ("korte route via bmad-build").

Valkuilen voor de bouwer:
- Geen `assert`, geen nieuwe runtime-controles, geen nieuwe foutafhandeling, geen andere defaults of verplichte velden. Alleen annotaties, `typing.cast`, equivalente herschrijvingen, of een gerichte `# type: ignore[code]` met reden. Nooit een kale `# type: ignore`, nooit mypy-configuratie versoepelen.
- Pydantic `Field(16, ...)` die mypy als verplicht ziet: `Field(default=16, ...)` is gelijkwaardig.
- Waar `None` nu een AttributeError/TypeError zou geven, blijft dat precies zo (cast, geen raise).
- `queue_harvest_declared` `for b in boxes`: boxes is altijd gezet als img niet None is; geen `or []`.
- FastAPI/pydantic-annotaties sturen runtime-gedrag: niet wijzigen als OpenAPI of validatie ervan verandert.

- Geen echte bug met zichtbaar effect gevonden (AC6). Een latente: zie de eerste regel van de review.

## Review Triage Log

Een gebundelde ronde (een Opus-agent, vier lenzen). Medium 0, low 11, false 1, niet-bevinding 2.

- low, patch: `connectedComponentsWithStats(mask, 8)` bond 8 aan `labels`, niet aan connectivity; ignore-reden was fout. Nu `connectivity=8`; uitvoer identiek gemeten (standaard is al 8). Latente fout zonder zichtbaar effect.
- low, patch: cast in symbols.py vervangen door `Field(default=0.75)`.
- low, patch: casts in flywheel vervangen door ware returntypes in services/outlier.py; twee ongebruikte ignores weg.
- false: `cv2.MSER.create()` als vervanger. mypy geeft dan een nieuwe fout (stub-type van detectRegions); ignore blijft.
- low, patch: ware annotaties in keurmerk_gate.py en `_model: Any` in nutriscore_a2.py in plaats van casts op elke gebruiksplek.
- low, patch: classification.py gebruikt `is not None` in plaats van cast op de alias `explicit`.
- low, patch: detection.py `cast(Any, ...)`; de elementen zijn dicts, geen Detection.
- low, afgewezen: `db_service.get_connection()` in de oogstscripts verandert gedrag; pool is op die paden gezet omdat connect() anders faalt.
- low, patch: test bewaakt nu ook continue-on-error op jobniveau en `if` op de stap.
- low, patch: dode `split('||')` in de test weg.
- low, defer: keurmerk-gate met scalaire coef zou buiten fail-open een IndexError geven (bestond al).
- low, defer: mypy controleert ongeannoteerde functies niet (geen check-untyped-defs).
- niet-bevinding: image_b64-cast gedekt door de validator.
- niet-bevinding: intent-lens vindt geen gedragswijziging.

## Verification

- `mypy app/ --ignore-missing-imports --explicit-package-bases --platform linux` (in apps/ml-service)
- `python -m unittest discover -s .github/tests -p test_ci_mypy.py`
- `pytest tests/` in apps/ml-service
- `black --check app/`, `isort --check-only app/`, `ruff check app/`
