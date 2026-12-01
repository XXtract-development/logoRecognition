# SPEC: meetclient blijft door bij slaap van de Mac

- Route: spec (één script, één contract). Story key: `fix-meetclient-slaap`.
- Bron: `_bmad-output/implementation-artifacts/investigations/acc-logo-uitval-meetruns-20261130.md` (diagnose bevestigd: slaap 17:07-18:56, run 2 met 8 status-0-fouten, 4 weesscans op ACC). Die staat op de worktree `logo-prod-rollout`, niet in deze branch.
- Doel-bestanden: `scripts/nutriscore_measure.py`, `scripts/test_nutriscore_measure.py`.
- Buiten scope: de logoRecognition-dienst (`apps/api`, `apps/ml-service`). Geen wijziging aan API, schema of deploy.

## Requirements

Elke regel zegt wat moet kunnen en hoe je ziet dat het gehaald is. De tests draaien met nepclients en een nepklok; ACC wordt nooit aangeroepen.

- **R1. De Mac blijft wakker tijdens een meting.** Op macOS start het script een `caffeinate -i -s -w <pid>`-proces dat meeloopt met het script: het houdt het systeem wakker (`-s` alleen op netstroom) en stopt vanzelf als het script eindigt. Op andere platforms gebeurt niets. Gehaald als: `_start_wakker` roept op darwin `caffeinate -i -s -w <pid van dit script>` aan en op linux niets.
- **R2. Een slaap is geen fout.** Een slaap herken je aan een sprong van de wandklok die de monotone klok niet meemaakt: tussen twee polls loopt de wandklok meer dan 120 s verder dan de monotone klok. Dan houdt het script dezelfde scan aan (zelfde `scanId`), meldt de slaap op stderr, en de 300 s wachttijd loopt op de monotone klok, zodat een slaap daar niet op telt. Gehaald als: met een nepklok die de wandklok 3600 s laat springen zonder de monotone klok, komt er geen foutrecord, wordt dezelfde scan weer gepolld, en staat de slaap op stderr.
- **R3. Elke status 0 krijgt een soort.** `_http` geeft bij een fout zonder HTTP-antwoord `(0, {"soort": ...})`, met de naam van de uitzondering (bv. `TimeoutError`, `ConnectionResetError`, `JSONDecodeError`) of `URLError/<oorzaak>` (bv. `URLError/gaierror`). Die soort komt in het foutrecord van het etiket. Gehaald als: elk foutrecord met `status: 0` heeft een niet-lege `soort`, en de sleutel verschijnt nooit in soort of record.
- **R4. Een verloren antwoord geeft geen tweede scan.**
  - Het `scanId` wordt direct na een 202 bewaard in `<out>/_scans/<etiket>.json`.
  - Een run die een etiket met een bewaard `scanId` vindt, pollt die scan en stuurt niet opnieuw.
  - Een POST wordt alleen herhaald als de server hem expliciet afwees (429, 503) of als de verbinding nooit tot stand kwam (`ConnectionRefusedError`, `URLError/ConnectionRefusedError`, `URLError/gaierror`). Bij elk ander antwoord-loos geval (time-out, verbroken verbinding, 502, 504, JSON-fout op een 2xx) wordt niet opnieuw gestuurd; het etiket krijgt een foutrecord met soort.
  - Het `scanId`-bestand wordt gewist zodra de scan terminaal is: `done` met bruikbaar resultaat (het antwoord staat dan in `<out>/<etiket>.json`), `failed`, `superseded`, `done` zonder bruikbare uitslag, of 404/410 (de server kent de scan niet meer). Een scan die nog loopt, of die door een time-out, een 5xx of een retry-status nog niet klaar is, blijft bewaard: de scan kan er nog zijn, en een nieuwe POST zou een tweede scan geven.
  - Gehaald als: een nepserver die het antwoord op de POST laat wegvallen (time-out) geeft precies één POST; een bewaard `scanId` wordt gepolld zonder POST; een terminale scan wordt vergeten zodat een volgende run opnieuw stuurt.
- **R5. Afgeronde scans die nooit zijn opgehaald, worden opgehaald.** Na de laatste worker haalt het script voor elk etiket zonder antwoord dat nog een bewaard `scanId` heeft, de scan één keer op (zonder te wachten). Is die `done` met bruikbaar resultaat, dan komt het antwoord in de teruggegeven uitslag, wordt het opgeslagen en het `scanId`-bestand gewist. Niet-klare scans blijven bewaard voor de volgende run. Wordt de run door een geweigerde sleutel gestopt, dan wordt er niet meer opgehaald. Geeft een ophaalpoging een status 0 (geen verbinding), dan stopt het ophalen; de rest zou elk de volle time-out duren.
  - Gehaald als: een scan die eerst loopt en daarna klaar is, en waarvan de wachttijd op 0 staat, komt in de uitslag en het `scanId`-bestand is weg.

## Constraints

