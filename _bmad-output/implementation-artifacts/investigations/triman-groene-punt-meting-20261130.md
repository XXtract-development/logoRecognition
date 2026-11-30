---
title: SPEC-triman-groene-punt — CAP-2 meting op de 352 ACC-etiketten
date: 2026-11-30
status: run 1 en run 2 gemeten; CAP-3 besluit: niet BRUIKBAAR
---

# CAP-2 meting — TRIMAN en GREEN_DOT (run 1 en run 2)

> [!warning] Geen BRUIKBAAR
> De keten-maat haalt 0% in beide runs (TRIMAN 0/53, GREEN_DOT 0/45). De eis van CAP-3 (80% gevonden én 10% fout, in beide runs, op de keten-maat) wordt daarmee niet gehaald. BRUIKBAAR blijft ongewijzigd.

Route `k4aa`, modelversie `acc-20261006/k4aa`, referentieversie `540:2026-08-26T06:14:43.350Z`. Toetsset: `proef-detector/toets/uitslag.json`, 352 etiketten, 13 codes. Teller en noemer gelden voor alle 352 etiketten; een etiket zonder antwoord telt als niet gevonden. Vals = fout-gemeld / alle meldingen van die code (zoals keten.md). Script: `scripts/triman_groene_punt_count.py`.

## Tellingen

| Code | Maat | Run 1 gevonden | Run 1 vals | Run 2 gevonden (na retry) | Run 2 vals |
|---|---|---|---|---|---|
| TRIMAN (aanwezig 53, afwezig 299) | gemeld door de route | **28 / 53 = 52,8%** | **1 / 29 meldingen = 3,4%** | **27 / 53 = 50,9%** | **0 / 27 meldingen = 0%** |
| TRIMAN | geschreven door de keten | **0 / 53 = 0%** | 0 / 0 meldingen | **0 / 53 = 0%** | 0 / 0 meldingen |
| GREEN_DOT (aanwezig 45, afwezig 307) | gemeld door de route | **31 / 45 = 68,9%** | **14 / 45 meldingen = 31,1%** | **32 / 45 = 71,1%** | **12 / 44 meldingen = 27,3%** |
| GREEN_DOT | geschreven door de keten | **0 / 45 = 0%** | 0 / 0 meldingen | **0 / 45 = 0%** | 0 / 0 meldingen |

Geen antwoord: run 1 **25** van 352; run 2 **24** voor de retry en **16** na de retry (11× HTTP 400 bij versturen, 5× scan `failed` bij verwerken). Run 2 voor de retry geeft dezelfde TRIMAN- en GREEN_DOT-getallen als na de retry: de 8 teruggestuurde etiketten leverden geen TRIMAN- of GREEN_DOT-melding.

### Waarom de keten-maat 0 is

VERIFIED: alle items van TRIMAN en GREEN_DOT in beide runs dragen `twijfelachtig` in `bewijs.redenen` (`route_k4aa_niet_gevalideerd`, `tabelstand_voorstel`, `versie_wijkt_af`, `twijfelachtig`). De keten-maat sluit twijfelachtige items uit, dus haalt niets. Dit komt uit de route zelf, niet uit de telling.

INFORMATIEF (niet de spec-maat, alleen run 1 gemeten): zonder de twijfelvlag, alleen zekerheid ≥ 0,9: TRIMAN 21/53 = 39,6%, vals 0/21; GREEN_DOT 20/45 = 44,4%, vals 1/21. Ook dan onder de 80%-eis.

### Beperking van de waarheid

`bevestigde_codes` bevat alle 13 codes op alle 352 etiketten, dus die lijst zegt niets over aanwezigheid. De afwijking met `keurmerken` (299 bij TRIMAN, 307 bij GREEN_DOT) is gelijk aan het aantal afwezige etiketten. `keurmerken` is leidend.

## Nutri-Score A–E (de volle 352, uit de antwoordmappen)

| Letter | Run 1 gevonden / vals | Run 2 (na retry) gevonden / vals | 25-11 gevonden / vals | Eis run 2 |
|---|---|---|---|---|
| A | 96% (23/24) / 4% (1/24) | **100% (24/24) / 0% (0/24)** | 100% / 4% | gehaald |
| B | 100% (23/23) / **18% (5/28)** | **100% (23/23) / 4% (1/24)** | 100% / 4% | gehaald |
| C | 100% (31/31) / 3% (1/32) | 100% (31/31) / 0% (0/31) | 100% / 0% | gehaald |
| D | 100% (31/31) / 3% (1/32) | 100% (31/31) / 3% (1/32) | 100% / 3% | gehaald |
| E | 100% (20/20) / 0% (0/20) | 100% (22/22) / 0% (0/22) | 100% / 0% | gehaald |

