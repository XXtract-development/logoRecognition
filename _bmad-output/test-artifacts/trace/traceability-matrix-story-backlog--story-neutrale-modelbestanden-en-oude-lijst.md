---
runScope: 'story'
runKey: 'story-backlog--story-neutrale-modelbestanden-en-oude-lijst'
targetType: 'story'
targetId: '1'
targetLabel: 'Story 1: neutrale modelbestanden en oude lijst'
workflowStatus: 'completed'
stepsCompleted: ['step-01-load-context', 'step-02-discover-tests', 'step-03-map-criteria', 'step-04-analyze-gaps', 'step-05-gate-decision']
lastStep: 'step-05-gate-decision'
lastSaved: '2026-12-05'
coverageBasis: 'acceptance_criteria'
oracleConfidence: 'high'
oracleResolutionMode: 'formal_requirements'
oracleSources: ['_bmad-output/backlog/story-neutrale-modelbestanden-en-oude-lijst.md']
externalPointerStatus: 'not_used'
oracleGranularity: 'criteria'
storyId: '1'
storyKey: 'backlog--story-neutrale-modelbestanden-en-oude-lijst'
ticketRef: '1 @ _bmad-output/backlog'
storyFile: '_bmad-output/backlog/story-neutrale-modelbestanden-en-oude-lijst.md'
oracleLedger: [{ id: 'AC-1', requirement: 'Modelbestanden neutraal', priority: 'P1', source: '_bmad-output/backlog/story-neutrale-modelbestanden-en-oude-lijst.md:23' }, { id: 'AC-2', requirement: 'Zelfde werking', priority: 'P1', source: '_bmad-output/backlog/story-neutrale-modelbestanden-en-oude-lijst.md:31' }, { id: 'AC-3', requirement: 'Oude bestandslijst weg', priority: 'P2', source: '_bmad-output/backlog/story-neutrale-modelbestanden-en-oude-lijst.md:39' }, { id: 'AC-4', requirement: 'Nieuwe controlesom vindbaar', priority: 'P3', source: '_bmad-output/backlog/story-neutrale-modelbestanden-en-oude-lijst.md:45' }, { id: 'AC-5', requirement: 'Acceptatieomgeving na samenvoegen', priority: 'P1', source: '_bmad-output/backlog/story-neutrale-modelbestanden-en-oude-lijst.md:50' }]
---

# Traceability: Story 1: neutrale modelbestanden en oude lijst

## Gate Decision: CONCERNS

P0 100%, P1 100%, overall 100%. 1 requirement(s) are covered only by recorded live verification observed at 0bf7ddc9c5493b2f78817462e3f232cbc2b35674. Live evidence is a point-in-time observation with no re-runnable artifact, so it is capped at CONCERNS.

Gemeten op commit `0bf7ddc9c5493b2f78817462e3f232cbc2b35674`.

## Coverage Summary

| Priority | Covered | Total | Percentage |
|---|---|---|---|
| P0 | 0 | 0 | 100% |
| P1 | 3 | 3 | 100% |
| P2 | 1 | 1 | 100% |
| P3 | 1 | 1 | 100% |
| Totaal | 5 | 5 | 100% |

## Traceability Matrix

### AC-1 Modelbestanden neutraal (P1, FULL)

- test: `.github/tests/test_comment_hosts.py: test_no_tracked_file_names_them`
- test: `.github/tests/test_comment_hosts.py: test_ac1_host_is_neutral`
- test: `.github/tests/test_comment_hosts.py: test_ac1_no_file_under_apps_names_a_personal_home`
- test: `.github/tests/test_comment_hosts.py: test_personal_home_is_seen_and_container_folders_pass`

### AC-2 Zelfde werking (P1, FULL)

- test: `.github/tests/test_comment_hosts.py: test_ac2_manifest_checksum_matches_model`
- test: `apps/ml-service/tests/test_ghs_specialist.py: alle 134 gevallen`
- eenmalige waarneming LIVE-AC2-compare: 7 of 7 checks passed: same keys, all but provenance equal, provenance and manifest equal apart from the two replacements and the checksum, version ghs-glyph-v1-58a1db6819e8 unchanged

### AC-3 Oude bestandslijst weg (P2, FULL)

- test: `.github/tests/test_comment_hosts.py: test_ac3_no_tracked_file_holds_the_list`
- test: `.github/tests/test_comment_hosts.py: test_ac3_overviews_no_longer_name_it`

### AC-4 Nieuwe controlesom vindbaar (P3, FULL)

- test: `.github/tests/test_comment_hosts.py: test_ac4_model_notes_name_the_shipped_checksum`

### AC-5 Acceptatieomgeving na samenvoegen (P1, FULL)

- eenmalige waarneming LIVE-AC5-acceptance: health endpoint 200 with status ok; app and ML containers healthy on image tag 0bf7ddc9; in the running ML container load_model() returns version ghs-glyph-v1-58a1db6819e8 and model.json has sha256 9ec46fd524279ca3af91fc0c3c94c12ddb00bb89d774265c1f5e27cdaa2179d8; no checksum error or traceback in the ML log of the last 5 minutes

## Gaps & Recommendations

- Niet volledig gedekt: geen.
- Prioriteiten zijn afgeleid met de prioriteitenmatrix; het verhaal noemt er geen.
- AC-2: de vergelijking met de vorige versie is bewust eenmalig, omdat een volgende training de gewichten mag wijzigen.

## Uitvoering van de tests

- `python3 -m unittest discover -s .github/tests -p test_comment_hosts.py`: 15 geslaagd.
- Volledige bewakingstests in de projectomgeving: 120 geslaagd.
- `pytest tests/test_ghs_specialist.py`: 134 geslaagd.
- Vóór de bouw: 15 tests met 7 mislukte controles (commit `47273f7`).
- CI op de pull request en na samenvoegen op `acc`: geslaagd (runs 47554863827, 47555689225, 47555689359).

## Waiver Register Review

Geen register aanwezig.

## Next Actions

- Geen.
