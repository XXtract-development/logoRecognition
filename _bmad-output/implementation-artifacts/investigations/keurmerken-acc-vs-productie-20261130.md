---
title: Keurmerken op ACC tegenover productie
datum: 2026-11-30
auteur: Claude (sessie met Friso)
status: tussenstand
vraag: Welke keurmerken herkent ACC die productie nog niet herkent, en wat vraagt het om die naar productie te brengen?
---

# Keurmerken op ACC tegenover productie (30-11-2026)

> [!warning] Uitkomst
> ACC heeft **geen** keurmerken die productie nog niet heeft. Beide omgevingen kennen dezelfde 41
> keurmerken en dezelfde 604 voorbeeldbeelden. Op ACC zijn sinds de productie-overgang van 6 oktober
> alleen twee voorbeeldbeelden **uitgezet**, en die staan op productie nog aan. Sinds 26 augustus is
> op geen van beide omgevingen een voorbeeldbeeld bijgekomen.

## Wat er draait

| | Productie | ACC |
|---|---|---|
| Coolify-resource | `f048gs04scoksggw0okw4oo0` (Banana) | `qsookwow8koko0kwg00g0cwk` (Vanilla) |
| Appversie | `da38b144` (in de lucht sinds ±27-11) | `72110ed` |
| Code-verschil | — | alleen configuratie: #44 zet de releasecommit en image-digests vast, #42 en #43 zijn instellingen. Geen herkenningscode |

VERIFIED (30-11, ±10:50 UTC): `docker ps` op `banana` en `vanilla` toont de image-tags hierboven.
VERIFIED: `git log origin/acc..origin/acc-deploy` geeft alleen #42, #43 en #44.
INFERENCE: #43 (eigen sleutelinstellingen voor de letterlezer) zit al in `da38b144`, dus productie en
ACC draaien dezelfde herkenningscode.

## Keurmerken en voorbeeldbeelden

| Meting | Productie | ACC |
|---|---|---|
| Keurmerken (`logos`, alle actief) | 41 | 41 |
| Voorbeeldbeelden (`reference_logos`) | 604 | 604 |
| waarvan actief | 542 | 540 |
| met embedding | 542 | 540 |
| Laatste voorbeeldbeeld toegevoegd | 26-08-2026 | 26-08-2026 |
| Kandidaten die op beoordeling wachten (`reference_candidates`) | 0 | 9 |
| Gold-set-regels | 900 | 900 |

VERIFIED: de complete lijst (code, variant, actief, opslagpad) is regel voor regel vergeleken.
VERIFIED: de lijst keurmerken (`logos`) is op beide omgevingen gelijk.

Er zijn precies twee verschillen, allebei op ACC uitgezet:

- `DO_NOT_DRINK_AND_DRIVE_WARNING`, variant `review:20_2_DO_NOT_DRINK_AND_DRIVE_WARNING__42_41_415.png`
- `RECYCLABLE_GENERAL_CLAIM`, variant `auto-788eeea6-4`

Per code staan 68 combinaties van veld en code in `prod_per_code.txt` en `acc_per_code.txt`. Op
productie zijn 4 velden gevuld:

| Veld | Wat erin staat |
|---|---|
| Keurmerken (`PackagingMarkedLabelAccreditationCode`) | onder meer EU-bio, Beter Leven 1 en 2 ster, MSC, ASC, FSC, Rainforest Alliance, Groene Punt, Triman, Weidemelk, V-label, Fairtrade |
| Nutri-Score A–E (`NutritionalScore`) | 5 codes |
| Gebruiks- en waarschuwingssymbolen (`EU_consumerUsageLabelCodeList`) | AISE 1–13, zwangerschap, 18+, niet drinken en rijden |
| Dieet (`DietTypeCode`) | glutenvrij, halal, lactosevrij, vegan |

## Hoe gemeten (herbruikbaar)

Alle queries draaien alleen-lezen: op productie met `psql`, op ACC in een `READ ONLY` transactie via
`run_sql.py` (psycopg2 in de ml-service-container, omdat de ACC-database op Cherry staat zonder
docker). De bestanden staan in [keurmerken-acc-vs-productie-20261130/](keurmerken-acc-vs-productie-20261130/).

```sql
-- per code: actief, inactief, met embedding (per_code.sql)
SELECT r.field_type, r.t3777_code,
       count(*) FILTER (WHERE r.active) AS actief,
       count(*) FILTER (WHERE NOT r.active) AS inactief,
       count(DISTINCT e.reference_logo_id) FILTER (WHERE r.active) AS actief_met_embedding,
       min(r.created_at)::date AS eerste, max(r.created_at)::date AS laatste
FROM reference_logos r LEFT JOIN reference_embeddings e ON e.reference_logo_id = r.id
GROUP BY 1,2 ORDER BY 1,2;
-- volledige lijst voor de diff (reflist.sql)
SELECT t3777_code, variant_label, active, storage_path FROM reference_logos ORDER BY 1,2;
```

```bash
# productie
ssh banana "docker exec -i f048gs04scoksggw0okw4oo0-postgres-1 sh -c 'psql -U \$POSTGRES_USER -d logo_recognition_production -A -F\"|\" -P footer=off'" < per_code.sql
# ACC (alleen-lezen transactie)
ssh vanilla "docker exec -i ml-service-qsookwow8koko0kwg00g0cwk-160848117339 python -c \"<inhoud run_sql.py>\"" < per_code.sql
```

