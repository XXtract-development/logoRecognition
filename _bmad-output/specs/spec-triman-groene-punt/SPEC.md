---
id: SPEC-triman-groene-punt
companions:
  - keten.md
  - ../spec-logo-scan-k4aa/SPEC.md
  - ../spec-nutriscore-k4aa-letterlezer/SPEC.md
sources:
  - ../../implementation-artifacts/investigations/keurmerken-acc-vs-productie-20261130.md
---

> **Canonical contract.** Basis: SPEC-logo-scan-k4aa en SPEC-nutriscore-k4aa-letterlezer. Deze spec voegt Triman toe aan de route, maakt Triman en Groene Punt bruikbaar als ze de eis halen, en zet één poort in de keten voor alle keurmerken die in het productveld voor keurmerken komen. De rest van de route en de Nutri-Score-keten blijven ongewijzigd. Codeverwijzingen en meetgegevens staan in `keten.md`.

# Triman en Groene Punt: herkennen en vastleggen in de productdata

## Why

Friso wil Triman en Groene Punt op productie in gebruik hebben (besluit 30-11-2026). Beide staan al in de voorbeeldbibliotheek van productie, met embeddings, maar er komt niets bruikbaars uit:

- **Triman wordt nooit gemeld:** 0/53 gevonden. De letterlezer-route die op productie aan staat, kent de code niet.
- **Groene Punt wordt in 30–33 van de 45 gevallen gemeld, maar 12–13 meldingen zijn fout,** en elke melding is twijfelachtig. Van de 13 foute meldingen in de run van 25-11 staan er 10 op etiketten met Triman: de route leest Triman als Groene Punt.
- **Wat de keten zou schrijven** (zekerheid ≥ 0,9) is 21–25 van de 45 Groene Punten, met 0–1 fout. Het aantal fouten haalt de eis dus al, het aantal gevonden niet.

Vóór deze spec schreef de keten een herkend keurmerk zonder controle naar de productdata, ook de zeven die toen als bruikbaar golden (Weidemelk, MSC, Rainforest Alliance, FSC Mix, Beter Leven 1 ster, V-label, Vegan Society):

- n8n laat via de logoroute geen keurmerken door (alleen Nutri-Score) en geeft geen twijfel mee. De zeven komen waarschijnlijk via het geneste pad uit de tekstuitlezing binnen (aanname, vast te stellen bij CAP-7).
- De AI-service heeft voor dit veld geen poort.
- SyncTradeItemXml vindt het bestaande element niet en voegt daardoor dubbelen toe.

De eis van Friso is per keurmerk minstens 80% gevonden en hoogstens 10% fout. Beide worden gemeten op de 352 bevestigde etiketten, op wat de keten werkelijk schrijft.

## Capabilities

- **CAP-1** — Triman herkenbaar op de letterlezer-route
  - **intent:** De route kan Triman melden en houdt Triman en Groene Punt uit elkaar.
  - **success:** Toetsen bewijzen het volgende:
    - TRIMAN staat in de codelijst en in het antwoordschema.
    - TRIMAN heeft een eigen omschrijving.
    - TRIMAN heeft een eigen vak op het referentieblad (het lege vak, rij 4, kolom 4). De bron van dat beeld is vastgelegd, en een test toont dat de hash ervan niet voorkomt onder de 352 toetsetiketten.
    - De omschrijving van GREEN_DOT noemt het verschil met Triman.
    - Een nagebootst modelantwoord met TRIMAN haalt de SigLIP-bevestiging met vaste embeddings.

    De hashes van INSTRUCTIE/DEEL, SCHEMA en het blad en `len(TOP15)` krijgen nieuwe vastgepinde waarden, met commentaar `SPEC-triman-groene-punt`. Alle andere bestaande pins blijven ongewijzigd groen, ook die van Nutri-Score.
