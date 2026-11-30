---
run_key: story-spec-triman-groene-punt
oracleGranularity: criteria
coverageBasis: acceptance_criteria
oracleResolutionMode: formal_requirements
oracleConfidence: high
oracleSources:
  - _bmad-output/specs/spec-triman-groene-punt/SPEC.md:30-42
externalPointerStatus: not_used
gate_policy: {p0_required: 100, p1_target: 90, p1_minimum: 80, overall_minimum: 80, source: skill defaults}
scope: CAP-1 (CAP-2 en CAP-3 buiten deze trace)
working_tree: feat/k4aa-triman op 7aac445, niet gecommit
---

# Traceerbaarheid SPEC-triman-groene-punt CAP-1

**Beslissing: PASS** (P0 2/2 = 100%, P1 5/5 = 100%, totaal 7/7 = 100%)

Prioriteiten zijn afgeleid (`inferred`): de spec noemt er geen. P0 = wat de route onmogelijk maakt als het ontbreekt.

| ID | Criterium (SPEC.md) | Prioriteit | Toets(en) | Status |
|---|---|---|---|---|
| C1 | TRIMAN staat in de codelijst en het antwoordschema | P0 | `test_cap1_triman_in_top15_and_schema_enum` | PASS |
| C5 | Nagebootst modelantwoord met TRIMAN haalt de SigLIP-bevestiging met vaste embeddings | P0 | `test_cap1_siglip_gate_confirms_triman_with_fixed_embeddings`, `test_cap1_parse_keeps_a_triman_answer` | PASS |
| C2 | TRIMAN heeft een eigen omschrijving | P1 | `test_cap1_triman_has_its_own_description` | PASS |
| C3a | TRIMAN heeft een eigen vak op het blad (rij 4, kolom 4) | P1 | `test_cap1_reference_sheet_is_rebuilt_with_15_tiles_and_a_repo_builder`, `test_cap2_instruction_schema_sheet_and_model_equal_the_frozen_spike` (bladhash) | PASS |
| C3b | Bron vastgelegd; hash komt niet voor onder de toetsetiketten | P1 | `test_cap1_triman_source_image_is_pinned_by_hash`, `test_cap1_triman_source_is_not_among_the_352_toets_images` | PASS |
| C4 | De omschrijving van GREEN_DOT noemt het verschil met Triman | P1 | `test_cap1_green_dot_description_names_the_difference_with_triman` | PASS |
| P | Pins bijgewerkt met `SPEC-triman-groene-punt`; alle andere pins ongewijzigd groen | P1 | `test_cap2_instruction_schema_sheet_and_model_equal_the_frozen_spike`, `test_cap1_codelist_has_18_codes_with_nutriscore_d_and_e`, volledige gerichte set | PASS |
| X | RECYCLABLE_GENERAL_CLAIM noemt Triman niet meer (niet in SPEC, uit de rode stand) | P1 | `test_cap1_recyclable_claim_no_longer_mentions_triman` | PASS |

## Bewijs

- Run: `cd apps/ml-service && <mlvenv>/bin/python -m pytest tests/test_k4aa_atdd.py tests/test_k4aa_triman_atdd.py tests/test_k4aa_letterlezer_atdd.py tests/test_k4aa_nutriscore_de_atdd.py -q -p no:cacheprovider` → 119 passed, 0 failed, 0 skipped.
- Triman-bestand (8 tests): alle PASS (`-v`-run, zelfde commando).
- Bladwijziging (pixelvergelijking met `7aac445`): alleen de vrije cel gewijzigd, bbox x 1090–1348, y 898–1162; buiten de cel 0 pixels.
- Toetsmap: 1397 bestanden, 1206 unieke hashes. Alle 352 labels uit `uitslag.json` komen overeen met een bestandsstam in die map (352/352), dus de test dekt de 352 labels.

## Beperkingen (niet blokkerend)

1. Test 8 slaat over op een machine zonder de toetsmap. Hier draaide hij echt.
2. De SigLIP-test gebruikt vaste embeddings. Hij bewijst de poortlogica, niet dat het model Triman herkent; dat is CAP-2.
3. De bron is het GS1-gidsbeeld (112×108 px), twee keer vergroot op het blad. Kwaliteit voor de herkenning wordt in CAP-2 gemeten.
4. Het bouwscript zet Triman buiten de alfabetische volgorde, in de vrije cel. Dat is bewust, zodat de 15 andere cellen niet verschuiven.
5. De ledger- en CLI-validatie van de trace-skill is niet gedraaid: dit doel is een spec met criteria, geen ticket-tree-story.
