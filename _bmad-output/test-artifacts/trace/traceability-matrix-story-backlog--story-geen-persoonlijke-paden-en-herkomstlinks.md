---
runScope: 'story'
runKey: 'story-backlog--story-geen-persoonlijke-paden-en-herkomstlinks'
targetType: 'story'
targetId: '2'
targetLabel: 'Story 2: geen persoonlijke paden en herkomstlinks'
workflowStatus: 'completed'
stepsCompleted: ['step-01-load-context', 'step-02-discover-tests', 'step-03-map-criteria', 'step-04-analyze-gaps', 'step-05-gate-decision']
lastStep: 'step-05-gate-decision'
lastSaved: '2026-12-05'
coverageBasis: 'acceptance_criteria'
oracleConfidence: 'high'
oracleResolutionMode: 'formal_requirements'
oracleSources: ['_bmad-output/backlog/story-geen-persoonlijke-paden-en-herkomstlinks.md']
externalPointerStatus: 'not_used'
oracleGranularity: 'criteria'
storyId: '2'
storyKey: 'backlog--story-geen-persoonlijke-paden-en-herkomstlinks'
ticketRef: '2 @ _bmad-output/backlog'
storyFile: '_bmad-output/backlog/story-geen-persoonlijke-paden-en-herkomstlinks.md'
oracleLedger: [{ id: 'AC-1', requirement: 'Geen persoonlijke thuismap', priority: 'P1', source: '_bmad-output/backlog/story-geen-persoonlijke-paden-en-herkomstlinks.md' }, { id: 'AC-2', requirement: 'Scripts blijven bruikbaar', priority: 'P2', source: '_bmad-output/backlog/story-geen-persoonlijke-paden-en-herkomstlinks.md' }, { id: 'AC-3', requirement: 'Herkomstgegevens van het model', priority: 'P1', source: '_bmad-output/backlog/story-geen-persoonlijke-paden-en-herkomstlinks.md' }, { id: 'AC-4', requirement: 'Verder ongewijzigd', priority: 'P1', source: '_bmad-output/backlog/story-geen-persoonlijke-paden-en-herkomstlinks.md' }, { id: 'AC-5', requirement: 'Mediahost en bronopslag', priority: 'P1', source: '_bmad-output/backlog/story-geen-persoonlijke-paden-en-herkomstlinks.md' }, { id: 'AC-6', requirement: 'De bewaking houdt het zo', priority: 'P2', source: '_bmad-output/backlog/story-geen-persoonlijke-paden-en-herkomstlinks.md' }, { id: 'AC-7', requirement: 'Acceptatieomgeving na samenvoegen', priority: 'P1', source: '_bmad-output/backlog/story-geen-persoonlijke-paden-en-herkomstlinks.md' }]
---

# Traceability: Story 2: geen persoonlijke paden en herkomstlinks

## Gate Decision: CONCERNS

P0 100%, P1 100%, overall 100%. 1 requirement(s) are covered only by recorded live verification observed at 8232a9fdf36e4c3121b22e8f6b78ec8d0c386ddf. Live evidence is a point-in-time observation with no re-runnable artifact, so it is capped at CONCERNS.

Gemeten op commit `8232a9fdf36e4c3121b22e8f6b78ec8d0c386ddf`.

## Coverage Summary

| Priority | Covered | Total | Percentage |
|---|---|---|---|
| P0 | 0 | 0 | 100% |
| P1 | 5 | 5 | 100% |
| P2 | 2 | 2 | 100% |
| P3 | 0 | 0 | 100% |
| Totaal | 7 | 7 | 100% |

## Traceability Matrix

### AC-1 Geen persoonlijke thuismap (P1, FULL)

- test: `.github/tests/test_comment_hosts.py: test_ac1_no_tracked_file_names_a_personal_home`
- test: `.github/tests/test_comment_hosts.py: test_personal_home_is_seen_and_container_folders_pass`
- test: `.github/tests/test_comment_hosts.py: test_temporary_account_folder_is_seen`

