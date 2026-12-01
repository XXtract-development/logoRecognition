---
titel: CAP-7 manifest — bewijs op ACC (keurmerk uit logo in de XML)
spec: _bmad-output/specs/spec-triman-groene-punt/SPEC.md (CAP-7)
datum: 2026-11-30
gemeten: 2026-11-30 20:45–21:30Z, alleen lezen
status: concept, wacht op akkoord Friso
uitgevoerd: niets (geen schrijfactie, geen uitrol, geen klik)
---

# CAP-7 manifest: bewijs op ACC

Doel: op ACC aantonen dat een zeker herkend keurmerk uit het etiketbeeld precies één keer in de XML komt, dat een
twijfelachtige Groene Punt er niet via de AI-run in komt, en dat tekst-keurmerken niet veranderen. Daarna gaat de
schakelaar weer uit.

> [!warning] Niets in dit document is uitgevoerd
> Elke stap hieronder is een schrijfactie op ACC of een uitrol. Eén akkoord geldt voor één stap.
> Volgorde is vast: stap 1 levert de stopcriteria voor stap 3 en 4.

## 0. Vooraf gemeten (30-11, 20:45–21:30Z)

### Versies en schakelaars

| Onderdeel | Gemeten | Bron |
|---|---|---|
| logoRecognition app + ml-service | image `fa10bc6` (alleen spec-tekst boven op `f8317fc`); route `k4aa`; BRUIKBAAR = BETER_LEVEN_1_STER, FOREST_STEWARDSHIP_COUNCIL_MIX, MARINE_STEWARDSHIP_COUNCIL_LABEL, RAINFOREST_ALLIANCE_PEOPLE_NATURE, WEIDEMELK | VERIFIED: `docker exec ml-service-qsookwow8koko0kwg00g0cwk-… python -c 'from app.services.k4aa import BRUIKBAAR…'`; `git diff --stat f8317fc fa10bc6` = 2 spec-bestanden |
| aiService ACC | image `b3c396a`, `NODE_ENV=acceptance` | VERIFIED: `docker inspect` op `ai-service-rkgoo0c0wcsgsww0w8s0cwk4-203026543731` |
| Schakelaar `ACCREDITATION_FROM_LOGO_ENABLED` | afwezig = uit | VERIFIED: `printenv` in de container |
| Schakelaar `NUTRISCORE_FROM_LOGO_ENABLED` | `true` | VERIFIED: `printenv` in de container |
| SyncTradeItemXml ACC | `357d4bf` (#93), bevat `08029fe` (CAP-6) | VERIFIED: `git merge-base --is-ancestor 08029fe 357d4bf` |
| n8n ACC | tak `acc` op `48b1568` (CAP-4b); `logoRecognitionEnabled.acc = true` voor hoofdflow en controleflow | VERIFIED: `git show origin/acc:environments.json` |
| Laatste run logo-subflow `IpyE7XNINohYFrMM` | 30-11 15:42Z; geen run na CAP-4 (18:36Z) of CAP-4b | VERIFIED: n8n executions-lijst (7 runs sinds 27-11) |
| Laatste run hoofdflow `TGnP6K4PXkWp6mBF6RD11` | 30-11 14:11Z | VERIFIED: n8n executions-lijst |

> [!warning] Afwijking van de "bekende stand"
> logoRecognition draait `fa10bc6` (niet `f8317fc`) en SyncTradeItemXml `357d4bf` (niet `08029fe`). INFERENCE: geen
> codeverschil dat CAP-7 raakt (fa10bc6 is alleen spec-tekst; 357d4bf bevat 08029fe plus twee losse PR's).

### Gekozen producten

**Hoofdproduct Weidemelk: `8710624010003-08718989069995-528`**

- Meetset: WEIDEMELK in run 1 en run 2 zeker (0,975 / 0,974), geen twijfelreden, waarheid "aanwezig". VERIFIED: `~/logo-meetset-20261018/triman-groene-punt-2026-11-30-run{1,2}/8710624010003-08718989069995-528.json` en `proef-detector/toets/uitslag.json`.
- Huidige XML: geen enkele `packagingMarkedLabelAccreditationCode`, md5 `23324c7c9708bba87d9f3de0f062c11a`. VERIFIED twee methodes: catalogService `GET /tradeItemXml/{id}` en Mongo `application.tradeItems` op `_id`.
- Opgeslagen AI-data: `aiServiceAiData` id 5289, `processStatus = pending` (28-10 09:38), geen WEIDEMELK in `json` of `processedJson`, geen geneste `fields.packagingMarkingModule`, geen plat keurmerkveld, geen logoblok. VERIFIED: MySQL-query Q1 en `JSON_SEARCH`.
- ACC-beeld bestaat: OCR-log status 000, 28-10 09:38Z, `.../08718989069995.jpg/08718989069995_converted-0.png`. VERIFIED: query Q3.
- LABEL-service `readyforprocessing`, dus SyncTradeItemXml slaat hem niet over (overslaan gebeurt bij processed/validated/delivered). VERIFIED: query Q4 en `XmlModuleUpdateService.php` r.88-99.
- Bijvangst: in de meetset ook FSC_MIX 0,886 zonder twijfel (onder de drempel 0,9, dus moet afvallen met `ACCREDITATION_BELOW_THRESHOLD`) en NUTRISCORE_C 0,905 met twijfel.

**Reserves Weidemelk** (alle: XML zonder keurmerkcode, ACC-beeld aanwezig, LABEL `readyforprocessing`, VERIFIED op dezelfde manier):

| Product | Meetset run1 / run2 | AI-status | XML md5 |
|---|---|---|---|
| `8710624010003-08718989753993-528` | 0,977 / 0,966 | pending (id 5288) | `e1adff1def4c68da74b707653a47dc22` |
| `8710624010003-08718989754013-528` | 0,967 / 0,967 | pending (id 5293); OCR-beeld is `_converted-0_ocr.jpg` | `48482340af7167b32339748a9e4b713c` |
| `8710624010003-08718989088286-528` | 0,977 / 0,977 | processed (id 4408) | `0769c11a6db4b8414d16ddfc5789dae8` |

**Groene Punt (twijfel): `8710267000027-08713969801442-528`** (voorkeur) of `8710552001005-03059946240633-528`

- Beide: GREEN_DOT in run 1 en 2 met `twijfelachtig` (0,885/0,879 resp. 0,930/0,855), waarheid "aanwezig". VERIFIED: meetset-json.
- Beide hebben GREEN_DOT **al** in de XML (leveranciersgegevens). VERIFIED via catalogService: 801442 = `ICADA,BDIH_LOGO,FOREST_STEWARDSHIP_COUNCIL_MIX,GREEN_DOT`; 240633 = `GREEN_DOT`.
- 801442: LABEL `readyforprocessing`. Bonus: FSC_MIX zeker (0,927/0,949, geen twijfel) en staat al in de XML → test meteen "niet dubbel".
- 240633: geen LABEL-rij. Let op: Mongo toont hier `[TRIMAN]`, de XML `GREEN_DOT`; de XML is leidend.

> [!warning] Geen kandidaat met Groene Punt zonder Groene Punt in de XML
> Van de 35 meetset-producten met twijfel-GREEN_DOT staan er 12 met XML op ACC; al die XML's bevatten GREEN_DOT al.
> "Komt niet in de XML" wordt daarom bewezen met wat de AI-run doorstuurt (het 203-bericht) en het 402-afvallog,
> plus: aantal GREEN_DOT in de XML blijft 1. VERIFIED: catalogService-lezing van alle 99 kandidaten (12 OK, 87 "geen trade item" of "bestand niet gevonden").

> [!warning] Groene Punt valt af als "niet toegestaan", niet als "twijfel"
> Sinds CAP-9 staat GREEN_DOT niet in de toegestane lijst. De poort toetst eerst die lijst
> (`accreditationLogo.js` r.41), dus de reden in het log wordt `ACCREDITATION_NOT_ALLOWED`. Daarmee bewijst deze stap
> "twijfelachtige Groene Punt komt niet in de XML", maar niet specifiek de twijfelregel. De twijfelregel is alleen
> live te zien bij een toegestane code met twijfel; daar is in de meetset geen geschikte ACC-kandidaat voor gezocht.

> [!warning] Geen ACC-beeld bekend voor de Groene Punt-kandidaten
> Voor 801442 en 240633: 0 regels in `aiServiceLogs` en geen `aiServiceAiData`. VERIFIED (query Q5). Of er een beeld
> in de ACC-mediadatabase staat is niet gemeten (UNVERIFIED, zie onderaan). Zonder beeld kan stap 1 voor die producten niet.

**Tekst-keurmerk in het geneste veld: geen echt product op ACC**

- In heel ACC `aiServiceAiData` (1194 rijen) heeft precies één rij `fields.packagingMarkingModule`: het testproduct `9999999999999-00000000009998-528` (id 1208, pending, 21-06, geneste waarde `EU_ORGANIC_FARMING`). Het staat niet in Mongo. VERIFIED: query Q6 en Mongo-lezing op `_id`.
- De string `packagingMarkingModule` komt nergens voor in n8n `workflows/`, `lib/`, `scripts/` op acc. VERIFIED: `git grep`.
- INFERENCE: de huidige n8n-extractie maakt het geneste tekstpad nooit aan; de keurmerken die al in XML's staan komen van leveranciers of GS1, niet uit AI-tekst.

## Herbruikbare queries

MySQL (ACC aiService-database, alleen lezen; runner zet `SET SESSION TRANSACTION READ ONLY` en eindigt met ROLLBACK):

```sql
-- Q1 opgeslagen AI-data van een product
SELECT id, tradeitemId, processStatus, updated_at,
       JSON_EXTRACT(json,'$.fields.packagingMarkedLabelAccreditationCode') AS plat,
       JSON_EXTRACT(json,'$._shadow."fg-symbols"')                       AS schaduw,
       JSON_EXTRACT(json,'$.fields.packagingMarkingModule')               AS genest,
       JSON_EXTRACT(json,'$._meta.logoRecognition')                       AS logoblok
FROM aiServiceAiData WHERE tradeitemId = '8710624010003-08718989069995-528';

-- Q2 logregels van een product (100/101 opslag, 203 in wachtrij, 204 SyncTradeItemXml, 205 overgeslagen, 402 poort, 500/900 fout)
SELECT id, status, created_at, LEFT(details, 600) AS details
FROM aiServiceLogs
WHERE informationProvider='8710624010003' AND globalTradeItemNumber='08718989069995' AND targetMarket='528'
ORDER BY id DESC LIMIT 15;

-- Q3 welk beeld de OCR gebruikte
SELECT id, created_at, REGEXP_SUBSTR(details,'"image_path":"[^"]+') AS beeld
FROM aiServiceLogs
WHERE informationProvider='8710624010003' AND globalTradeItemNumber='08718989069995' AND targetMarket='528' AND status='000'
ORDER BY id DESC LIMIT 2;

-- Q4 LABEL-servicestatus (de actuele rij is de hoogste id)
SELECT t.informationProvider, t.globalTradeItemNumber, s.id, s.serviceStatus
FROM tradeItem t JOIN tradeItemServices s ON s.id_tradeItem = t.id AND s.serviceCode='LABEL'
WHERE t.informationProvider='8710624010003' AND t.globalTradeItemNumber='08718989069995' AND t.targetMarket='528'
ORDER BY s.id;

-- Q5 heeft een product ooit AI-logregels
SELECT COUNT(*) FROM aiServiceLogs WHERE informationProvider='8710267000027' AND globalTradeItemNumber='08713969801442';

-- Q6 rijen met het geneste tekstpad
SELECT id, tradeitemId, processStatus FROM aiServiceAiData
WHERE JSON_CONTAINS_PATH(json,'one','$.fields.packagingMarkingModule') LIMIT 5;

-- Q7 aantal keer WEIDEMELK in het laatste 203-bericht (wat naar SyncTradeItemXml ging)
SELECT id, created_at,
       (LENGTH(details) - LENGTH(REPLACE(details,'"WEIDEMELK"',''))) / LENGTH('"WEIDEMELK"') AS aantal_weidemelk,
       (LENGTH(details) - LENGTH(REPLACE(details,'"GREEN_DOT"',''))) / LENGTH('"GREEN_DOT"') AS aantal_green_dot
FROM aiServiceLogs
WHERE informationProvider='8710624010003' AND globalTradeItemNumber='08718989069995' AND targetMarket='528' AND status='203'
ORDER BY id DESC LIMIT 2;
```

Hoe gedraaid: `ro.js` (mysql2 uit de container, `DB_URI` uit de containeromgeving, nooit geprint) via
`ssh vanilla "docker exec -i -e Q=<base64 {sql,params}> ai-service-rkgoo0c0wcsgsww0w8s0cwk4-<id> node -"`.
Kopie: scratchpad `q/ro.js` en `q/run.sh`.

XML lezen (tweede methode naast Mongo; alleen GET), in de SyncTradeItemXml-container `p4wsk4sws00kkwo8sscgo40w-…`:

```php
// php artisan tinker <bestand>
$x = app(App\Extern\CatalogService::class)->getXmlContent('8710624010003-08718989069995-528');
preg_match_all('#<packagingMarkedLabelAccreditationCode>([^<]*)<#', $x, $m);
echo md5($x), ' ', implode(',', $m[1]), PHP_EOL;
```

Mongo ACC (`application.tradeItems`, alleen op `_id`):

```js
db.tradeItems.aggregate([
  { $match: { _id: { $in: ["8710624010003-08718989069995-528"] } } },
  { $project: { _id: 1, gen: "$meta.generatedAt", codes: { $function: {
      body: "function(m){var out=[];function w(o){if(Array.isArray(o)){o.forEach(w);return;} if(o&&typeof o==='object'){ if(o.meta&&o.meta.gdsn==='packagingMarkedLabelAccreditationCode'&&('value' in o)){out.push(o.value);} for(var k in o){ if(k!=='meta') w(o[k]); } } } w(m); return out;}",
      args: ["$packagingMarkingModule"], lang: "js" } } } }
])
```

Gemeten `meta.generatedAt` vooraf: 069995 = `2026-04-01T11:11:49+02:00`; 088286 = `2026-09-10T12:08:15+02:00`.

## Stappen

### Stap 1 — Verse extractie (beeld → OCR → n8n met logo → opslag)

- **Waarom:** de klik in het AI-paneel draait n8n en de logoherkenning niet opnieuw; hij verwerkt de opgeslagen `aiServiceAiData.json`. Die is van 28-10, van vóór CAP-4/4b, en bevat geen logo-uitkomst. VERIFIED: `routes/api/test/processAiRow.js` en `src/ai_data_processor.js`.
- **Wat / waar:** een nieuwe OCR-opdracht voor het hoofdproduct (en het Groene Punt-product als dat een ACC-beeld heeft).
- **Letterlijk (open besluit, één van twee):**
  - a. Friso uploadt het etiket opnieuw in MyXXtract-ACC (route niet geverifieerd).
  - b. In de aipipeline-container op ACC: `node manual-pipeline-trigger.js 8710624010003 08718989069995 528 08718989069995.jpg`. Dit zoekt het bestand op in de mediadatabase en zet `ocr.job.created` op exchange `xxtract.pipeline`.
- **Verwachte terugmelding:**
  - n8n: nieuwe runs van `TGnP6K4PXkWp6mBF6RD11` en `IpyE7XNINohYFrMM` (n8n executions-lijst).
  - Q2: nieuwe 100 en 101.
  - Q1: plat veld bevat `WEIDEMELK`; schaduwrij WEIDEMELK met `twijfel: false` en `confidence ≥ 0,9`; logoblok `status: ok`; `genest` is leeg of zonder WEIDEMELK.
  - `processStatus = pending`.
- **Stopcriterium:** is WEIDEMELK afwezig, `twijfel: true`, onder 0,9, of staat WEIDEMELK in het geneste veld → niet doorgaan, naar reserve. Het ACC-beeld kan afwijken van het meetsetbeeld (meetset komt van productie-media). INFERENCE.
- **Terugdraaien:** niet nodig voor de XML (er gaat nog niets naar de XML). De `aiServiceAiData`-rij is wel overschreven met de nieuwe extractie; de oude versie is niet terug te zetten (staat niet in een reservekopie).

### Stap 2 — Schakelaar aan

- **Wat / waar:** Coolify, app `rkgoo0c0wcsgsww0w8s0cwk4` (aiService ACC).
- **Letterlijk:** omgevingsvariabele `ACCREDITATION_FROM_LOGO_ENABLED=true` toevoegen (geen buildtime), daarna uitrol. Container-actie: akkoord Friso nodig.
- **Verwachte terugmelding:** nieuwe container draait image `b3c396a`, `printenv ACCREDITATION_FROM_LOGO_ENABLED` = `true`, `NUTRISCORE_FROM_LOGO_ENABLED` nog `true`, container healthy.
- **Terugdraaien:** variabele verwijderen en opnieuw uitrollen (= stap 7).

### Stap 3 — Tekst-keurmerk blijft gelijk (geneste veld)

- **Wat / waar:** het enige ACC-record met een tekst-keurmerk is het testproduct `9999999999999-00000000009998-528` (geneste `EU_ORGANIC_FARMING`).
- **Letterlijk (open besluit):**
  - a. Alleen lezen. Q1 voor `9999999999999-00000000009998-528` vóór stap 2 en na stap 6; het geneste veld moet byte-gelijk zijn. Zwak bewijs: de schakelaar verandert opgeslagen data toch nooit.
  - b. Sterker. Twee keer `POST /api/internal/processExtraction` met de opgeslagen `json` als body: eenmaal vóór stap 2 (schakelaar uit), eenmaal na stap 2 (schakelaar aan). Daarna de geneste uitvoer vergelijken. Deze route verwerkt alleen: geen schrijfactie, geen bericht naar SyncTradeItemXml, geen logregel (`routes/api/internal.js`). Hij vraagt wel de API-sleutel uit de container.
- **Verwachte terugmelding:** `EU_ORGANIC_FARMING` staat in beide uitvoeren gelijk in het geneste pad; geen 402-regel voor dit product.
- **Terugdraaien:** niets (b schrijft niets).

> [!warning] Dit testproduct niet via de klik
> `9999999999999-00000000009998-528` heeft geen trade item en geen XML. Een klik met publicatie zou naar SyncTradeItemXml gaan en daar falen.

### Stap 4 — Eerste klik (AI-paneel)

- **Wie (open besluit):** Friso met de hand, of de agent via de browser (`ego-browser`) met Friso's ACC-sessie.
- **Wat / waar:** AI-paneel ACC, product `8710624010003-08718989069995-528`, knop verwerken. Dat is `POST /api/processAiRow/byTradeItem/8710624010003-08718989069995-528`, `publishToSync` standaard `true`. Daarna hetzelfde voor het Groene Punt-product, als stap 1 daar lukte.
- **Verwachte terugmelding hoofdproduct:**
  - Q2 nieuwe 203, met in Q7 `aantal_weidemelk = 1` in het `packagingMarkingModule`-deel van het bericht. Controleer met de hand dat het in `packagingMarkingModule` staat.
  - Q2 402 met `"dropped"`: FSC_MIX `ACCREDITATION_BELOW_THRESHOLD` als dat item er weer is.
  - Q2 nieuwe 204 `[SyncTradeItemXml] ...`.
  - Q1 `processStatus = processed`.
  - XML via catalogService: codes = `WEIDEMELK` (precies één keer), md5 anders dan `23324c7c…`.
  - Mongo: `codes` bevat WEIDEMELK één keer, `meta.generatedAt` later dan `2026-04-01T11:11:49+02:00`.
- **Verwachte terugmelding Groene Punt-product:**
  - Q2 402 met `GREEN_DOT` onder `dropped`, reden `ACCREDITATION_NOT_ALLOWED`.
  - Q7 `aantal_green_dot = 0` in het 203-bericht.
  - XML via catalogService: GREEN_DOT nog precies één keer.
  - Bij 801442: FSC_MIX één keer (niet dubbel).
- **Terugdraaien:** de XML van ACC is aangepast. Terug kan alleen met een handmatige bewerking in de editor: WEIDEMELK weghalen (de editor vervangt de hele lijst). De oude XML-md5 staat hierboven ter controle.

> [!warning] Nutri-Score gaat mee
> `NUTRISCORE_FROM_LOGO_ENABLED=true` op ACC en `nutriScore.js` kijkt niet naar `twijfel` (grep, geen treffer). INFERENCE: bij het hoofdproduct kan ook Nutri-Score C (meetset: twijfelachtig, 0,905) in de ACC-XML komen. Dat staat los van CAP-7, maar het is wel een extra wijziging op ACC.

### Stap 5 — Tweede klik (geen dubbele code)

- **Wat / waar:** dezelfde klik nog een keer op `8710624010003-08718989069995-528`.
- **Verwachte terugmelding:**
  - Q2: een nieuwe 204 met hogere id dan die van stap 4 (bewijs dat het SyncTradeItemXml bereikte).
  - `processStatus = processed`.
  - XML: WEIDEMELK nog precies één keer.
  - Mongo `codes`: WEIDEMELK één keer.
- **Terugdraaien:** als stap 4.

### Stap 6 — Tekst-keurmerk na afloop

- Q1 voor `9999999999999-00000000009998-528`: geneste waarde gelijk aan de vooraf-meting (stap 3a). Bij 3b: tweede `processExtraction`-run hier, als dat nog niet gebeurd was.

### Stap 7 — Schakelaar uit (standaard, tenzij Friso anders besluit)

- **Wat / waar:** Coolify, app `rkgoo0c0wcsgsww0w8s0cwk4`.
- **Letterlijk:** `ACCREDITATION_FROM_LOGO_ENABLED` verwijderen, opnieuw uitrollen (container-actie, akkoord).
- **Verwachte terugmelding:** `printenv ACCREDITATION_FROM_LOGO_ENABLED` leeg; image `b3c396a`; healthy. Een extra klik op een product geeft dan 402 met `ACCREDITATION_SWITCH_OFF` (optioneel, schrijft weer naar ACC).
- **Terugdraaien:** stap 2 opnieuw.

## Besluiten Friso (1-12)

1. Verse extractie via de pipeline-trigger (stap 1, optie b).
2. Friso klikt met de hand in het AI-paneel (stap 4 en 5); de agent controleert na elke klik.
3. Tekst-keurmerk via de verwerk-zonder-opslaan-route met het testproduct (stap 3, optie b).
4. Groene Punt: bewijs via wat de AI doorstuurt (standaard genomen, geen product zonder Groene Punt op ACC).
5. Nutri-Score uit logo gaat mee; een Nutri-Score in de XML van het testproduct wordt als bevinding genoteerd.
6. Schakelaar na afloop weer uit (standaard).

> [!warning] Versies opnieuw meten vóór stap 2
> Sinds het opstellen draaien op ACC nieuwere versies (andere sessie, afhankelijkheden bijgewerkt): aiService `e35deaf` (bevat `c935ca1`, vervolg CAP-9: logcodes `ACCREDITATION_MODULE_SHAPE` en altijd `ACCREDITATION_NOT_ALLOWED`) en logoRecognition `c89dd45` (bevat `f8317fc`). VERIFIED 1-12 via `docker ps` op vanilla. Schakelaar nog afwezig. De verwachte image in stap 2 is dus de dan draaiende versie, niet `b3c396a`.

## Niet geverifieerd

- ACC-beeld voor de Groene Punt-kandidaten. Commando: in de aipipeline-container een SELECT op de mediadatabase, `SELECT id, fileName FROM media WHERE gln='8710267000027' AND gtin='08713969801442' AND targetMarket='528'` (de `MEDIA_DB_*`-variabelen uit de container, niet printen).
- Of opnieuw uploaden in MyXXtract-ACC de OCR-keten start. Commando: na de upload Q2 en de n8n executions-lijst.
- Of de AI-paneelknop precies `processAiRow/byTradeItem` met `publishToSync=true` aanroept. Commando: netwerktab van de browser bij de klik, of Q2 (de 203 en 204 moeten verschijnen).

## Uitvoering 1-12

| Stap | Tijd (UTC) | Uitkomst | Bewijs |
|---|---|---|---|
| 1 hoofdproduct `…069995` | 09:04 | **Stopregel geraakt.** n8n-run 1378685 / logo 1378690 ok, maar logo zag alleen Nutri-Score E (1 item, scan `2e3e916a`); geen WEIDEMELK. | VERIFIED: Q1 `updated_at 09:06:00`, `_meta.logoRecognition.itemCount=1`; Q2 371411/371412/371413 |
| 1 reserve `8710624010003-08718989088286-528` | 09:08–09:11 | **Goed.** Plat veld `WEIDEMELK`; schaduw `twijfel:false`, 0,973; logo `ok`, 2 items; geneste veld leeg; `pending`. Nutri-Score A (0,933) gaat mee. | VERIFIED: Q1; Q2 371414/371415/371416 |
| 1 Groene Punt `…801442` en `…240633` | 09:15 | Niet uitvoerbaar: de mediaserver heeft op ACC geen actief beeld ("No active media found"). Geen enkel ACC-record heeft GREEN_DOT in `_shadow` (1.194 rijen doorzocht). | VERIFIED: trigger-uitvoer; `JSON_SEARCH(_shadow,'GREEN_DOT')` = 0 rijen |
| 3b vóór (schakelaar uit) | 09:13 | Testproduct: genest `["EU_ORGANIC_FARMING"]`. Reserve: geen keurmerk in het bericht. | VERIFIED: `scratchpad/q/px-voor.txt` |
| 2 schakelaar aan | 09:13–09:14 | Env toegevoegd (uuid `ogskcw4ggs84sg40c08s0o0o`), uitrol `ncows0kcw8soowk8sossw0sc`. Container `…091349010516`, image e35deaf, healthy, `ACCREDITATION_FROM_LOGO_ENABLED=true`, `NUTRISCORE_FROM_LOGO_ENABLED=true`. | VERIFIED: `docker inspect` + `printenv` |
| 3b na (schakelaar aan) | 09:15 | Testproduct: genest byte-gelijk. Reserve: `packagingMarkingModule…AccreditationCode=[{"value":"WEIDEMELK"}]`. | VERIFIED: `px-na.txt`, `diff` leeg |
| Groene Punt vervanger | 09:17 | Opgeslagen reserve-json + ingevoegde schaduwrij `GREEN_DOT` (0,99, `twijfel:false`) via `processExtraction`: uitvoer alleen WEIDEMELK. De poort laat GREEN_DOT vallen op de toegestane lijst, niet op twijfel. Schrijft niets. | VERIFIED: `px-gp.txt` |
| Startstand klikproduct | 09:18 | XML md5 `0769c11a6db4b8414d16ddfc5789dae8`, geen keurmerkcode. Mongo `packagingMarkedLabelAccreditationCode` leeg, `meta.generatedAt 2026-09-10T12:08:15+02:00`. Laatste Q2-id 371416. | VERIFIED: tinker `CatalogService::getXmlContent`; Mongo `find({_id})` |

Klikproduct voor stap 4–5 wordt daarmee `8710624010003-08718989088286-528` (niet `…069995`).
| 4 eerste klik (Friso) | 09:44:16–17 | **Bericht goed, XML niet.** 203 (371432) bevat `packagingMarkingModule.packagingMarking.packagingMarkedLabelAccreditationCode=[{"value":"WEIDEMELK"}]`, 1× WEIDEMELK; 204 (371433) `[SyncTradeItemXml] success!`; `processStatus=processed`. Geen 402. XML md5 `969886db146b14628193aa7b08f898fc` (anders), Nutri-Score A erin, **0× WEIDEMELK**, geen keurmerkcode. | VERIFIED: Q2/Q7; tinker `getXmlContent` + `substr_count` |

> [!warning] Oorzaak: vorm van de code past niet op SyncTradeItemXml
> - VERIFIED: aiService `src/processors/accreditationLogo.js` `withAccreditationCodes` (acc e35deaf) zet een code als `{value: code}` zodra er geen geneste tekstcodes zijn (`bare = nested.length > 0 && …`).
> - VERIFIED: SyncTradeItemXml `app/Services/PackagingMarkingModuleHandler.php` `handle()` (357d4bf) neemt alleen tekst of getal aan; "Blank and non-text codes are skipped". De 204 meldt toch succes.
> - Gevolg: met de schakelaar aan schrijft de logoroute op élk product zonder keurmerk uit de tekst niets, stil. Productie zou hetzelfde doen. Stap 5 (tweede klik) is pas zinvol na herstel.

**Besluiten Friso 1-12 (na klik 1):** schakelaar blijft aan tot de hertest na het herstel (geen extra herstart); dubbele scan bij verloren antwoord van de meetclient wordt nu geen story (blijft op de lijst).

| Herstel | 10:20–10:21 | AI-Service PR #314 → acc `b51c595` (CI groen). ACC container `…102045748311` draait b51c595, healthy, schakelaar nog `true`. `processExtraction`: testproduct genest `["EU_ORGANIC_FARMING"]` (gelijk); klikproduct `["WEIDEMELK"]` (tekst, geen `{value}` meer); met ingevoegde GREEN_DOT nog steeds alleen `["WEIDEMELK"]`. | VERIFIED: `docker inspect`; `px-herstel.txt` |
| 4 hertest klik (Friso) | 11:25:29 | **Goed.** 203 (371449) `packagingMarkedLabelAccreditationCode:["WEIDEMELK"]`, 1×; 204 (371450) success. XML md5 `c3b2015dcd7c23dca2ffb5ed852e5395`, codes = `WEIDEMELK`, 1×. Mongo: veld `value: "WEIDEMELK"` (één rij), `meta.generatedAt 2026-12-01T12:25:29+01:00`. | VERIFIED: Q2/Q7; tinker; Mongo `find({_id})` |
| 5 tweede klik (Friso) | 11:28:29–30 | **Goed, geen dubbele.** 203 (371466) + 204 (371467) success; processStatus `processed`. XML md5 ongewijzigd `c3b2015dcd7c23dca2ffb5ed852e5395`, WEIDEMELK 1×. Mongo: één rij `value: "WEIDEMELK"`, `generatedAt 2026-12-01T12:28:30+01:00`. | VERIFIED: Q2; tinker; Mongo `find({_id})` |
| 6 tekstpad | 11:30 | Testproduct `9999999999999-00000000009998-528` opgeslagen genest nog steeds `["EU_ORGANIC_FARMING"]` (updated_at 2026-06-21, onaangeroerd). | VERIFIED: Q1 |
| 7 schakelaar uit | 11:29–11:30 | Env `ACCREDITATION_FROM_LOGO_ENABLED` verwijderd (gewoon `ogskcw4ggs84sg40c08s0o0o` + preview `u048scokw0kw8kogs88ck8c0`), deploy `pooosk40gsokwsw44kg8gg8o`. Container `…112949825392` healthy, image `7b310da` (= b51c595 + alleen roadmap.md, #315), `printenv` leeg, Nutri-Score-schakelaar onveranderd `true`. `processExtraction`: testproduct `["EU_ORGANIC_FARMING"]` gelijk; klikproduct geen keurmerk-sleutel (= gedrag vóór stap 2). | VERIFIED: `docker inspect`/`printenv`; `git show --stat 7b310da`; px |

**Uitkomst CAP-7:** keten werkt op ACC na herstel AI-Service #314 (`b51c595`): Weidemelk komt precies één keer in productbestand en MongoDB, tweede klik maakt geen dubbele, tekstpad ongemoeid, GREEN_DOT wordt geweerd, schakelaar uit = oud gedrag. Voorwaarde voor CAP-8: AI-Service `b51c595` (of later) op productie vóór de schakelaar daar aangaat.