- Geen wijziging aan de API. Er is geen idempotentiesleutel en geen opzoeking op beeld; het `scanId` is het enige houvast (`apps/api/src/api/v1/logo-scans.ts`; `apps/api/src/services/pipeline/logo-scan-flow.ts` ~l.204: `productId`-dedupe hergebruikt alleen een scan die al `done` is en vereist de database).
- De sleutel verschijnt nooit in stdout, stderr, foutbestanden of de `_scans`-bestanden (bestaande test blijft gelden).
- Een schrijfactie naar schijf is atomair (bestaande `_atomic`).
- Geen nieuwe pakketten; alleen de standaardbibliotheek.
- Lint: bestaande code haalt `black --check` en `ruff check` al niet op `origin/acc` (pre-existing: meer dan 1000 regels black-verschil en een E741 in `score()`). Dit blijft buiten scope; de nieuwe regels volgen de stijl van het bestand. CI draait op `scripts/` alleen pytest (`python -m pytest scripts/test_nutriscore_measure.py -q`).

## Boundaries

- Uit: de dienst zelf (ook `write EPIPE` en `budget_exhausted` op ACC).
- Uit: een server-side idempotentiesleutel of een opzoek-endpoint. Dat vraagt een wijziging aan de dienst.
- Uit: lid-dicht slapen op batterij. `caffeinate -s` werkt alleen op netstroom en de dichte klep op batterij valt er niet onder; de operator houdt de klep open of de lader aan (staat in de docstring).
- Uit: het opruimen van de vier weesscans uit run 2 op ACC (`fce18f22` x2, `ed008238`, `4cf94e7c`). Het script kent ze niet; ze zijn alleen zichtbaar in de diagnose.
- Uit: `versions.md`. Dit is een meetscript voor ontwikkelaars, geen eindgebruikerswijziging.

## Assumptions

- Assumption (te verifiëren met `pmset sleepnow` op de Mac): de wandklok (`time.time`) loopt door tijdens slaap, en de monotone klok (`time.monotonic`) loopt niet door. De diagnose meet het eerste in de logs; het tweede is de aanname waarop R2 steunt. Als `time.monotonic` wel doorloopt, dan telt een slaap wel mee in de wachttijd, en eindigt die wachttijd eerder dan gewenst. R2 blijft dan gelden voor het herkennen van de slaap, maar de deadline is minder streng.
- Assumption: een POST die zonder antwoord eindigt, heeft soms al een scan aangemaakt; daarom wordt er niet opnieuw gestuurd (R4).
- Assumption: een 503 (BUSY, admission) betekent dat de scan niet is aangemaakt. Het 3 s-deadline van de admission kan echter na het aanmaken vallen; in dat geval kan er een zeldzame dubbele scan ontstaan. Dit is niet te voorkomen zonder dienstwijziging.

## Open questions

- Open question (a): een POST waarvan het antwoord verloren gaat, levert een scan op die de client nooit kent. Zonder server-wijziging is die niet op te halen en blijft het etiket zonder antwoord. Opties: (1) accepteren, met het gevolg enkele extra etiketten zonder antwoord per slaap-incident; (2) een server-idempotentiesleutel als aparte story (buiten deze scope); (3) een POST zonder `rescan` (productId-dedupe) gebruiken, wat een bestaande done-scan hergebruikt maar de huidige beeldstatus op ACC kan wijzigen. Gekozen in deze story: (1), gemeld aan de orchestrator.
- Open question (b): de vier weesscans uit run 2 op ACC. Zaaien of buiten scope laten. Gekozen: buiten scope.
- Open question (c): een scan die blijvend `running` blijft (een gecrasht werkproces) blokkeert zijn etiket: elke run pollt hem tot de deadline en stuurt niet opnieuw, tot de server hem na verloop van tijd als 404 teruggeeft. Het script meldt dat niet apart. Opties: (1) accepteren; (2) per scan bijhouden hoe vaak hij al gezien is en na N runs vergeten. Gekozen: (1), gemeld.
- Open question (d): na een slaap is het netwerk soms nog niet terug. Een POST faalt dan met `URLError/OSError` (netwerk onbereikbaar) voordat er iets is verstuurd. Die soort staat niet op de herhaallijst, dus dat etiket krijgt een foutrecord in plaats van een herhaling. Veilig, maar het kost etiketten juist in het geval dat deze story dekt. Opties: (1) accepteren; (2) `URLError/OSError` met errno ENETUNREACH/EHOSTUNREACH toevoegen aan de herhaallijst. Gekozen: (1), gemeld aan de orchestrator.

## Done when

1. Eén rode testrun vóór de wijziging, opgeslagen onder `_bmad-output/test-artifacts/atdd/meetclient-slaap-red-run.txt`: de tests voor R1, R2, R3, R4 en R5 falen tegen de oude code. Twee guards (verbinding geweigerd wordt opnieuw gestuurd; een mislukte scan wordt vergeten) slagen ook op de oude code en zijn bedoeld als vangnet.
2. Na de wijziging: `python -m pytest scripts/test_nutriscore_measure.py -q` groen; alle 38 bestaande tests blijven groen.
3. Lint: de nieuwe regels zijn black- en ruff-schoon; het pre-existing verschil blijft gemeld, niet opgelost.
4. De trace (bmad-tea-trace) geeft PASS, met per R1-R5 een verwijzing naar een test.
