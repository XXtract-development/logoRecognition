---
runScope: 'story'
runKey: 'story-fix-meetclient-slaap'
testMode: 'red'
testEntry: 'bmad-tea-automate'
workflowStatus: 'green-pending-review'
stepsCompleted: ['step-01-preflight-and-context', 'step-02-generation-mode', 'step-03-test-strategy', 'step-04-generate-tests', 'step-05-build-green']
lastStep: 'step-05-build-green'
lastSaved: '2026-12-01'
storyKey: 'fix-meetclient-slaap'
storyFile: '_bmad-output/specs/spec-meetclient-slaap/SPEC.md'
---

# ATDD checklist: meetclient blijft door bij slaap

Bron: `_bmad-output/specs/spec-meetclient-slaap/SPEC.md` (R1-R5). Doel-bestand: `scripts/test_nutriscore_measure.py` (groep `r1_` t/m `r5_`).

## Afwijking van de standaard red-stand

De skill-standaard (Playwright/TypeScript, `test.skip()`-scaffolds, subagents 4a/4b) past niet op dit project: de client is een Python-script met pytest. Een rode test moet bovendien falen, niet overgeslagen worden. Daarom zijn de tests echte pytest-tests zonder `skip`. Er is geen E2E-laag (script, geen browser).

## Strategie en uitkomst

| Eis | Test(s) | Soort | Rood op oude code | Groen na wijziging |
|---|---|---|---|---|
| R1 caffeinate op macOS, gebonden aan dit proces | `test_r1_macos_starts_caffeinate_bound_to_this_process` | unit | ja | ja |
| R2 slaap is geen fout; zelfde scan | `test_r2_sleep_between_polls_keeps_polling_the_same_scan` | unit (nepklok, wandklok en monotone klok apart) | ja | ja |
| R3 soort bij status 0 (reset) | `test_r3_status_zero_from_a_reset_connection_carries_its_kind` | unit | ja | ja |
| R3 soort bij status 0 (DNS) | `test_r3_dns_failure_kind_is_urlerror_gaierror` | unit | ja | ja |
| R3 soort bij niet-JSON 2xx | `test_r3_non_json_2xx_kind_is_jsondecodeerror` | unit | ja | ja |
| R3 foutrecord met soort | `test_r3_status_zero_record_in_a_run_has_the_kind` | integratie (nepclient) | ja | ja |
| R4 verloren POST-antwoord: geen tweede POST | `test_r4_lost_post_reply_is_not_posted_again` | integratie | ja | ja |
| R4 POST opnieuw alleen bij whitelist (JSON-fout op 2xx: niet) | `test_r4_only_safe_status_zero_kinds_are_posted_again` | integratie | ja | ja |
| R4 weggeweigerde verbinding: wel opnieuw (bewaking) | `test_r4_connection_refused_is_retried_because_nothing_was_sent` | integratie | nee (bewaking) | ja |
| R4 scanId op schijf tijdens wachten | `test_r4_scan_id_is_kept_on_disk_while_the_scan_is_pending` | integratie | ja | ja |
| R4 bewaard scanId wordt gepolld, geen POST | `test_r4_saved_scan_id_is_polled_not_posted_again` | integratie | ja | ja |
| R4 mislukte scan wordt vergeten; volgende run stuurt opnieuw (bewaking) | `test_r4_failed_scan_is_forgotten_so_the_next_run_sends_again` | integratie | nee (bewaking) | ja |
| R4 404 op bewaard scanId: vergeten | `test_r4_unknown_scan_404_is_forgotten` | integratie | ja | ja |
| R5 ophalen aan het eind; sleutel niet in bestanden | `test_r5_scan_finished_after_the_deadline_is_collected_at_the_end` | integratie | ja | ja |

Geen enkele test roept ACC aan; alle netwerkaanroepen zijn nepfuncties of `_OPENER.open` gemockt.

## Rode run (oude code)

- Bestand: `_bmad-output/test-artifacts/atdd/meetclient-slaap-red-run.txt`
- Commando: `python3 -m pytest scripts/test_nutriscore_measure.py -v -k "r1_ or r2_ or r3_ or r4_ or r5_"`
- Uitkomst op de oude client (`origin/acc`, met de definitieve testfile): 18 rood, 5 groen. De 5 groene zijn bewakingen die bestaand gedrag vastleggen: verbinding geweigerd wordt opnieuw gestuurd (2 varianten), een mislukte scan wordt vergeten, en geen slaapmelding zonder klokentsprong; status 0 op de deadline krijgt een soort; de sweep stopt na een status 0.

## Groene run (na wijziging)

- Commando: `python3 -m pytest scripts/test_nutriscore_measure.py -q`
- Uitkomst: 62 groen (38 bestaande + 24 nieuwe), in ca. 8 s.
- Toegevoegd na de code-review: lost-POST voor 502/504/time-out-URLError (parametrized); opnieuw sturen bij DNS-fout; 5xx houdt het scanId; een geweigerde sleutel bij een poll stopt de run; `main()` start de wakker precies een keer; geen slaapmelding zonder klokentsprong; status 0 op de deadline krijgt een soort; de sweep stopt na een status 0.

## Open punten

- Open question (doorgegeven aan orchestrator): een POST waarvan het antwoord verloren gaat, levert een scan op die de client nooit kent. Zonder serverwijziging is die niet op te halen. De test R4 bewaakt alleen dat er niet opnieuw wordt gestuurd.
