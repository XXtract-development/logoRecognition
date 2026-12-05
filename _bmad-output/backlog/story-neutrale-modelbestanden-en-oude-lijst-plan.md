---
title: 'Neutrale waarden in de uitgeleverde modelbestanden en de oude bestandslijst weg'
type: chore
ticket: '1'
created: '2026-12-05'
status: built
baseline_revision: '47273f70c193c878864df6a913a4ab285efecbeb'
route: oneshot
route_source: auto
risk: low
review: quick
review_source: pinned
lenses_ran: [quick]
review_loop_iteration: 0
context: ['{project-root}/_bmad-output/backlog/story-neutrale-modelbestanden-en-oude-lijst.md']
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** De openbare werkboom bevat in de twee bestanden van het uitgeleverde specialistmodel een omgevingsadres en een persoonlijk lokaal pad, en daarnaast een oude lijst met productnamen die geen code leest.

**Approach:** Alleen de huidige stand opschonen: in beide modelbestanden de omgevingsnaam vervangen door `media.unset.invalid`, het persoonlijke voorvoegsel tot en met de repomap weghalen, de controlesom in het manifest bijwerken, de lijst verwijderen en de twee overzichten en de modeltoelichting bijwerken. Modelinhoud die de herkenning gebruikt en de modelversie wijzigen niet; niet opnieuw trainen; historie niet herschrijven. De acceptatiecriteria en grenzen staan in het verhaal in `context`.

</frozen-after-approval>

## Implementation Notes

- Route-poort: geen open bedoelingsvragen; niets onomkeerbaars (historie blijft, verwijderde bestanden zijn uit git terug te halen); voetafdruk: een handvol tekstregels, een mechanische vervanging in twee bestanden en een verwijdering (ruim onder 100 regels code). Daarom oneshot.
- Rode acceptatietests staan al in `.github/tests/test_comment_hosts.py` (commit 47273f7).
- Gewijzigd: de twee modelbestanden (per bestand 1 omgevingsnaam en 176 voorvoegsels vervangen, controlesom in het manifest bijgewerkt), de oude lijst verwijderd, twee overzichten en de modeltoelichting.
- Eenmalige vergelijking met `origin/acc` (script buiten de repo): 7 van 7 controles slagen (vóór de wijziging 4 van 7 rood). Nieuwe controlesom van `model.json`: `9ec46fd524279ca3af91fc0c3c94c12ddb00bb89d774265c1f5e27cdaa2179d8`.
- Bewakingstests: 120 geslaagd in de projectomgeving (met de systeem-Python faalt alleen de mypy-test omdat mypy daar ontbreekt). Modeltests: 134 geslaagd; het model laadt met versie `ghs-glyph-v1-58a1db6819e8`.

## Verification

**Commands:**
- `python3 -m unittest discover -s .github/tests -v` -- expected: alles slaagt
- `pytest tests/test_ghs_specialist.py` in `apps/ml-service` -- expected: alles slaagt

**Manual checks (if no CLI):**
- Na samenvoegen en uitrol op acceptatie: gezondheidscontrole 200, app en herkenningsdienst gezond op de samengevoegde commit, en in de draaiende herkenningsdienst laadt het model met versie `ghs-glyph-v1-58a1db6819e8` (verhaal, criterium 5).

## Review Triage Log

Ronde 1, lens `quick`, één reviewer op Opus (modelkeuze uit de opdracht). Hoog 0, middel 0, laag 2, onwaar 2, onzeker 0. De twee grote bestanden stonden niet in de diff; de reviewer heeft ze met git en de vergelijking nagelezen.

- laag, doorgevoerd: wijzigingen nog niet allemaal klaargezet voor de commit; alle paden zijn bij naam toegevoegd.
- laag, doorgevoerd: de controle op acceptatie ontbrak in `## Verification`; toegevoegd.
- onwaar: `versions.md` niet bijgewerkt. De regel en de opdracht gelden voor zichtbare wijzigingen; deze is niet zichtbaar en geen controle eist het bestand.
- onwaar: vrijgavedocumenten noemen de vorige controlesom. Ze beschrijven de uitgevoerde productie-uitrol van 6 oktober, die dat bestand gebruikte; het verhaal houdt ze bewust ongewijzigd en de modeltoelichting legt het verschil uit.