VERIFIED (run 1): de B-regressie kwam van 4× een C-etiket dat als B werd gemeld en 1× een A-etiket als B.
VERIFIED (run 2): de B-regressie komt niet terug. De ene foute B-melding is een C-etiket als B (matrix `C: {C:31, B:1}`). Voor de retry stond B op 1/24, dus de C→B-melding is niet door de retry veroorzaakt. Wel kwam door de retry één E-etiket als D erbij (`E: {E:22, D:1}`), zodat D van 0/31 naar 1/32 ging.

Nutri-Score-score van run 2 vs 25-11: geen regressie op A, C, D en E; B is gelijk aan 25-11 (4%).

## Retry status-0 labels (run 2)

VERIFIED: de 8 labels met status 0 (`_fouten-poging1/`, bewaard als bewijs) zijn één keer opnieuw gestuurd in dezelfde map. Uitkomst: 8 van 8 kregen een antwoord, 0 nieuwe foutbestanden. Kosten retry $0,1311.

Foutbestanden voor de retry (24): 11× HTTP 400 bij versturen; 5× status 0 bij versturen; 3× status 0 bij wachten; 5× scan `failed` bij verwerken. Na de retry blijven 16 etiketten zonder antwoord (11× 400, 5× `failed`).

## Oorzaak status 0 (ACC ml-service-log, alleen lezen)

De 8 status-0-fouten vallen op 16:13:36–16:13:49 UTC (5 fouten), 16:22:35–16:22:38 UTC (2 fouten) en 17:08:53 UTC (1 fout) (tijdstempels bestanden zijn lokaal, UTC+1).

VERIFIED: de ml-service-log toont vier stilstanden van 14–15 minuten tussen voltooide scans: 16:08:32→16:22:56, 16:23:20→16:38:51, 16:39:54→16:53:53 en 16:54:03→17:09:04 UTC. In elke stilstand zijn er wel verzoeken: ca. 10 OpenRouter-aanroepen met 200, ca. 30 statuspolls en één POST, maar geen voltooide scan. De 8 status-0-fouten vallen in 3 van de 4 stilstanden. Het verzoek van de client heeft een time-out van 60 s (`_http`), dus de status 0 is een client-time-out tijdens de stilstand.

VERIFIED: in het hele logbestand (vanaf 15:50 UTC) staan geen herstarts (geen startup/shutdown-regel), geen tracebacks, geen OOM en geen 4xx- of 5xx-antwoorden van de ml-service. De 11 HTTP 400 bij versturen zijn dus niet door de ml-service teruggegeven (oorzaak niet onderzocht). `/health` antwoordde 200 in 0,15 s.

Oorzaak van de stilstand zelf: niet gevonden in het ml-service-log. INFERENCE: vertraging in de scan-route (OpenRouter-aanroepen of wachtrij), die de client met 60 s time-out laat vallen. De app-container is niet gelezen.

De langste voltooide scan was 122 s (`processingTimeMs`), dus de stilstand is niet één scan.

## Kosten

Methode: som van `cost=` op de regels `K4-aa scan done` (ACC ml-service), dezelfde methode als 25-11.

- Run 1 (13:54:20–15:52:34 UTC): 330 regels, **$4,7352**, gemiddeld $0,0143 per scan.
- Run 2 (15:53:16–18:32:22 UTC): 332 regels, **$4,7859**, gemiddeld $0,0144 per scan.
- Retry (18:32:52–18:34:40 UTC): 8 regels, **$0,1311**.
- Totaal beide runs met retry: **$9,65** van het budget van $30.

Route bevestigd: elk antwoord heeft `modelVersion acc-20261006/k4aa`, en de logregels tonen windows, reports en letterlezer-aanroepen per scan. Eerdere $0,003 per scan was één scan met één window; een scan met 5–6 windows kost $0,013–0,021.

Run 2 heeft 332 kostenregels tegen 328 antwoorden: 4 regels zonder antwoord. Zelfde verschijnsel als run 1 (330 regels, 327 antwoorden); oorzaak niet vastgesteld.

## CAP-3 besluit

Eis (spec): TRIMAN of GREEN_DOT wordt BRUIKBAAR alleen als beide runs op de keten-maat minimaal 80% gevonden en maximaal 10% fout halen.

| Code | Run 1 keten | Run 2 keten | Besluit |
|---|---|---|---|
| TRIMAN | 0/53 gevonden | 0/53 gevonden | **niet BRUIKBAAR** |
| GREEN_DOT | 0/45 gevonden | 0/45 gevonden | **niet BRUIKBAAR** |

Ook de route-maat (zonder keten-filter) haalt de 80%-eis in beide runs niet: TRIMAN 52,8% en 50,9%, GREEN_DOT 68,9% en 71,1%. Geen tuningronde: run 1 mist ruim, niet nipt.

BRUIKBAAR is niet gewijzigd. Er is geen pin-test of ACC-uitrol nodig voor CAP-3.
