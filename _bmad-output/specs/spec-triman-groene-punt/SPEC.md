---
id: SPEC-triman-groene-punt
companions:
  - keten.md
  - ../spec-logo-scan-k4aa/SPEC.md
  - ../spec-nutriscore-k4aa-letterlezer/SPEC.md
sources:
  - ../../implementation-artifacts/investigations/keurmerken-acc-vs-productie-20261130.md
---

> **Canonical contract.** Basis: SPEC-logo-scan-k4aa en SPEC-nutriscore-k4aa-letterlezer. Deze spec voegt Triman toe aan de route, maakt Triman en Groene Punt bruikbaar als ze de eis halen en laat de keten ze in de productdata schrijven. De rest van de route en de Nutri-Score-keten blijven ongewijzigd. Codeverwijzingen en meetgegevens staan in `keten.md`.

# Triman en Groene Punt: herkennen en vastleggen in de productdata

## Why

Friso wil Triman en Groene Punt op productie in gebruik hebben (besluit 30-11-2026). Beide staan al in de voorbeeldbibliotheek van productie, met embeddings, maar er komt niets bruikbaars uit:

- **Triman wordt nooit gemeld:** 0/51 gevonden. De letterlezer-route die op productie aan staat, kent de code niet.
- **Groene Punt wordt in 71–80% van de gevallen gevonden, maar 27–30% van de meldingen is fout,** en elke melding is twijfelachtig. Van de 13 foute meldingen staan er 10 op etiketten met Triman: de route leest Triman als Groene Punt.

Daarnaast schrijft de keten een herkend keurmerk nu zonder enige controle naar de productdata. n8n geeft ook twijfelachtige keurmerken door, de AI-service heeft voor dit veld geen poort, en SyncTradeItemXml vindt het bestaande element niet en voegt daardoor dubbelen toe.

De eis van Friso is per keurmerk minstens 80% gevonden en hoogstens 10% fout, op de 352 bevestigde etiketten.

## Capabilities

- **CAP-1** — Triman herkenbaar op de letterlezer-route
  - **intent:** De route kan Triman melden en houdt Triman en Groene Punt uit elkaar.
  - **success:** Toetsen bewijzen het volgende:
    - TRIMAN staat in de codelijst en in het antwoordschema.
    - TRIMAN heeft een eigen omschrijving en een eigen vak op het referentieblad. Dat vak gebruikt geen beeld uit de 352 toetsetiketten.
    - De omschrijving van GREEN_DOT noemt het verschil met Triman.
    - Een nagebootst modelantwoord met TRIMAN haalt de SigLIP-bevestiging met vaste embeddings.

    De hashes van INSTRUCTIE/DEEL, SCHEMA en het blad en `len(TOP15)` krijgen nieuwe vastgepinde waarden, met commentaar `SPEC-triman-groene-punt`. Alle andere bestaande pins, ook die van Nutri-Score, blijven ongewijzigd groen.
- **CAP-2** — Meting op ACC
  - **intent:** Het effect wordt gemeten op alle 352 bevestigde etiketten, zonder de keuzes op de toetsset af te stemmen.
  - **success:** Een rapport met per keurmerk gevonden/fout, met noemers, en een tabel per code tegenover run 25-11. Ruwe antwoorden komen in `~/logo-meetset-20261018/triman-groene-punt-<datum>/`. Zakt een code die de eis haalde onder de eis, dan blokkeert dat de uitrol. Er is hoogstens één bijsturing, op aggregaten en niet op losse etiketten.
- **CAP-3** — Bruikbaar alleen als de eis gehaald is
  - **intent:** Een keurmerk komt zonder twijfelvlag uit de route alleen als het de eis haalt.
  - **success:** TRIMAN en GREEN_DOT staan alleen in `BRUIKBAAR` als het CAP-2-rapport voor dat keurmerk ≥ 80% gevonden en ≤ 10% fout toont. De commit verwijst naar het rapport en de pin-test is bijgewerkt. Haalt een keurmerk de eis niet, dan blijft het twijfelachtig en schrijft de keten het niet (CAP-4/5).
- **CAP-4** — Alleen zekere keurmerken de keten in
  - **intent:** De keten neemt een keurmerk uit de logoherkenning alleen over als de logodienst het zonder twijfel meldt.
  - **success:** Toetsen van de n8n-knoop `Logo-herkenning toevoegen` en de AI-poort laten zien:
    - Een twijfelachtig keurmerk-item komt niet in de productdata.
    - Een item zonder twijfel komt er wel in.
    - Nutri-Score-velden gaan precies zo door als nu (Nutri-Score blijft twijfelachtig en blijft doorgaan).
