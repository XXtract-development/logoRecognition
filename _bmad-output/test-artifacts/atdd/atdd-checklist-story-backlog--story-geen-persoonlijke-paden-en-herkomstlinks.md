---
runScope: 'story'
runKey: 'story-backlog--story-geen-persoonlijke-paden-en-herkomstlinks'
testMode: 'red'
testEntry: 'bmad-tea-automate'
workflowStatus: 'completed'
stepsCompleted: ['step-01-preflight-and-context', 'step-03-test-strategy', 'step-04-generate-tests', 'step-05-validate-and-complete']
lastStep: 'step-05-validate-and-complete'
lastSaved: '2026-12-05'
storyId: '2'
storyKey: 'backlog--story-geen-persoonlijke-paden-en-herkomstlinks'
storyFile: '_bmad-output/backlog/story-geen-persoonlijke-paden-en-herkomstlinks.md'
ticketRef: '2 @ _bmad-output/backlog'
generatedTestFiles: ['.github/tests/test_comment_hosts.py']
---

# Rode acceptatietests

Alle tests staan in de bestaande bewaking en zijn niet overgeslagen: de opdracht vraagt een rode run als bewijs.

| Criterium | Prioriteit | Test |
|---|---|---|
| AC-1 geen persoonlijke thuismap | P1 | `PersonalPaths` (twee tests) |
| AC-2 scripts blijven bruikbaar | P2 | `RelocatedScripts` |
| AC-3 herkomstgegevens | P1 | `ModelProvenance` (drie tests) |
| AC-4 verder ongewijzigd | P1 | `SpecialistArtifact` plus eenmalige vergelijking met `origin/acc` na de bouw |
| AC-5 mediahost en bronopslag | P1 | `InternalNames.test_no_tracked_file_names_them` |
| AC-6 bewaking | P1 | `InternalNames` en `PersonalPaths`, vormtests met opgebouwde voorbeelden |
| AC-7 acceptatieomgeving | P1 | eenmalige waarneming na uitrol |

## Rode run

`python3 -m unittest discover -s .github/tests -p test_comment_hosts.py`: 19 tests, 24 mislukte controles (waarvan 17 per script in AC-2).

## Handoff

Bouwer: `bmad-build` op het storybestand hierboven. Deze run veranderde geen ticket- of planstatus.