### AC-2 Scripts blijven bruikbaar (P2, FULL)

- test: `.github/tests/test_comment_hosts.py: test_ac2_scripts_derive_the_repository_from_their_own_location`
- eenmalig: bash -n, node --check, json- en xml-controle zonder fouten; één shellscript met eval nagespeeld in een repopad met spaties

### AC-3 Herkomstgegevens van het model (P1, FULL)

- test: `.github/tests/test_comment_hosts.py: test_ac3_only_the_public_reference_keeps_its_address`
- test: `.github/tests/test_comment_hosts.py: test_ac3_reviewers_are_numbered_and_still_distinct`
- test: `.github/tests/test_comment_hosts.py: test_ac3_family_names_carry_no_brand`
- test: `.github/tests/test_comment_hosts.py: test_ac3_no_uuid_shaped_string_in_either_file`
- test: `.github/tests/test_comment_hosts.py: test_ac3_provenance_is_the_same_in_both_files`
- eenmalig: één op één omzetting, nummering in volgorde van eerste voorkomen, geschreven met de trainerinstellingen

### AC-4 Verder ongewijzigd (P1, FULL)

- test: `.github/tests/test_comment_hosts.py: test_ac2_manifest_checksum_matches_model`
- test: `.github/tests/test_comment_hosts.py: test_ac4_model_notes_name_the_shipped_checksum`
- test: apps/ml-service/tests/test_ghs_specialist.py: alle 134 gevallen
- eenmalig: vergelijking met origin/acc, alleen omgezette waarden en de controlesom verschillen; versie gelijk

### AC-5 Mediahost en bronopslag (P1, FULL)

- test: `.github/tests/test_comment_hosts.py: test_no_tracked_file_names_them`
- test: `.github/tests/test_comment_hosts.py: test_neutral_values_pass`

### AC-6 De bewaking houdt het zo (P2, FULL)

- test: `.github/tests/test_comment_hosts.py: test_every_shape_is_seen`
- test: `.github/tests/test_comment_hosts.py: test_bare_environment_host_is_seen`
- test: `.github/tests/test_comment_hosts.py: test_neutral_values_pass`
- test: `.github/tests/test_comment_hosts.py: test_personal_home_is_seen_and_container_folders_pass`
- CI draait deze bewaking op elke pull request

### AC-7 Acceptatieomgeving na samenvoegen (P1, FULL)

- live waarneming op 2026-12-05T20:24:43Z (alleen lezen): gezondheidscontrole 200, app en herkenningsdienst gezond op de samenvoegcommit, load_model() geeft versie ghs-glyph-v1-58a1db6819e8 en de controlesom van model.json klopt met manifest.json; vastgelegd in live-results-story-backlog--story-geen-persoonlijke-paden-en-herkomstlinks.json

## Gaps & Recommendations

- Niet volledig gedekt: geen.
- Prioriteiten zijn afgeleid met de prioriteitenmatrix; het verhaal noemt er geen.
- Buiten de verhaalgrens en nog aanwezig: een voornaam in lopende tekst en in twee bestandsnamen, en interne hostnamen van een andere vorm in oudere onderzoeksdocumenten. De oude waarden blijven in de git-historie.
- De bewaking toetst vormen, geen namenlijst: een merknaam in een ander modelveld dan de brongroep ziet ze niet.

## Uitvoering van de tests

- `python3 -m unittest discover -s .github/tests -p test_comment_hosts.py`: 23 geslaagd.
- Alle bewakingstests lokaal: 128 gedraaid, 1 mislukt omdat het typecontroleprogramma lokaal ontbreekt (CI heeft het wel).
- `pytest tests/test_ghs_specialist.py`: 134 geslaagd.
- Vóór de bouw: 19 tests met 24 mislukte controles (commit `f278bed`).
- CI op de pull request (run 47563082087) en na samenvoegen (runs 47564078339 en 47564078325): geslaagd; uitrol- en bouwtaken van de pull request zijn overgeslagen.

## Waiver Register Review

Geen register aanwezig.

## Next Actions

- Geen.