- **CAP-5** — Poort in de AI-service
  - **intent:** De AI-service laat een keurmerk uit de logoherkenning alleen door als het op de toegestane lijst staat, zeker genoeg is en de schakelaar aan staat.
  - **success:** Toetsen naar het patroon van `nutriScore.js`:
    - Toegestaan zijn GREEN_DOT en TRIMAN, met zekerheid ≥ 0,9, zonder twijfel en met de schakelaar aan (standaard uit). Alleen dan gaat de code naar `packagingMarkingModule/packagingMarking/packagingMarkedLabelAccreditationCode`.
    - In elk ander geval gaat er niets door en volgt een logcode: uit, onder drempel, niet toegestaan of twijfel.
    - Het veld loopt niet meer via de algemene tak.
- **CAP-6** — Juist schrijven in de XML
  - **intent:** SyncTradeItemXml zet een keurmerkcode uit de AI-run op de GS1-plek, zonder dubbelen en zonder bestaande keurmerken weg te halen.
  - **success:** Unittests met XSD-controle:
    - Bestaand [BETER_LEVEN_1_STER] plus AI [GREEN_DOT] geeft beide codes.
    - Bestaand [GREEN_DOT] plus AI [GREEN_DOT] geeft één keer GREEN_DOT.
    - Een product zonder module krijgt de module op de XSD-plek.
    - Het element wordt gevonden met de juiste naam (`packagingMarkingModule`).
    - De uitkomst is XSD-geldig.
- **CAP-7** — Bewijs op ACC
  - **intent:** De hele keten werkt op ACC voor één bestaand product.
  - **success:** Voor één ACC-product met Groene Punt of Triman:
    - Na een klik in het AI-paneel staat de code één keer in de XML.
    - Een tweede klik geeft geen dubbele.
    - `processStatus='processed'`.

    De SQL- en Mongo-query (gericht op `_id`) staan erbij. Dit schrijft op ACC, dus eerst een manifest en akkoord.
- **CAP-8** — Uitrolplan productie
  - **intent:** Productie krijgt de wijziging stap voor stap, elke stap terug te draaien.
  - **success:** Een genummerd manifest per repo: logoRecognition (vastgezette release en digests), n8n-productieworkflow, aiService en SyncTradeItemXml. Per stap staat erin wat, waar, letterlijk wat en hoe terug te draaien, en de productieversie die vooraf gemeten is. De schakelaar blijft uit tot Friso aanzetten apart goedkeurt. Elke stap is na akkoord uitgevoerd en daarna teruggelezen.

## Constraints

- Geen database-schrijfacties. De referenties en embeddings voor beide keurmerken staan al op productie en ACC.
- Geen beeld uit de 352 toetsetiketten op het referentieblad of in de prompt.
- Nutri-Score blijft ongewijzigd: de route, de letterlezer, de poort en de sync.
- Bestaande keurmerken in het product blijven altijd staan; de AI-run voegt alleen toe (besluit Friso 30-11).
- Productie gaat alleen via een goedgekeurd manifest, met akkoord per stap. De schakelaars staan op productie standaard uit.
- Logs bevatten alleen aantallen, codes en logcodes, nooit een beeld, prompt of antwoord.
- Per repo zijn typecheck en de gerichte tests lokaal groen vóór een push. Naar `acc` volgens de ACC-vrijgave, nooit rechtstreeks naar productie.
- Wijzigt het ai-job-contract, dan in alle kopieën gelijk (aiService, SyncTradeItemXml, catalogService), met een nieuwe contractversie.

## Non-goals

Buiten deze spec vallen:

- andere keurmerken;
- de opnamestand `automatisch` in de GS1-tabel (de k4aa-route levert altijd `voorstel`);
- de uitsluiting van Triman bij het aanvullen van de wachtrij;
- de legacy-route;
- een getraind model;
- wijzigingen in het AI-paneel;
- het vervangen of opschonen van keurmerken die al in productdata staan.

## Success signal

Op ACC halen Triman en Groene Punt elk ≥ 80% gevonden en ≤ 10% fout op de 352 etiketten, met noemers. Eén ACC-product krijgt via het AI-paneel de code precies één keer in zijn XML. Het productiemanifest ligt klaar voor Friso. Haalt een keurmerk de eis niet, dan volgt een onderbouwde conclusie met opties: "afgerond" is niet hetzelfde als "gehaald".

## Assumptions

- De zekerheidsdrempel is 0,9, zoals bij Nutri-Score. n8n stuurt die waarde al mee.
- Haalt één van de twee de eis niet, dan gaat alleen de ander naar bruikbaar. De code voor beide wordt wel uitgerold.
- De meetkosten zijn ongeveer $7 per volledige run, met een plafond van $15 voor de meting plus één herhaling.
- Het Triman-beeld op het blad: de bouwer stelt de bron vast (een actieve referentie die niet uit de 352 komt, anders het beeld uit de GS1-gids).
- n8n is de enige afzender van `packagingMarkedLabelAccreditationCode` naar de AI-service. De knoop verwijdert eerdere waarden van dit veld en zet alleen logowaarden.
