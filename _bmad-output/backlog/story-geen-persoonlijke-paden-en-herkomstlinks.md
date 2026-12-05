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
   **Then** noemt geen enkel bestand een persoonlijke thuismap onder `/Users` of `/home`; toegestaan zijn alleen `/home/node`, `/home/runner`, `/home/appuser` en `/Users/Shared`
   **And** staat de gebruikersnaam ook niet in een afgeleide vorm: een tot mapnaam omgezet pad (`-Users-<naam>-Documents-`) of een tijdelijke testmap (`pytest-of-<naam>`)
   **And** blijft ook van ingekorte padregels in logbestanden geen naamdeel over
   **And** zegt de foutmelding van de bewaking dat `~/` of een relatief pad de vervanging is

2. **Scripts blijven bruikbaar**
   **Given** een shell-, Python- of Node-script dat zo'n pad gebruikte
   **When** iemand het vanuit een willekeurige map start of inleest
   **Then** wijst het naar dezelfde plek binnen de repo, afgeleid van de plaats van het script zelf (in shell via `BASH_SOURCE`); een toenmalige submap-werkmap in het oude pad valt weg
   **And** staat een afgeleid pad binnen dubbele aanhalingstekens, zodat een repopad met spaties werkt en de variabele wordt uitgevuld; in commentaar staat een plaatshouder
   **And** is elk aangepast script syntactisch geldig (`bash -n`, `py_compile`, `node --check`)
   **And** krijgt elk ander bestand (documenten, logs, JSON, XML) `~/` of een relatief pad, en blijft JSON en XML in te lezen

3. **Herkomstgegevens van het model**
   **Given** `model.json` en `manifest.json` van het specialistmodel
   **When** iemand alle tekstwaarden erin leest
   **Then** is elk beoordelaarnummer `reviewer-NN`, met één vaste omzetting voor beide bestanden en alle plekken, zodat dezelfde beoordelaar overal hetzelfde nummer houdt en elke bron haar aantal verschillende beoordelaars behoudt
   **And** is elk webadres, behalve dat van de openbare naslagbron (bronsoort officiële referentie), `https://media.unset.invalid/source-NN`; dezelfde oorspronkelijke link krijgt in alle velden hetzelfde nummer, een andere link een ander nummer, genummerd in volgorde van eerste voorkomen
   **And** is een merknaam in de naam van een brongroep vervangen door `supplier-group-NN-provisional`, met dezelfde indeling in groepen, en noemt de modeltoelichting die merknaam niet meer
   **And** blijven lijstlengtes en volgorde gelijk en worden de bestanden geschreven met dezelfde instellingen als de trainer ze schrijft

4. **Verder ongewijzigd**
   **Given** de aangepaste modelbestanden
   **When** ze eenmalig naast de versie van `origin/acc` worden gelegd en de omzettingen uit eis 3 op de oude versie worden toegepast
   **Then** zijn ze gelijk, buiten de controlesom in `manifest.json`, die klopt met `model.json`
   **And** noemt de modeltoelichting de nieuwe controlesom, blijft de modelversie gelijk en slagen de bestaande modeltests

5. **Mediahost en bronopslag in andere bestanden**
   **Given** de overige bijgehouden bestanden, op de al bestaande benoemde uitzonderingen na
   **When** de bewaking ze scant
   **Then** noemt geen bestand de interne mediahost (ook niet zonder `https://`) of de bronopslag van productbestanden

6. **De bewaking houdt het zo**
   **Given** een wijziging die iets uit eis 1, 3 of 5 terugbrengt
   **When** CI draait
   **Then** faalt de bewaking en noemt het bestand
   **And** toetst ze de modelbestanden op toegestane vormen (webadres, beoordelaar, naam van een brongroep), niet op een lijst echte namen
   **And** laat ze openbare adressen met "media" in een andere naam en de voorbeelddomeinen door
   **And** bevat de bewaking zelf geen echte host-, klant- of merknaam

7. **Acceptatieomgeving na samenvoegen**
   **Given** de samengevoegde wijziging op `acc` en een geslaagde bouw van de images
   **When** de automatische uitrol klaar is
   **Then** antwoordt de gezondheidscontrole met 200 en draaien app en herkenningsdienst gezond op die commit
   **And** geeft in de draaiende herkenningsdienst `load_model()` de versie `ghs-glyph-v1-58a1db6819e8`, en klopt de controlesom van `model.json` met `manifest.json`

## Boundaries

- Must not change: gewichten, labels, drempels en modelversie. Er wordt niet opnieuw getraind.
- Must not change: git-historie wordt niet herschreven.
- Must not change: productcodes (GTIN en GLN) blijven staan; het zijn openbare nummers.
- Must not change: eerdere bevriezings- en vrijgaverapporten houden de controlesom van hun eigen moment.
- Buiten scope: het oogstscript dat alleen op de server staat, en de benoemde uitzonderingen van de bestaande bewaking voor interne namen.
- Buiten scope: repareren van oude scripts die naar mappen verwijzen die niet meer bestaan.

## Notes

- Decision: 2026-12-05, opdrachtgever: alleen de huidige stand opschonen; neutrale of relatieve waarden zonder dat een lezer van het bestand stukgaat.
- Assumption: de "lijst verboden woorden uit deel 1" is de verzameling vormen die de bestaande bewaking al weigert; deel 1 legde geen woordenlijst vast, en een openbare repo noemt geen klantnamen in zijn eigen controle.
- De herkomstgegevens worden tijdens het draaien niet gelezen. Bronbestanden blijven herleidbaar via hun controlesom en productcode.
- De koppeling tussen een beoordelaarnummer en het oorspronkelijke reviewrecord vervalt bewust in de openbare bestanden; een nieuwe training leest die uit het eigen invoermanifest, niet uit het model.
