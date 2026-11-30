# Keten en bestaande code (brownfield)

Alle verwijzingen zijn gelezen op `origin/acc` (logoRecognition `72110ed`, n8n `1618b23`, aiService `f78bf3f`, SyncTradeItemXml `6b51b85`) op 30-11-2026.

| Stap | Repo | Waar | Nu | Wat deze spec vraagt |
|---|---|---|---|---|
| 1. Herkennen | logoRecognition | `apps/ml-service/app/services/k4aa.py`: `TOP15` (r.45), `BRUIKBAAR` (r.67), `OMSCHRIJVING` (r.80), `SHEET_PATH` → `app/assets/k4aa/referentieblad.png`, uncertain-vlag (r.982) | TRIMAN ontbreekt in `TOP15`, in `OMSCHRIJVING` en op het blad. `RECYCLABLE_GENERAL_CLAIM` zegt "Triman: use ander". GREEN_DOT staat wel in `TOP15` maar niet in `BRUIKBAAR`. Het blad heeft een leeg vak (rij 5, kolom 4) | CAP-1, CAP-3 |
| 1a. Pins | logoRecognition | `apps/ml-service/tests/test_k4aa_atdd.py` (hashes INSTRUCTIE/DEEL, SCHEMA, blad; `len(TOP15)==17`; `BRUIKBAAR`), `apps/api/.../prod-compose-logo-env.atdd.test.ts` | Vastgepind op de spike | Bewust bijwerken, met commentaar `SPEC-triman-groene-punt` |
| 1b. Bevestiging | logoRecognition | SigLIP-regel (code bij top-3 soorten tegen actieve referenties) | TRIMAN 11 en GREEN_DOT 37 actieve referenties, allemaal met SigLIP2-embedding, op productie en ACC gelijk (`siglip.sql`) | Niets |
| 2. Doorgeven | n8n | `workflows/acc/ocr-product-data-extractor-upgrade.json`, knoop `Logo-herkenning toevoegen` | Zet `packagingMarkedLabelAccreditationCode` met de waarden van **alle** items (ook twijfelachtige) in `fields`, en een `_shadow['fg-symbols']`-regel per waarde met `confidence`. Geen twijfelinformatie. Verwijdert eerdere waarden van dit veld | CAP-4: twijfel meegeven, alleen voor dit veld (Nutri-Score is altijd twijfelachtig en moet blijven doorgaan) |
| 3. Poort | aiService | `src/processors/nutriScore.js` (patroon: schakelaar, drempel ≥ 0,9, waardecontrole, logcodes); aanroep `src/ai_data_processor.js:463`; `ignoredKeys` in `src/processors/basic.js:2175`; pad in `src/structure/preparedStructure.json:310` | `packagingMarkedLabelAccreditationCode` staat niet in `ignoredKeys` en gaat zonder poort via de algemene tak naar `ai.job.completed` | CAP-5: eigen poort naar het voorbeeld van `nutriScore.js` |
| 4. Schrijven | SyncTradeItemXml | `app/Services/PackagingMarkingModuleHandler.php::handle` | Zoekt `PackagingMarkingModule` met hoofdletter P en vindt het element daarom nooit. Bestaande codes worden dus niet verwijderd en nieuwe komen achteraan, met dubbelen als gevolg. De code is bedoeld om alle codes te vervangen | CAP-6: element goed vinden, geen dubbelen, bestaande codes houden, XSD-geldig |
| 5. Contract | aiService, SyncTradeItemXml, catalogService | `scripts/contracts/generate-ai-job-contract.js`, de vendored `ai-job-completed.contract.json` + `.contract-version`, en de pin in `AiLabelWhitelistContractTest` | Of `packagingMarkingModule` al op de whitelist staat, is niet gecontroleerd (UNVERIFIED) | Alleen bijwerken als het pad ontbreekt |

## Meetgegevens

- Toetsset: `~/logo-meetset-20261018/proef-detector/toets/uitslag.json`. Die bevat 352 bevestigde etiketten, met per keurmerk `aanwezig` of `afwezig`.
- Script: `_bmad-output/implementation-artifacts/investigations/keurmerken-acc-vs-productie-20261130/gd_triman.py`. "Gemeld" betekent dat er een item met die soort in de uitkomst staat. Fout = onterechte meldingen gedeeld door alle meldingen.
- Uitgangspunt voor de route k4aa:

| Keurmerk | Run 25-11 | Run 24-11 |
|---|---|---|
| Triman | 0/51 gevonden | 0/50 gevonden |
| Groene Punt | 30/42 gevonden (71%), 13/43 fout | 33/41 gevonden (80%), 12/45 fout |

- Van de 13 foute Groene Punten in run 25-11 staan er 10 op een etiket met Triman.
- Runmappen: `~/logo-meetset-20261018/nutriscore-k4aa-letterlezer-20261125/volledig/antwoorden` (run 25-11) en `~/logo-meetset-20261018/nutriscore-acc-k4aa-20261124` (run 24-11).
- ACC draait met `LOGO_SCAN_ROUTE=k4aa` in de app- en de ml-service-container (gemeten op 30-11).

## Productie

- Productie draait app `da38b144` met `LOGO_SCAN_ROUTE=k4aa` op `logo-detection.xxtract.com`.
- De release is vastgelegd in `scripts/deployment/production/check-production-config.py` (`RELEASE_SHA` en image-digests) en in `docker-compose.prod.yml`.
- Van de AI-service en SyncTradeItemXml is de productieversie niet gemeten (UNVERIFIED). Het manifest stelt die eerst vast.
