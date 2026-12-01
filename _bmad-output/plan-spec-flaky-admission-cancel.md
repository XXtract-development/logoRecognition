---
title: 'Flaky test: admissie gecontroleerd voordat het geannuleerde werk klaar was'
type: bugfix
ticket: 'spec-flaky-admission-cancel'
created: '2026-11-30'
status: built
baseline_revision: 'fa10bc687e33e0740e5a52d9512fe95f522067bb'
route: 'oneshot'
route_source: 'auto'
risk: 'low'
review: 'quick'
review_source: 'pinned'
lenses_ran: ['quick']
review_loop_iteration: 0
context: ['_bmad-output/specs/spec-flaky-admission-cancel/SPEC.md']
---

## Intent

Maak de test `test_actual_work_holds_admission_after_caller_cancellation` deterministisch door de admissie-assert pas te doen nadat het werk van alle admitted taken klaar is (wachten met deadline 5 s, geen sleep). Voeg de geforceerde-volgorde-test toe (rode reproductie, CAP-5). Alleen testcode; `app/` ongewijzigd; geen retry, skip, xfail of langere timeouts.

Success signal: de geforceerde-volgorde-test slaagt 50x in een proces zonder fout en zonder PytestUnraisableExceptionWarning; de originele test blijft 50x groen.

## Route gate

- Intent gaps: geen. De SPEC is het volledige contract; de andere drie CI-fouten zijn buiten scope.
- Irreversibles: geen. Alleen een bestand in de worktree; geen commit, push of merge in deze stap.
- Footprint: één testbestand, naar schatting minder dan 60 regels gewijzigd.
- Route: oneshot.

## Code Map

- `apps/ml-service/tests/test_artwork_strict_runtime.py`: de originele test (rond regel 186) en de rode geforceerde-volgorde-test (rond regel 236). Alleen deze twee tests en een nieuw helper-functie erboven.
- `apps/ml-service/app/api/artwork.py`: `_STRICT_TASKS` (regel 46), admissie-check (regel 88), `run()` met `reset(token)` (regel 108). Niet wijzigen.
- Helper: `_drain_admitted(route)` wacht met `asyncio.wait` op een snapshot van `route._STRICT_TASKS` met timeout 5 s en faalt bij een overschrijding.

## Design Notes

- De originele test: `await sleep(0)` vervangen door `await _drain_admitted(route)`. Het 503-, len==2-assert en `release.wait(2)` blijven gelijk.
- Geforceerde-volgorde-test: na `release_second` en `await second` asserten `len == 1` (alleen het geannuleerde werk is admitted, CAP-4) en een derde aanvraag die 200 geeft (toegelaten, CAP-4). Daarna `release_first` zetten en de admitted taken drainen. De `finally` zet beide events en drainet opnieuw, zodat niets openstaat bij een falende assert (CAP-3).
- Geen nieuwe abstracties buiten de ene helper.

## Verification

- `cd apps/ml-service && $P/venv311/bin/python -m pytest tests/test_artwork_strict_runtime.py -q` (gerichte tests, zelfde bestand)
- Lint zoals CI: `ruff check`, `black --check`, `isort --check-only` op het gewijzigde bestand.

## Implementation Notes

- Helper _drain_admitted toegevoegd; originele test en geforceerde-volgorde-test wachten op de admitted taken i.p.v. sleep(0).
- Geforceerde-volgorde-test: len==1 + nieuwe aanvraag 200 (CAP-4), 200 UNKNOWN na drain, try/finally met cancel + gather + drain.
- Black: pre-existing regels (visual_*) niet aangeraakt; CI lint draait black alleen op app/.
- Gerichte run 23 passed; 50x per test 0 failures, 0 Unraisable (voor en na review).

## Review Triage Log

- quick (Opus, context-free): 7 bevindingen, 2 verworpen.
  - APPLIED lock op teller in originele test: entered-teller onbeveiligd (deterministisch maken).
  - APPLIED originele test: cleanup finally (release, cancel, gather, drain).
  - APPLIED geforceerde test: second=None vooraf, finally annuleert en gathert request-taken.
  - APPLIED CAP-4 derde check: 200 UNKNOWN na drain.
  - APPLIED regels > 88 tekens (comment) ingekort.
  - APPLIED poll-loops 400 -> 100 (gelijk aan sibling; geen langere timeout).
  - REJECTED cleanup-timeout maskeert originele fout: een hang is een runtimebug (CAP-1).
  - REJECTED release_first.wait(5) als te korte bound: faalgrens, de tijd tussen de events is milliseconden; geen bewijs van probleem.
  - Trace: PASS (story-spec-flaky-admission-cancel), _bmad-output/test-artifacts/trace/gate-decision-story-spec-flaky-admission-cancel.json.