- **CAP-2** — Meting op ACC
  - **intent:** Het effect wordt eerlijk gemeten op alle 352 bevestigde etiketten, inclusief het effect op Nutri-Score.
  - **success:** Een rapport met per keurmerk twee maten, elk met teller en noemer:
    - **gemeld door de route;**
    - **geschreven door de keten:** zekerheid ≥ 0,9 en niet twijfelachtig. De eis van CAP-3 wordt op deze maat beoordeeld.

    Verder geldt voor het rapport:
    - De noemer is altijd alle 352 etiketten; een etiket zonder antwoord telt als niet gevonden.
    - Er zijn twee volledige runs, en die moeten beide de eis halen.
    - Er staat een tabel per code tegenover run 25-11 in.
    - De Nutri-Score-lettermaat uit SPEC-nutriscore-k4aa-letterlezer wordt meegemeten; een daling onder die baseline blokkeert de uitrol.
    - Een code die de eis haalde en daaronder zakt, blokkeert ook de uitrol.

    Ruwe antwoorden komen in `~/logo-meetset-20261018/triman-groene-punt-<datum>/`.
- **CAP-3** — Bruikbaar alleen als de eis gehaald is
  - **intent:** Een keurmerk komt zonder twijfelvlag uit de route alleen als het de eis haalt.
  - **success:** TRIMAN en GREEN_DOT staan alleen in `BRUIKBAAR` als het CAP-2-rapport voor dat keurmerk in beide runs ≥ 80% gevonden en ≤ 10% fout toont, op de maat "geschreven door de keten". De commit verwijst naar het rapport en de pin-test is bijgewerkt. Haalt een keurmerk de eis niet, dan blijft het twijfelachtig en schrijft de keten het niet.
- **CAP-4** — Keurmerken en twijfel gaan door n8n
  - **intent:** n8n geeft herkende keurmerken door aan de AI-service, per waarde met de twijfel van de logodienst; n8n filtert niet, de AI-poort beslist (besluit Friso 30-11).
  - **success:** Het twijfelsignaal is `bewijs.redenen` met `twijfelachtig`, want `uitkomststand` is op deze route altijd `voorstel`. Toetsen laten zien:
    - De subflow (`Blok teruggeven`) geeft naast `NUTRISCORE_*` ook items door waarvan de GS1-vertaling `packagingMarkedLabelAccreditationCode` vult (beoordeeld na het regelfilter), met dezelfde filters als Nutri-Score (niet afgewezen, zekerheid 0 t/m 1, GS1-lijst). Per keurmerk-item komt alleen `bewijs: {redenen: [...]}` erbij; andere soorten niet.
    - Elke `_shadow`-regel voor `packagingMarkedLabelAccreditationCode` draagt `twijfel: true|false`. `false` alleen als elk item met die waarde een redenenlijst heeft zonder `twijfelachtig`; ontbreekt die bij één item, dan `true`.
    - Nutri-Score blijft gelijk: alle bestaande Nutri-Score-fixtures geven onder `deepStrictEqual` dezelfde uitvoer, en in een gemengde fixture zijn de Nutri-Score-velden en -schaduwregels gelijk aan die van de run met alleen Nutri-Score. `itemCount` en `route` tellen alle doorgegeven items.
    - De jsCode van `Logo-herkenning toevoegen` is gelijk in alle drie de kopieën: `workflows/acc/ocr-product-data-extractor-upgrade.json`, `workflows/ocr-product-data-extractor-upgrade.json` en `workflows/acc/ocr-ai-controle-flow.json` (opnieuw gegenereerd met `scripts/build-controle-flow.js`).
    - De verboden-sleuteltoets staat `bewijs` alleen toe in de vorm `{redenen: [...]}`. Schaduwregels voor keurmerken hebben zeven eigenschappen plus `twijfel`.
    - Nieuwe fixtures: alleen keurmerk, gemengd, dezelfde waarde uit twee items waarvan één twijfelachtig, en een item zonder `bewijs`.
    - n8n gaat pas naar ACC als de aanpassing van CAP-5 (schakelaar uit laat logo-codes vallen) op `acc` staat. Afwijking 30-11: n8n stond 18:36Z op ACC, aiService 18:53Z; in dat venster liep de logo-subflow 0 keer.
    - **CAP-4b:** `twijfel` is ook `true` als een item met die waarde `classificatie_onvolledig`, `tegenstrijdig` of `onder_drempel` draagt. `route_k4aa_niet_gevalideerd`, `tabelstand_voorstel`, `versie_wijkt_af` en `ghs_plafond` tellen niet: `versie_wijkt_af` staat in run 2 op elk item. Toets per reden, in alle drie de kopieën.
