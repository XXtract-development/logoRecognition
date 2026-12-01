---
runScope: 'story'
runKey: 'story-fix-meetclient-slaap'
targetType: 'story'
targetId: 'fix-meetclient-slaap'
targetLabel: 'Meetclient blijft door bij slaap van de Mac'
coverageBasis: 'acceptance_criteria'
oracleResolutionMode: 'formal_requirements'
oracleGranularity: 'criteria'
oracleConfidence: 'medium'
oracleSources:
  - '_bmad-output/specs/spec-meetclient-slaap/SPEC.md (R1-R5, Done when 1-4)'
externalPointerStatus: 'not_used'
gateType: 'story'
---

# Traceability: meetclient blijft door bij slaap (story-fix-meetclient-slaap)

Oracle: de vijf requirements R1-R5 in de spec, elk met zijn "Gehaald als". Geen ticketboom: de stappen 1b-E (v7-ledgers, CLI-validatie) zijn niet doorlopen; de dekking is per requirement met de regels uit `checklist.md` beoordeeld.

Prioriteit: de spec geeft er geen op. Afgeleid (`inferred`): P0 voor de twee gevallen die dubbele metingen of stille gaten geven (R2 slaap, R4 dubbele scan); P1 voor de rest.

Testbestand: `scripts/test_nutriscore_measure.py`, 62 groen (`python3 -m pytest scripts/test_nutriscore_measure.py -q`). Geen aanroep naar ACC.

| Req | Prio (basis) | Tests | Niveau | Dekking | Opmerking |
|---|---|---|---|---|---|
| R1 caffeinate op macOS, gebonden aan dit proces | P1 (inferred) | `test_r1_macos_starts_caffeinate_bound_to_this_process`, `test_main_starts_wakker_once_before_the_run` | unit | FULL | Het effect (Mac blijft wakker) is niet getest; dat kan alleen op een Mac. Zie caveat C1. |
| R2 slaap is geen fout; zelfde scan | P0 (inferred) | `test_r2_sleep_between_polls_keeps_polling_the_same_scan`, `test_r2_no_clock_jump_gives_no_sleep_message` | unit (nepklok, wand- en monotone klok apart) | FULL | Aanname dat de monotone klok op macOS tijdens slaap stilstaat: zie caveat C1. |
| R3 soort bij elke status 0 | P1 (inferred) | `test_r3_status_zero_from_a_reset_connection_carries_its_kind`, `test_r3_dns_failure_kind_is_urlerror_gaierror`, `test_r3_non_json_2xx_kind_is_jsondecodeerror`, `test_r3_status_zero_record_in_a_run_has_the_kind` (versturen), `test_r3_status_zero_on_the_poll_deadline_carries_its_kind` (wachten) | unit + integratie | FULL | Beide paden die een status-0-record kunnen schrijven zijn getest. |
| R4 verloren antwoord: geen tweede scan | P0 (inferred) | `test_r4_lost_post_reply_is_not_posted_again` (4 varianten), `test_r4_only_safe_status_zero_kinds_are_posted_again`, `test_r4_nothing_sent_is_posted_again_once` (2), `test_r4_connection_refused_is_retried_because_nothing_was_sent`, `test_r4_scan_id_is_kept_on_disk_while_the_scan_is_pending`, `test_r4_saved_scan_id_is_polled_not_posted_again`, `test_r4_failed_scan_is_forgotten_so_the_next_run_sends_again`, `test_r4_unknown_scan_404_is_forgotten`, `test_r4_server_error_keeps_the_scan_id_for_the_next_run` | integratie (nepclient) | FULL | Alle gehaald-als-gevallen en de terminale toestanden zijn getest. |
| R5 afgeronde scans alsnog ophalen | P1 (inferred) | `test_r5_scan_finished_after_the_deadline_is_collected_at_the_end`, `test_r5_sweep_stops_after_a_status_zero_answer`, `test_refused_key_on_a_poll_stops_the_run` (geen verdere ophaling na geweigerde sleutel) | integratie (nepclient) | FULL | Het "stop na geweigerde sleutel"-deel is afgedekt doordat de uitzondering de hele run stopt. |

## Dekking

- P0: 2 van 2 FULL = 100%
- P1: 3 van 3 FULL = 100%
- Overall: 5 van 5 FULL = 100%

## Caveats (geen gate-effect, wel gemeld)

- C1 (aanname, niet live getest): dat `time.monotonic` op macOS tijdens slaap stilstaat, en dat `caffeinate -i -s -w` de Mac daadwerkelijk wakker houdt. De tests bewijzen de logica met een nepklok en de juiste argumenten, niet het gedrag van de Mac. Bewijs te leveren met `pmset sleepnow` tijdens een meting en de stderr-regel "slaap gedetecteerd" (niet op ACC uitvoeren zonder akkoord).
- C2: geen live bewijs op ACC. De skill-regel die een live-only dekking begrenst is niet van toepassing (er is geen live-record).
- C3: de tests dekken de vijf requirements op het niveau van het script met nepclients. Een end-to-end test tegen de echte dienst is buiten scope.