## Waar "nieuwe keurmerken" dan wel zitten (INFERENCE, nog niet gemeten)

- **Nutri-Score-letterlezer: staat al aan op productie.** Die herkent geen nieuw keurmerk, maar leest
  de letter beter. VERIFIED 30-11: `printenv LOGO_SCAN_ROUTE` in `f048gs04scoksggw0okw4oo0-app-1` geeft
  `k4aa`. De notitie "Productie: uit" in `docs/04-deployment/logo-scan-route-k4aa.md` (25-11) is dus
  achterhaald.
- **Proef met het getrainde model** (roadmapstap 3, tak `spike/proef-ronde9`): die staat niet op ACC
  en niet op productie.
- **GHS-werk** `09d0157` (tak `codex/ghs-dense-symbol-training`): staat niet op `acc-deploy`.
- **9 kandidaat-voorbeeldbeelden op ACC:** geen openstaand werk. Ze zijn allemaal op 08-07-2026
  afgehandeld: 5 gepromoveerd en gekoppeld, 4 afgewezen (`acc_candidates.txt`).

## Triman en Groene Punt op productie (vraag Friso, 30-11)

> [!warning] Uitkomst
> Beide keurmerken staan al in de voorbeeldbibliotheek van productie: Triman met 11 en Groene Punt met
> 37 actieve voorbeeldbeelden. Toch levert productie ze niet bruikbaar:
> - **Triman: 0% gevonden.** De letterlezer-route die op productie aan staat, kan Triman niet melden.
> - **Groene Punt: 71–80% gevonden, maar 27–30% van de meldingen is fout.** Alle meldingen zijn
>   bovendien gemarkeerd als "twijfelachtig".
>
> Friso's eis is minstens 80% gevonden en hoogstens 10% fout. Geen van beide haalt die.

### Waarom: de code (VERIFIED @ 72110ed; dezelfde code als productie `da38b144`)

- `apps/ml-service/app/services/k4aa.py:45-63` (`TOP15`): de 17 codes die de route mag melden.
  `GREEN_DOT` staat erin, `TRIMAN` niet.
- `apps/ml-service/app/services/k4aa.py:65-75` (`BRUIKBAAR`): de codes die zonder twijfelvlag
  mogen worden uitgegeven. `GREEN_DOT` staat er niet in, dus elke Groene Punt komt als
  "twijfelachtig" terug.
- `apps/api/src/services/gs1-mapping.json:434` (GREEN_DOT) en `:876` (TRIMAN): de opnamestand is voor
  beide `voorstel`, besloten op 06-10-2026. Een stand `automatisch` is er voor geen van beide.
- `apps/ml-service/app/services/queue_harvest.py:75`: Triman staat standaard uitgesloten van het
  aanvullen van de wachtrij (`HARVEST_EXCLUDE_CODES`), omdat de wachtrij er anders mee volloopt.

### Meting op de 352 bevestigde etiketten

Bron: de toetsset `~/logo-meetset-20261018/proef-detector/toets/uitslag.json`, met per etiket een
door een mens bevestigde aanwezig/afwezig per keurmerk. Script:
[gd_triman.py](keurmerken-acc-vs-productie-20261130/gd_triman.py). Telling: een etiket telt als
"gemeld" als de uitkomst een item met die soort bevat; "fout" = onterechte meldingen gedeeld door
alle meldingen.

| Run (ACC, route k4aa) | Keurmerk | Gevonden | Fout (van de meldingen) | Zonder twijfelvlag | Geen antwoord |
|---|---|---|---|---|---|
| 25-11 letterlezer (`…/nutriscore-k4aa-letterlezer-20261125/volledig/antwoorden`) | Groene Punt | 30/42 = 71% | 13/43 = 30% | 0 | 17 |
| 24-11 (`…/nutriscore-acc-k4aa-20261124`) | Groene Punt | 33/41 = 80% | 12/45 = 27% | 0 | 25 |
| 25-11 | Triman | 0/51 = 0% | — | 0 | 17 |
| 24-11 | Triman | 0/50 = 0% | — | 0 | 25 |

VERIFIED: de twee runs zijn onafhankelijk gedraaid en geven hetzelfde beeld.
VERIFIED: Triman 0% klopt met de code, want het staat niet in `TOP15`. Ook bevat geen enkel
antwoordbestand van de run van 25-11 het woord `TRIMAN` (`grep -l TRIMAN *.json | wc -l` = 0).

```bash
python3 -I gd_triman.py ~/logo-meetset-20261018/proef-detector/toets/uitslag.json \
  ~/logo-meetset-20261018/nutriscore-k4aa-letterlezer-20261125/volledig/antwoorden
```

INFERENCE: om Triman te kunnen melden is meer nodig dan de code aan `TOP15` toevoegen. De route
gebruikt per code een omschrijving (`OMSCHRIJVING`, `k4aa.py:77`) en een referentieblad
(`assets/k4aa/referentieblad.png`). Of Triman op dat blad staat, is niet gecontroleerd.
