---
title: SPEC-deferred-cleanup-2
date: 2026-12-02
scope: apps/ml-service
sources: ["_bmad-output/implementation-artifacts/deferred-work.md"]
---

# SPEC-deferred-cleanup-2

## Why

Twee uitgestelde punten uit `deferred-work.md` spelen nog op `acc` (gemeten 2-12-2026 op `cf0826b`): de zoekfuncties op referentie-embeddings controleren de queryvector niet, en de orkestratie van het herstelscript voor RECYCLABLE-referenties heeft geen test. Geen van beide verandert gedrag voor gebruikers.

## Capabilities

**CAP-1 — Queryvector-guard.** `DatabaseService.find_similar_references`, `find_similar_references_by_codes` en `find_similar_logos` (`apps/ml-service/app/services/database.py`) weigeren een queryvector met een andere vorm dan `(settings.EMBEDDING_DIM,)` of met niet-eindige waarden (NaN/inf), met een `ValueError` die verwachte en gekregen vorm noemt (bv. `(512,)` vs `(1, 512)`) of "niet-eindig", vóór er een databaseverbinding wordt geopend. Invoer die niet naar float32 om te zetten is (lijst met tekst, objectdtype) geeft ook `ValueError`.
Success: nieuwe unit-test (fake connectie, geen database) is rood op `acc` en groen na de fix; geldige vectoren lopen ongewijzigd door (bestaande `test_ivfflat_probes_19_14.py` blijft groen); een test bewijst dat `get_connection` niet wordt betreden bij een foute vector. De bestaande lege-codelijst-uitzondering van `find_similar_references_by_codes` (geeft `[]`) blijft voorrang houden.

**CAP-2 — Test voor `restore_recyclable_refs.run()`.** Unit-test (mocks voor `model_manager`, `db_service`, `storage_service`; geen database) dekt: dry-run schrijft niets; apply telt restored / skip-load / skip-embed / skip-exists; REINDEX draait alleen bij restored>0 en een REINDEX-fout is niet fataal (resultaat 0); returncode 1 als er dode refs waren en er geen enkele hersteld én geen enkele al aanwezig was; 0 als alles al aanwezig was (geen REINDEX); 0 bij nul dode refs; dry-run geeft 0 en roept embedding/schrijven niet aan. Mocks staan op `app.ml.model_manager.model_manager`, `app.services.database.db_service`, `app.services.storage.storage_service` (run() importeert ze binnen de functie); tellingen worden uit de regel `Klaar — hersteld: N …` gelezen (capsys).
Success: tests groen op ongewijzigde `run()`; een bewuste mutatie (bv. REINDEX altijd aanroepen) maakt ze rood.

## Constraints

- Alleen `apps/ml-service`; geen migraties, triggers, seeders of databasewijzigingen.
- Tests draaien zonder echte database (`TEST_DATABASE_URL` ongezet; bewezen met de skip van de integratietest).
- Bewust niet in CAP-1: weigeren van een nulvector (pgvector geeft dan mogelijk NaN, dat de klem naar 1,0 trekt; INFERENCE, ongemeten). Genoteerd als open punt in `deferred-work.md`.
- Een `_write_ref`-fout in `run()` is buiten scope (geen gedefinieerd gedrag).
- CAP-2 wijzigt `restore_recyclable_refs.py` niet (alleen testbestand).

## Non-goals

`print`→`logger`, ivfflat-index/`lists`-tuning, probes-bovengrens, model-identiteitscheck, `get_siglip_references`-integratietest, alle andere open punten in `deferred-work.md`.

## Success signal

`pytest tests/unit` (ml-service) groen lokaal en in CI; `deferred-work.md` markeert beide punten **Opgelost**.