- **CAP-5** — Poort in de AI-service voor alle keurmerken
  - **intent:** De AI-service laat een keurmerkcode uit de logoherkenning alleen door als die toegestaan, zeker en niet twijfelachtig is, en alleen als de schakelaar aan staat. Dit geldt voor alle keurmerken in dit veld (besluit Friso 30-11).
  - **success:** Toetsen naar het patroon van `nutriScore.js`, met een beslissing per waarde:
    - **Toegestane codes:** `BRUIKBAAR` van de route (na CAP-9: `WEIDEMELK`, `MARINE_STEWARDSHIP_COUNCIL_LABEL`, `RAINFOREST_ALLIANCE_PEOPLE_NATURE`, `FOREST_STEWARDSHIP_COUNCIL_MIX`, `BETER_LEVEN_1_STER`), plus GREEN_DOT en TRIMAN zodra die de eis halen. Zie CAP-9 voor hoe beide lijsten gelijk blijven.
    - **Per code:** de code is toegestaan, heeft zekerheid ≥ 0,9 en is niet twijfelachtig. Een code die afvalt, verdwijnt met een logcode (onder drempel, niet toegestaan of twijfel); de andere codes gaan door. Kan een toegestane code niet geschreven worden omdat `packagingMarking` een lijst of tekst is, dan valt hij weg met `ACCREDITATION_MODULE_SHAPE`, getoetst.
    - **Schakelaar `ACCREDITATION_FROM_LOGO_ENABLED`** staat standaard uit. Uit betekent: logo-codes in het platte veld vallen weg met `ACCREDITATION_SWITCH_OFF`; het geneste pad werkt als vóór deze spec (`test/accreditationLogoBaseline.test.js`).
    - **Het platte veld** `packagingMarkedLabelAccreditationCode` gaat nooit via de algemene vertaling, ook niet met de schakelaar uit. Aan: alleen via de poort.
    - **Het geneste pad** `fields.packagingMarkingModule` (keurmerken die de AI uit de tekst haalt) gaat ook met de schakelaar aan door zoals nu, zonder poort (besluit Friso 30-11). Met de schakelaar aan: de geneste codes ongewijzigd plus de toegestane logo-codes, zonder dubbelen.
- **CAP-6** — Juist schrijven in de XML
  - **intent:** SyncTradeItemXml zet een keurmerkcode uit de AI-run op de GS1-plek, zonder dubbelen en zonder bestaande keurmerken weg te halen. Een mens kan keurmerken wel blijven verwijderen.
  - **success:** Unittests met XSD-controle:
    - Bij `requestType 'ai'`:
      - Bestaand [BETER_LEVEN_1_STER] plus AI [GREEN_DOT] geeft beide codes.
      - Bestaand [GREEN_DOT] plus AI [GREEN_DOT] geeft één keer GREEN_DOT.
      - AI [GREEN_DOT, GREEN_DOT] geeft één keer GREEN_DOT.
    - Bij `frontend` en andere typen vervangt de lijst de bestaande codes, zoals bedoeld.
    - Een bestaand `packagingMarking` met latere elementen, zoals `packagingMarkedLanguageCode`, `packagingMarkedRecyclableScheme`, `packagingDate` en `avpList`, krijgt de code op de XSD-plek ervoor.
    - Een product zonder module krijgt de module op de XSD-plek.
    - Het element wordt gevonden met de juiste naam (`packagingMarkingModule`).
    - De uitkomst is XSD-geldig.
