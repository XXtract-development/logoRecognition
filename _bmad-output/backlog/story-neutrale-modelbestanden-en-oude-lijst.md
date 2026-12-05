---
tracker_id: ""
id: 1
type: story
title: "De uitgeleverde modelbestanden dragen neutrale waarden en de oude bestandslijst is weg"
covers: []
sources: []
companions: []
after: []
refined: true
hitl: false
risk: low
---

# De uitgeleverde modelbestanden dragen neutrale waarden en de oude bestandslijst is weg

## Description

De openbare werkboom bevat geen omgevingsadres, persoonlijk lokaal pad of oude productlijst meer in de genoemde bestanden. De herkenning werkt precies zoals daarvoor.

## Requirements

1. **Modelbestanden neutraal**
   **Given** de twee bestanden van het uitgeleverde specialistmodel (`model.json` en `manifest.json`)
   **When** de bewaking in CI de werkboom scant
   **Then** bevat geen van beide een omgevingsadres: de ene omgevingsnaam is `media.unset.invalid`
   **And** bevat geen van beide een persoonlijke thuismap: het voorvoegsel tot en met de repomap is weg, zodat een pad relatief aan de repo overblijft
   **And** de bewaking heeft voor deze twee bestanden geen uitzondering meer
   **And** de bewaking weigert een persoonlijke thuismap in elk bijgehouden bestand onder `apps/`, behalve de gebruikelijke container- en deelmappen (`/home/node`, `/home/runner`, `/Users/Shared`)

2. **Zelfde werking**
   **Given** de aangepaste modelbestanden
   **When** ze eenmalig naast de versie van `origin/acc` worden gelegd
   **Then** is in `model.json` elk onderdeel behalve de herkomstgegevens gelijk
   **And** zijn de herkomstgegevens gelijk nadat op de oude versie dezelfde twee vervangingen zijn toegepast
   **And** is in `manifest.json` behalve die vervangingen alleen de controlesom anders, en die klopt met `model.json`
   **And** slagen de bestaande modeltests, en laadt het model met dezelfde modelversie

3. **Oude bestandslijst weg**
   **Given** de oude bestandslijst in de scriptarchiefmap
   **When** `git grep -lE '"[0-9a-f]{40,}_converted","[0-9]{14}-'` over de werkboom draait
   **Then** vindt het niets, en de bewaking in CI dwingt dat af
   **And** het overzicht van de scriptmap en het herindelingsverslag noemen de lijst niet meer als aanwezig bestand

4. **Nieuwe controlesom vindbaar**
   **Given** de modeltoelichting naast de trainingsscripts
   **When** iemand de volgende vrijgave voorbereidt
   **Then** staat daar de nieuwe controlesom bij de ongewijzigde modelversie, met de zin dat de versie de gewichten aanduidt en de controlesom het bestand

5. **Acceptatieomgeving na samenvoegen**
   **Given** de samengevoegde wijziging op `acc` en een geslaagde bouw van de images
   **When** de automatische uitrol klaar is
   **Then** antwoordt de gezondheidscontrole met 200
   **And** draaien app en herkenningsdienst gezond op die commit
   **And** laadt de draaiende herkenningsdienst het model: controlesom klopt en de modelversie is `ghs-glyph-v1-58a1db6819e8`

## Boundaries

- Must not change: modelinhoud die de herkenning gebruikt, en de modelversie in antwoorden. Er wordt niet opnieuw getraind.
- Must not change: git-historie wordt niet herschreven.
- Buiten scope: andere bronvermeldingen in de herkomstgegevens van het model, en lokale paden buiten `apps/`. Beide gaan als open punt terug naar de opdrachtgever.

## Notes

- Decision: 2026-12-05, opdrachtgever: alleen de huidige stand opschonen; de lijst verwijderen als niets in de pijplijn hem nodig heeft. Gemeten: geen enkele code leest hem.
- Decision: 2026-12-05, opdrachtgever: modelwaarden vervangen als dat zonder opnieuw trainen en met dezelfde werking kan. De herkomstgegevens worden tijdens het draaien niet gelezen.
- Assumption: een nieuwe controlesom voor `model.json` is toegestaan; eerdere vrijgaverapporten blijven de controlesom van hun eigen moment noemen.
- Assumption: de modelversie blijft ongewijzigd, ook al was die ooit van de volledige inhoud inclusief herkomstgegevens afgeleid.
- Al uitgevoerd en gemeten op 2026-12-05, geen bouwwerk meer: de twee oogstscripts op de acceptatieserver zijn gelijk aan `acc` (controlesom vergeleken), de vorige versie staat ernaast als `.bak-565`, er is niets herstart.
- Het opschonen van opmerkingen onder `apps/` en het verwijderen van het oude installatiescript zijn al gedaan en door bestaande tests bewaakt.
- Een nieuwe training schrijft weer lokale paden in de herkomstgegevens; de bewaking uit criterium 1 weigert die onder `apps/`.
