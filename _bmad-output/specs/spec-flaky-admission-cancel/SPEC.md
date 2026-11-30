---
id: SPEC-flaky-admission-cancel
companions: []
sources: []
---

> **Canonical contract.** This SPEC is the complete contract for the repair. Evidence is in `.memlog.md`.

# Flaky test: admissie gecontroleerd voordat het geannuleerde werk klaar was

## Why

Pijn. `test_actual_work_holds_admission_after_caller_cancellation` in `apps/ml-service/tests/test_artwork_strict_runtime.py` faalt af en toe in CI. CI-run 46422927215 (commit 7aac445) faalde op `assert not route._STRICT_TASKS` (regel 224); een rerun slaagt.

VERIFIED: de test en `app/api/artwork.py` zijn identiek tussen 7aac445 (CI) en fa10bc6 (lokaal), dus de code is niet veranderd tussen de falende run en de lokale meting.

VERIFIED: de test wacht op de tweede aanvraag en daarna één event-loop-tik. De eerste aanvraag is HTTP-geannuleerd maar haar werk blijft admitted tot het klaar is (`strict_runtime_endpoint`, artwork.py regel 98 en de `completed`-callback). In de CI-log loopt die taak nog op regel 98 (`await function`) op het moment van de assert.

INFERENCE: de CI-fout ontstaat wanneer het werk van de geannuleerde aanvraag pas na dat van de tweede klaar is. Dat is de volgorde waarin de model-threads wakker worden. De geforceerde-volgorde-test (CAP-5) toetst dit.

VERIFIED: lokaal faalt de test 0 van 50 keer op de huidige code.

## Capabilities

- **CAP-1: admissie-assert na het werk**
  - **intent:** De test controleert de admissiestatus pas nadat al het werk dat hij startte klaar is, en wacht daarop expliciet.
  - **success:** De wachtconditie is het klaar zijn van de admitted taken, met een failure-deadline van 5 s (een hang is een falende test). Geen vaste sleep als synchronisatiepunt. Een hang in de runtime zelf is een runtimebug en gaat terug naar de orchestrator.
- **CAP-2: geforceerde volgorde**
  - **intent:** Een test die deterministisch afdwingt dat het werk van de geannuleerde eerste aanvraag na dat van de tweede klaar is.
  - **success:** De eerste aanvraag wordt eerst gestart en het model ingelaten (`entered == 1`) voordat de tweede wordt verstuurd; daarmee is vaststaand welk werk van de eerste is. De tellers voor het model staan achter een lock. De werk-van-de-eerste-thread krijgt een eigen release-event dat pas na het antwoord van de tweede wordt gezet.
- **CAP-3: geen openstaande taak na de test**
  - **intent:** Na de test staat er geen admitted taak meer open, zodat een achtergebleven coroutine niet later in een andere test wordt gesloten.
  - **success:** Een `try/finally` zet het release-event en wacht op de admitted taken, ook als een assert faalt (zoals de sibling-test regel 412-417). Na de test is `route._STRICT_TASKS` leeg. Geen `PytestUnraisableExceptionWarning` in de run-output.
- **CAP-4: runtimegedrag ongewijzigd**
  - **intent:** Het gedrag van de admissiegrens blijft zoals het is.
  - **success:** Met het geannuleerde werk plus één andere admitted taak (`len == 2`) geeft een nieuwe strict-aanvraag 503 "Recognition capacity busy". Met alleen het geannuleerde werk over (`len == 1`) wordt een nieuwe strict-aanvraag toegelaten. Nadat alles klaar is (`len == 0`) geeft een nieuwe strict-aanvraag 200 met `t3777_code == "UNKNOWN"`.
- **CAP-5: rode reproductie**
  - **intent:** Bewijs dat de geforceerde-volgorde-test de bug reproduceert vóór de fix.
  - **success:** Met de geforceerde volgorde en de huidige wachtstap (`await second; await asyncio.sleep(0); assert not route._STRICT_TASKS`) faalt de test op de admissie-assert. Dezelfde volgorde met de nieuwe wachtstap slaagt. De rode run staat in `_bmad-output/test-artifacts/`.

## Constraints

- Alleen testcode wijzigt. `apps/ml-service/app/` blijft ongewijzigd.
- Geen retry, skip, xfail of langere timeouts. De bestaande waarden blijven gelijk: het budget van 1000 ms in `payload()`, `release.wait(2)` in de test.
- Alle andere tests in het bestand blijven ongewijzigd.

## Non-goals

- Het `reset(token)`-pad in `run()` opruimen of de ContextVar anders vastleggen.
- De andere drie 30-11-CI-fouten onderzoeken (zie Assumptions).

## Success signal

- Rood: de geforceerde-volgorde-test faalt op de admissie-assert met de huidige wachtstap (CAP-5).
- Groen: dezelfde test slaagt met de nieuwe wachtstap, 50 keer in één proces zonder fout en zonder `PytestUnraisableExceptionWarning`.
- Regressie (geen bewijs van de race, die lokaal al 0/50 was): de originele test blijft 50 keer groen.
- CI: `gh pr checks` groen op de PR naar `acc`.

## Assumptions

- Alleen CI-run 46422927215 toont deze test. De andere drie 30-11-fouten (46415505776, 46411641679, 46410926680) hebben in hun gefaalde stap geen testfout in de log gevonden; ze zijn niet verder onderzocht.
- Productie raakt het `reset(token)`-pad niet. Dat pad vereist een achtergebleven admitted coroutine die later door de garbage collector wordt gesloten (artwork.py regel 98 GeneratorExit, regel 108 reset). Niet onderzocht in productie.

## Open Questions

- Geen productvragen. Het open punt over de andere drie CI-fouten gaat terug naar de orchestrator.