- **CAP-7** — Bewijs op ACC
  - **intent:** De hele keten werkt op ACC voor één bestaand product.
  - **success:** Voor één ACC-product, met de schakelaar aan op ACC:
    - Na een klik in het AI-paneel staat een zeker herkende code één keer in de XML. Dat is één van de toegestane codes van CAP-9 (bij voorkeur Weidemelk, de enige met genoeg etiketten in de meetset). Het product is zo gekozen dat het opgeslagen geneste `fields.packagingMarkingModule` die code niet bevat (Mongo-query op `_id` erbij), zodat alleen de logoroute hem kan schrijven.
    - Een twijfelachtige Groene Punt komt niet in de XML.
    - `aiServiceAiData.processStatus` voor dat `tradeitemId` is `processed`.
    - Een tweede klik geeft geen dubbele, en een log of `aiServiceLogs` toont dat die tweede klik SyncTradeItemXml echt bereikte.
    - Voor één product met een keurmerk uit de tekst: het geneste `fields.packagingMarkingModule` in de opgeslagen AI-uitvoer bevat die code vóór en na het aanzetten gelijk (query erbij).

    De SQL- en Mongo-query (gericht op `_id`) staan erbij. Dit schrijft op ACC, dus eerst een manifest en akkoord.
- **CAP-8** — Uitrolplan productie
  - **intent:** Productie krijgt de wijziging stap voor stap, in een veilige volgorde, en elke stap is terug te draaien.
  - **success:** Een genummerd manifest in deze volgorde:
    1. aiService: poort met de schakelaar uit.
    2. SyncTradeItemXml.
    3. logoRecognition: nieuwe `RELEASE_SHA` en digests in `check-production-config.py` en `docker-compose.prod.yml` (met CAP-9).
    4. n8n-productie: eerst de subflow `logo-recognition` (bestaat op productie nog niet; met een productiesleutel en id), dan de workflow `workflows/ocr-product-data-extractor-upgrade.json`, dan de n8n-schakelaar `logoRecognitionEnabled.prod`. Elk met terugdraaien: de test die productie uit pint (`tests/logoherkenning-contract.test.js:608`), de regel geen productie-subflow (`spec-logoherkenning-in-hoofdflow` r.49) en `prodPending` (`scripts/deploy.js:157`). Deze stap zet ook Nutri-Score uit het logo op productie in gang, bewust (besluit Friso 30-11); de stand van `NUTRISCORE_FROM_LOGO_ENABLED` op productie wordt vooraf gemeten en in het manifest genoemd.
    5. Schakelaar aan, na apart akkoord van Friso. Daarvoor moeten CAP-2 en CAP-7 gehaald zijn en CAP-6 en CAP-9 op productie staan.

    Per stap staat erin wat, waar, letterlijk wat en hoe terug te draaien, en de productieversie die vooraf gemeten is. Elke stap wordt na akkoord uitgevoerd en daarna teruggelezen. Na het aanzetten volgt een controle op één productieproduct (code één keer in de XML) en tellen we 24 uur lang de logcodes.
- **CAP-9** — Vegan-logo's niet toegestaan
  - **intent:** De keten schrijft geen vegan-keurmerk uit de logoherkenning tot een vakinhoudelijke controle laat zien welke vegan-logo's geldig zijn (besluit Friso 30-11).
  - **success:** `EUROPEAN_V_LABEL_VEGAN` en `VEGAN_SOCIETY_VEGAN_LOGO` staan niet meer in `BRUIKBAAR` (logoRecognition) en niet in de toegestane codes van de poort (aiService); beide repo's pinnen exact dezelfde vijf codes in een test en wijzigen in dezelfde uitrol (geen gedeelde bron; het commentaar "Eén bron" in `accreditationLogo.js` wordt gecorrigeerd). Bijwerking: vegan-items krijgen `uncertain`/`requires_review` en gelden ook in wachtrij en oogst als twijfel. Reden: in CAP-2 gaf V-Label 7 foute op 9-10 meldingen; Vegan Society wacht op verificatie door Sandra. Terugzetten van Vegan Society gaat via een nieuwe spec-update na die verificatie.

