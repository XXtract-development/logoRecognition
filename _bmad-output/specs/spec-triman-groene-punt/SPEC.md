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

De keten schrijft een herkend keurmerk nu zonder controle naar de productdata. Dat geldt ook voor de zeven keurmerken die nu al binnenkomen (Weidemelk, MSC, Rainforest Alliance, FSC Mix, Beter Leven 1 ster, V-label, Vegan Society):

- n8n geeft ook twijfelachtige keurmerken door.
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
- **CAP-4** — Twijfel gaat mee door de keten
  - **intent:** n8n geeft per keurmerkwaarde door of de logodienst eraan twijfelt; de AI-poort beslist.
  - **success:** Het twijfelsignaal is `bewijs.redenen` met `twijfelachtig`, want `uitkomststand` is op deze route altijd `voorstel`.

    Toetsen van de knoop `Logo-herkenning toevoegen`, in beide kopieën van de workflow, laten zien:
    - Elke `_shadow`-regel voor `packagingMarkedLabelAccreditationCode` draagt `twijfel: true|false`.
    - Nutri-Score-velden gaan precies zo door als nu.
    - De twee kopieën zijn gelijk.
    - De fixtures in `tests/logoherkenning-contract.test.js` zijn bijgewerkt.
- **CAP-5** — Poort in de AI-service voor alle keurmerken
  - **intent:** De AI-service laat een keurmerkcode uit de logoherkenning alleen door als die toegestaan, zeker en niet twijfelachtig is, en alleen als de schakelaar aan staat. Dit geldt voor alle keurmerken in dit veld (besluit Friso 30-11).
  - **success:** Toetsen naar het patroon van `nutriScore.js`, met een beslissing per waarde:
    - **Toegestane codes:** `BRUIKBAAR` van de route, dus nu de zeven, plus GREEN_DOT en TRIMAN zodra die de eis halen. Eén bron, of een test die beide lijsten gelijk houdt.
    - **Per code:** de code is toegestaan, heeft zekerheid ≥ 0,9 en is niet twijfelachtig. Een code die afvalt, verdwijnt met een logcode (onder drempel, niet toegestaan of twijfel); de andere codes gaan door.
    - **Schakelaar `ACCREDITATION_FROM_LOGO_ENABLED`** staat standaard uit. Uit betekent: gedrag precies als nu, getoetst met de huidige uitkomst voor de zeven.
    - **Het geneste pad** `fields.packagingMarkingModule` gaat door dezelfde poort en wordt zonder dubbelen samengevoegd met het platte veld.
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
    - Na een klik in het AI-paneel staat een zeker herkende code één keer in de XML. Dat is GREEN_DOT of TRIMAN als die de eis haalt, anders één van de zeven.
    - Een twijfelachtige Groene Punt komt niet in de XML.
    - `aiServiceAiData.processStatus` voor dat `tradeitemId` is `processed`.
    - Een tweede klik geeft geen dubbele, en een log of `aiServiceLogs` toont dat die tweede klik SyncTradeItemXml echt bereikte.

    De SQL- en Mongo-query (gericht op `_id`) staan erbij. Dit schrijft op ACC, dus eerst een manifest en akkoord.
- **CAP-8** — Uitrolplan productie
  - **intent:** Productie krijgt de wijziging stap voor stap, in een veilige volgorde, en elke stap is terug te draaien.
  - **success:** Een genummerd manifest in deze volgorde:
    1. aiService: poort met de schakelaar uit.
    2. SyncTradeItemXml.
    3. n8n-productieworkflow `workflows/ocr-product-data-extractor-upgrade.json`.
    4. logoRecognition: nieuwe `RELEASE_SHA` en digests in `check-production-config.py` en `docker-compose.prod.yml`.
    5. Schakelaar aan, na apart akkoord van Friso. Daarvoor moeten CAP-2 en CAP-7 gehaald zijn.

    Per stap staat erin wat, waar, letterlijk wat en hoe terug te draaien, en de productieversie die vooraf gemeten is. Elke stap wordt na akkoord uitgevoerd en daarna teruggelezen. Na het aanzetten volgt een controle op één productieproduct (code één keer in de XML) en tellen we 24 uur lang de logcodes.

## Constraints

- Geen database-schrijfacties. De referenties en embeddings voor beide keurmerken staan al op productie en ACC.
- Geen beeld uit de 352 toetsetiketten op het referentieblad of in de prompt. De actieve referenties van TRIMAN (11) en GREEN_DOT (37) worden op GTIN tegen de 352 gecontroleerd.
- Nutri-Score blijft ongewijzigd: de route, de letterlezer, de poort en de sync. Een daling in de lettermaat blokkeert de uitrol.
- Bij de AI-run blijven bestaande keurmerken in het product altijd staan; de run voegt alleen toe (besluit Friso 30-11). Wijzigingen door een mens blijven vervangen.
- Met de schakelaar uit blijft de keten precies werken zoals nu, ook voor de zeven keurmerken die nu al binnenkomen.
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
