---
title: 'Item 321 deel 1: mypy controleert echt, artwork.py en storage.py schoon'
type: chore
ticket: ''
created: '2026-12-02'
status: built
baseline_revision: 'e7320206e9eadfae138978bd997e0fb1cf8e12e1'
route: oneshot
route_source: pinned
risk: medium
review: quick
review_source: pinned
lenses_ran: [quick]
review_loop_iteration: 0
context: []
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** In CI mypy controleert niets: het stopt op "Source file found twice" (core.logging / app.core.logging). Daarachter zitten 76 fouten in 17 van 49 bestanden.

**Approach:** Los in `.github/workflows/ci-cd.yml` het pakketprobleem op en los de 34 mypy-fouten in `apps/ml-service/app/api/artwork.py` (22) en `apps/ml-service/app/services/storage.py` (12) op zonder gedrag te veranderen. `|| true` blijft tot deel 2 (overige 42).

</frozen-after-approval>

## Tasks & Acceptance

- Given de CI-stap "Run type checking", when mypy draait, then hij meldt "checked 49 source files" en stopt niet fataal.
- Given dezelfde run, then nul fouten in artwork.py en storage.py en precies 42 in de overige bestanden; `|| true` staat er nog.
- Given de bestaande tests, then 965 passed, 14 skipped, gelijk aan de basis.
- Given de OpenAPI-beschrijving van de artwork-routes, then byte-gelijk aan de basis.
- Een fout die een echte bug blijkt wordt gemeld; alleen hersteld als het gedrag al vastligt.

## Implementation Notes

Route-poort: (1) geen open intentievragen, (2) niets onomkeerbaars (alleen typering en een CI-vlag), (3) voetafdruk 3 bestanden + 1 test. Route oneshot, door de opdracht van de coordinator ("korte route").

Valkuilen voor de bouwer:
- `http_request: Request = None` NIET naar `Optional[Request]`: FastAPI herkent dan de Request niet meer. Gebruik `# type: ignore[assignment]`.
- Geen `assert`, geen nieuwe runtime-controles, geen nieuwe foutafhandeling. Alleen annotaties, `typing.cast`, en equivalente herschrijvingen.
- storage.py: `client is None` na mislukte connect moet dezelfde AttributeError blijven geven (cast, geen raise).

Bewust gevolg: `.github/tests/test_ci_mypy.py` draait in de bestaande, blokkerende CI-stap "Run CI environment contracts". Een nieuwe mypy-fout in artwork.py of storage.py breekt CI dus al, ook al houdt "Run type checking" tot deel 2 `|| true`. De test leunt op de volledige ml-service-installatie in dezelfde job.

Geen echte bugs gevonden tussen de 34 fouten (bouwer en reviewer onafhankelijk).

## Review Triage Log

Een ronde (quick, Opus). Tellingen: medium 0, low 4, false 0, niet-bevinding 1.

- low, patch: test accepteerde elk aantal gecontroleerde bestanden. Nu gelijk aan het aantal .py-bestanden onder app/.
- low, afgewezen: "precies 42 elders" heeft geen blijvende test. Eenmalig criterium; deel 2 brengt het op nul en haalt `|| true` weg.
- low, patch: de blokkerende werking van de nieuwe test stond niet in het plan. Toegevoegd aan Implementation Notes.
- low, patch: cast in `_load_reference_templates` gold ook op het niet-strikte pad. Verplaatst naar de strikte tak.
- low, afgewezen: .gitignore, .agents/ en skills-lock.json in de werkmap. Niet van deze wijziging, worden niet gecommit.
- niet-bevinding: reviewer bevestigt dat de casts geen echte bug verbergen. Hier vastgelegd.

## Verification

- `mypy app/ --ignore-missing-imports --explicit-package-bases --platform linux` (in apps/ml-service)
- `python -m unittest discover -s .github/tests -p test_ci_mypy.py`
- `pytest tests/` in apps/ml-service
- `black --check app/`, `isort --check-only app/`, `ruff check app/`