## Constraints

- Geen database-schrijfacties. De referenties en embeddings voor beide keurmerken staan al op productie en ACC.
- Geen beeld uit de 352 toetsetiketten op het referentieblad of in de prompt. De actieve referenties van TRIMAN (11) en GREEN_DOT (37) worden op GTIN tegen de 352 gecontroleerd.
- Nutri-Score blijft ongewijzigd: de route, de letterlezer, de poort en de sync. Een daling in de lettermaat blokkeert de uitrol.
- Bij de AI-run blijven bestaande keurmerken in het product altijd staan; de run voegt alleen toe (besluit Friso 30-11). Wijzigingen door een mens blijven vervangen.
- Met de schakelaar uit schrijft de logoroute geen keurmerk; keurmerken uit de tekst blijven werken zoals vóór deze spec.
- Elke push naar `acc` verplaatst `acc-deploy` geforceerd naar die commit. Werk voor ACC gaat dus via `acc`, vanaf `origin/acc` ≥ `4cffaff`.
- Productie gaat alleen via een goedgekeurd manifest, met akkoord per stap.
- Logs bevatten alleen aantallen, codes en logcodes, nooit een beeld, prompt of antwoord.
- Per repo zijn typecheck en de gerichte tests lokaal groen vóór een push. Naar `acc` volgens de ACC-vrijgave, nooit rechtstreeks naar productie.
- Het ai-job-contract wijzigt niet: `packagingMarkingModule` staat al op de whitelist.

## Non-goals

Buiten deze spec vallen:

- andere keurmerken herkennen dan Triman en Groene Punt (de poort geldt wel voor alle);
- de opnamestand `automatisch` in de GS1-tabel (de k4aa-route levert altijd `voorstel`);
- de uitsluiting van Triman bij het aanvullen van de wachtrij;
- de legacy-route;
- een getraind model;
- wijzigingen in het AI-paneel;
- vegan-keurmerken die de AI uit de tekst haalt tegenhouden (besluit Friso 30-11);
- keurmerken opschonen die al in productdata staan, ook de dubbelen die door de huidige fout zijn ontstaan.

## Success signal

Op ACC halen Triman en Groene Punt elk in twee runs ≥ 80% gevonden en ≤ 10% fout op de 352 etiketten, gemeten op wat de keten schrijft, met noemers, en zonder daling bij Nutri-Score. Eén ACC-product krijgt via het AI-paneel een zekere code precies één keer in zijn XML, en een twijfelachtige code niet. Het productiemanifest ligt klaar voor Friso. Haalt een keurmerk de eis niet, dan volgt een onderbouwde conclusie met opties: "afgerond" is niet hetzelfde als "gehaald".

## Assumptions

- De zekerheidsdrempel is 0,9, zoals bij Nutri-Score. n8n stuurt die waarde al mee.
- Haalt één van de twee de eis niet, dan gaat alleen de ander naar bruikbaar. De code voor beide wordt wel uitgerold.
- De meetkosten zijn ongeveer $7 per volledige run. Het budget is $30 (besluit Friso 30-11): twee runs, en bij net niet halen één bijsturing met opnieuw twee runs. Daarna stopt het werk met de uitkomst en opties.
- Hoogstens één bijsturing, op aggregaten. Die bijsturing gebeurt op dezelfde 352 etiketten en is dus afstemmen op de toetsset; het rapport noemt dat als beperking.
- Het Triman-beeld op het blad: de bouwer stelt de bron vast (een actieve referentie die niet uit de 352 komt, anders het beeld uit de GS1-gids).
- n8n is de enige afzender van het platte veld `packagingMarkedLabelAccreditationCode` naar de AI-service.
- CAP-4 vervangt voor keurmerk-items (alleen) de non-goal-regel van de n8n-spec `spec-logoherkenning-in-hoofdflow` (r.84): andere soorten dan `NUTRISCORE_*` en een redenenlijst in de uitvoer.
