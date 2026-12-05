---
tracker_id: ""
id: 2
type: story
title: "De openbare werkboom draagt geen persoonlijke paden, beoordelaarnummers of downloadlinks meer"
covers: []
sources: []
companions: []
after: [1]
refined: true
hitl: false
risk: low
---

# De openbare werkboom draagt geen persoonlijke paden, beoordelaarnummers of downloadlinks meer

## Description

Niemand kan uit de huidige stand van de openbare repo een persoonlijke thuismap, een beoordelaarnummer of een downloadlink naar een bronbestand van een product aflezen, en de bewaking houdt dat zo.

## Requirements

1. **Geen persoonlijke thuismap**
   **Given** alle bijgehouden tekstbestanden, ook de bestanden die de bewaking van interne namen overslaat
   **When** de bewaking in CI ze scant
   **Then** noemt geen enkel bestand een persoonlijke thuismap onder `/Users` of `/home`, behalve de gebruikelijke container- en deelmappen

2. **Scripts blijven bruikbaar**
   **Given** een shell-, Python- of Node-script dat zo'n pad gebruikte
   **When** iemand het vanuit een willekeurige map start
   **Then** wijst het naar dezelfde plek binnen de repo, afgeleid van de plaats van het script zelf
   **And** is elk aangepast script syntactisch geldig
   **And** staat geen pad-variabele tussen enkele aanhalingstekens waar die niet wordt uitgevuld

3. **Herkomstgegevens van het model**
   **Given** `model.json` en `manifest.json` van het specialistmodel
   **When** iemand de herkomstgegevens leest
   **Then** zijn de beoordelaarnummers vervangen door `reviewer-NN`, met per bron evenveel verschillende beoordelaars als daarvoor
   **And** wijst elke downloadlink, behalve de openbare naslagbron, naar `https://media.unset.invalid/source-NN`, waarbij dezelfde bron overal hetzelfde nummer houdt
   **And** is verder niets anders dan voorheen, buiten de controlesom in `manifest.json`, die klopt met `model.json`
   **And** noemt de modeltoelichting de nieuwe controlesom, blijft de modelversie gelijk en slagen de bestaande modeltests

4. **Mediahost en downloadlinks in documenten**
   **Given** de overige bijgehouden bestanden, op de al bestaande benoemde uitzonderingen na
   **When** de bewaking ze scant
   **Then** noemt geen bestand de interne mediahost of een link naar de bronopslag van productbestanden

5. **De bewaking houdt het zo**
   **Given** een wijziging die een persoonlijke thuismap, een interne mediahost, een link naar de bronopslag, of in de modelbestanden een beoordelaarnummer of een ander downloadadres terugbrengt
   **When** CI draait
   **Then** faalt de bewaking en noemt het bestand
   **And** bevat de bewaking zelf geen echte host- of klantnaam

6. **Acceptatieomgeving na samenvoegen**
   **Given** de samengevoegde wijziging op `acc` en een geslaagde bouw van de images
   **When** de automatische uitrol klaar is
   **Then** antwoordt de gezondheidscontrole met 200, draaien app en herkenningsdienst gezond op die commit
   **And** laadt de herkenningsdienst het model met modelversie `ghs-glyph-v1-58a1db6819e8` en een kloppende controlesom

## Boundaries

- Must not change: gewichten, labels, drempels en modelversie. Er wordt niet opnieuw getraind.
- Must not change: git-historie wordt niet herschreven.
- Must not change: productcodes (GTIN en GLN) blijven staan; het zijn openbare nummers.
- Buiten scope: het oogstscript dat alleen op de server staat, en de benoemde uitzonderingen van de bestaande bewaking voor interne namen.
- Buiten scope: repareren van oude scripts die naar mappen verwijzen die niet meer bestaan.

## Notes

- Decision: 2026-12-05, opdrachtgever: alleen de huidige stand opschonen; neutrale of relatieve waarden zonder dat een lezer van het bestand stukgaat.
- Assumption: de "lijst verboden woorden uit deel 1" is de verzameling vormen die de bestaande bewaking al weigert; deel 1 legde geen woordenlijst vast, en een openbare repo noemt geen klantnamen in zijn eigen controle.
- Assumption: in documenten en logbestanden wordt de thuismap vervangen door `~/`; de rest van het pad blijft leesbaar.
- De herkomstgegevens worden tijdens het draaien niet gelezen. Bronbestanden blijven herleidbaar via hun controlesom en productcode.
