---
runScope: 'story'
runKey: 'story-backlog--story-neutrale-modelbestanden-en-oude-lijst'
workflowStatus: 'completed'
stepsCompleted: ['step-05-validate-and-complete']
lastStep: 'step-05-validate-and-complete'
lastSaved: '2026-12-05'
storyId: '1'
storyKey: 'backlog--story-neutrale-modelbestanden-en-oude-lijst'
storyFile: '_bmad-output/backlog/story-neutrale-modelbestanden-en-oude-lijst.md'
atddChecklistPath: '_bmad-output/test-artifacts/atdd/atdd-checklist-story-backlog--story-neutrale-modelbestanden-en-oude-lijst.md'
generatedTestFiles: ['.github/tests/test_comment_hosts.py']
test_mode: 'red'
test_operation: 'create'
auto_validate: true
auto_heal_failures: true
max_healing_iterations: 3
use_mcp_healing: true
healing_rounds_used: 0
---

# Acceptatietests (rood eerst)

Uitvoering: eigen runner (`python3 -m unittest`), tests staan actief (niet overgeslagen); de opdracht vraagt een rode run als bewijs. Geen E2E, geen herstelrondes.

## Rode run voor de bouw

`python3 -m unittest discover -s .github/tests -p 'test_comment_hosts.py' -v`: 15 tests, 7 mislukte controles (inclusief subtests), allemaal om het ontbrekende gedrag.

| Criterium | Test | Voor de bouw |
|---|---|---|
| 1 | `InternalNames.test_no_tracked_file_names_them` (uitzonderingen weg) | rood |
| 1 | `SpecialistArtifact.test_ac1_host_is_neutral` (2 bestanden) | rood |
| 1 | `PersonalPaths.test_ac1_no_file_under_apps_names_a_personal_home` | rood |
| 2 | eenmalige vergelijking met `origin/acc` (buiten de repo) | rood: 4 van 7 controles |
| 2 | `SpecialistArtifact.test_ac2_manifest_checksum_matches_model` | groen (bewaakt dat het zo blijft) |
| 3 | `OldFileList.test_ac3_no_tracked_file_holds_the_list` | rood |
| 3 | `OldFileList.test_ac3_overviews_no_longer_name_it` (2 bestanden) | rood |
| 4 | `SpecialistArtifact.test_ac4_model_notes_name_the_shipped_checksum` | groen; wordt rood zodra het model wijzigt zonder de toelichting. De zin over versie en bestand wordt in de review gelezen |
| 5 | geen test vooraf | handmatig na de uitrol |

## Aannames en risico

- De bestaande modeltests (`apps/ml-service/tests/test_ghs_specialist.py`) dekken "de herkenning werkt als daarvoor", samen met de vergelijking.
- Volgende stap: `bmad-build`.
