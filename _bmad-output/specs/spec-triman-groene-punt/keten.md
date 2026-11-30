# Keten en bestaande code (brownfield)

Alle verwijzingen zijn gelezen op 30-11-2026: logoRecognition `origin/acc-deploy` `72110ed` (sinds PR #46 inhoudelijk gelijk aan `origin/acc` `4cffaff`; release-commit getagd `release-r4-da38b144`), en op `origin/acc` van n8n `1618b23`, aiService `f78bf3f`, SyncTradeItemXml `6b51b85`). Herlezen 30-11 na CAP-4, CAP-5b en CAP-2: logoRecognition `origin/acc` `9d036c8`, n8n `9b82bd7`, aiService `23d3c9a`. De kolom "Nu" beschrijft de stand vóór deze spec; "Stand" eronder wat nu op `acc` staat.

| Stap | Repo | Waar | Nu | Wat deze spec vraagt |
|---|---|---|---|---|
| 1. Herkennen | logoRecognition | `apps/ml-service/app/services/k4aa.py`: `TOP15` (r.45), `BRUIKBAAR` (r.68), `OMSCHRIJVING` (r.80), `SHEET_PATH` → `app/assets/k4aa/referentieblad.png`, uncertain-vlag (r.987) | TRIMAN ontbreekt in `TOP15`, in `OMSCHRIJVING` en op het blad. `RECYCLABLE_GENERAL_CLAIM` zegt "Triman: use ander". GREEN_DOT staat wel in `TOP15` maar niet in `BRUIKBAAR`. Het blad heeft 4 rijen van 4 vakken, 15 gevuld; leeg vak rij 4, kolom 4 | CAP-1, CAP-3 |
| 1a. Pins | logoRecognition | `apps/ml-service/tests/test_k4aa_atdd.py` (hashes INSTRUCTIE/DEEL, SCHEMA, blad; `len(TOP15)==17`; `BRUIKBAAR`), `apps/api/.../prod-compose-logo-env.atdd.test.ts` | Vastgepind op de spike | Bewust bijwerken, met commentaar `SPEC-triman-groene-punt` |
| 1b. Bevestiging | logoRecognition | SigLIP-regel (code bij top-3 soorten tegen actieve referenties) | TRIMAN 11 en GREEN_DOT 37 actieve referenties, allemaal met SigLIP2-embedding, op productie en ACC gelijk (`siglip.sql`) | Niets |
| 2a. Doorgeven (subflow) | n8n | `workflows/acc/logo-recognition.json`, knoop `Blok teruggeven` (`filterItems`, jsCode r.39-55) @ `03c29cf` | Houdt alleen items met `soort` `NUTRISCORE_*` en laat `bewijs` weg. Geen keurmerk bereikt de hoofdflow (non-goal r.84 van `spec-logoherkenning-in-hoofdflow`). Correctie 30-11: deze rij ontbrak eerst | CAP-4: ook items met een gs1-regel voor `packagingMarkedLabelAccreditationCode` doorgeven, met alleen `bewijs.redenen`; verboden-sleuteltoets alleen voor `redenen` versoepelen |
| 2b. Doorgeven (hoofdflow) | n8n | `workflows/acc/ocr-product-data-extractor-upgrade.json`, knoop `Logo-herkenning toevoegen` | Haalt `packagingMarkedLabelAccreditationCode` altijd uit `fields` en zet alleen waarden uit logo-items terug, plus een `_shadow['fg-symbols']`-regel per (veld, waarde) met de hoogste `confidence`. Geen twijfelinformatie. Kreeg tot nu toe alleen Nutri-Score-items | CAP-4: per waarde `twijfel` in `_shadow` (`true` als een item met die waarde `twijfelachtig` draagt); niet zelf filteren. jsCode gelijk in drie kopieën: `workflows/acc/…`, `workflows/ocr-product-data-extractor-upgrade.json` en `workflows/acc/ocr-ai-controle-flow.json` (gegenereerd door `scripts/build-controle-flow.js`); de bestanden zelf verschillen terecht; fixtures `tests/logoherkenning-contract.test.js:175` |
| 3. Poort | aiService | `src/processors/nutriScore.js` (patroon: schakelaar, drempel ≥ 0,9, waardecontrole, logcodes); aanroep `src/ai_data_processor.js:463`; `ignoredKeys` in `src/processors/basic.js:2175`; pad in `src/structure/preparedStructure.json:310` | `packagingMarkedLabelAccreditationCode` staat niet in `ignoredKeys` en gaat zonder poort via de algemene tak naar `ai.job.completed`, ook voor de zeven bruikbare codes. Het geneste pad `fields.packagingMarkingModule` gaat ook ongecontroleerd door (`src/lookupVerifier.js:208-217` `extractSpecialistModules`). Status per product: `aiServiceAiData.processStatus` (`src/ai_data_processor.js:766`) | CAP-5: poort per waarde voor alle keurmerken, schakelaar `ACCREDITATION_FROM_LOGO_ENABLED` |
| 4. Schrijven | SyncTradeItemXml | `app/Services/PackagingMarkingModuleHandler.php::handle` | Zoekt `PackagingMarkingModule` met hoofdletter P en vindt het element daarom nooit. Bestaande codes worden dus niet verwijderd en nieuwe komen achteraan, met dubbelen als gevolg. De code is bedoeld om alle codes te vervangen, en voegt achteraan toe (`appendChild`, r.91) in plaats van op de XSD-plek. De handler wordt ook aangeroepen voor `requestType 'frontend'` (`XmlModuleUpdateService.php:85,140-152`); voorbeeld van een splitsing op `'ai'`: `HealthRelatedInformationModuleHandler.php:30` | CAP-6: bij `'ai'` alleen toevoegen zonder dubbelen op de XSD-plek; bij andere typen vervangen |
| 5. Contract | aiService, SyncTradeItemXml, catalogService | `scripts/contracts/generate-ai-job-contract.js`, de vendored `ai-job-completed.contract.json` + `.contract-version`, en de pin in `AiLabelWhitelistContractTest` | Het pad staat al op de whitelist: `generate-ai-job-contract.js:129`, SyncTradeItemXml `contract.json:115`, catalogService `AiLabelService.php:122` | Geen contractwijziging |

Stand op `acc` (30-11):

- **Stap 2a/2b (n8n `9b82bd7`, #200):** de subflow geeft keurmerk-items door met alleen `bewijs.redenen`; de hoofdflow zet per keurmerkwaarde `twijfel` in `_shadow` (alleen `twijfelachtig` telt; CAP-4b breidt uit).
- **Stap 3 (aiService `23d3c9a`, #302 en #305):** `packagingMarkedLabelAccreditationCode` staat in `ignoredKeys` (`basic.js:2177`). De poort zit in `src/processors/accreditationLogo.js` (`ACCREDITATION_CODES` r.11-19, nog zeven codes tot CAP-9); schakelaar uit laat platte codes vallen met `ACCREDITATION_SWITCH_OFF` (`ai_data_processor.js:536-543`). Het geneste pad gaat ongepoort door (`accreditationLogo.js:57-71`).
- **Stap 4 (SyncTradeItemXml `08029fe`):** CAP-6 staat op `acc`.

## Meetgegevens

- Toetsset: `~/logo-meetset-20261018/proef-detector/toets/uitslag.json`. Die bevat 352 bevestigde etiketten, met per keurmerk `aanwezig` of `afwezig`.
- Script: `_bmad-output/implementation-artifacts/investigations/keurmerken-acc-vs-productie-20261130/gd_triman.py`. Dat script telt alleen etiketten met een antwoord (noemer 42/41); CAP-2 telt vanaf nu op alle 352, zonder antwoord = niet gevonden. Zekerheid staat in `items[].zekerheid`, twijfel in `items[].bewijs.redenen`.
- Positieven in de toetsset: Groene Punt 45, Triman 53. Testmappen voor Friso: `~/Desktop/groene-punt-triman-testetiketten` (86 etiketten met een van beide) en `~/Desktop/groene-punt-triman-lijkende-etiketten` (48 zonder, met recyclingsymbool, kunststofcode of een eerdere foute melding).
- Uitgangspunt voor de route k4aa, op alle 352:

| Keurmerk | Run 25-11 gemeld | Run 25-11 zekerheid ≥ 0,9 | Run 24-11 gemeld | Run 24-11 zekerheid ≥ 0,9 |
|---|---|---|---|---|
| Triman | 0/53 | 0/53 | 0/53 | 0/53 |
| Groene Punt gevonden | 30/45 | 21/45 (47%) | 33/45 | 25/45 (56%) |
| Groene Punt fout | 13/43 | 1/22 | 12/45 | 0/25 |

- Van de 13 foute Groene Punten in run 25-11 staan er 10 op een etiket met Triman.
- Geen antwoord: 17 etiketten in run 25-11, 25 in run 24-11. Verschil tussen de runs bij "gemeld": ongeveer 9 punten; daarom twee runs.
- Runmappen: `~/logo-meetset-20261018/nutriscore-k4aa-letterlezer-20261125/volledig/antwoorden` (run 25-11) en `~/logo-meetset-20261018/nutriscore-acc-k4aa-20261124` (run 24-11).
- ACC draait met `LOGO_SCAN_ROUTE=k4aa` in de app- en de ml-service-container (gemeten op 30-11).

## Productie

- Productie draait app `da38b144` met `LOGO_SCAN_ROUTE=k4aa` op `logo-detection.xxtract.com`.
- De release is vastgelegd in `scripts/deployment/production/check-production-config.py` (`RELEASE_SHA` en image-digests) en in `docker-compose.prod.yml`.
- Van de AI-service en SyncTradeItemXml is de productieversie niet gemeten (UNVERIFIED). Het manifest stelt die eerst vast.
- Veilige volgorde (CAP-8): aiService (schakelaar uit) → SyncTradeItemXml → n8n-productieworkflow → logoRecognition → schakelaar aan.
