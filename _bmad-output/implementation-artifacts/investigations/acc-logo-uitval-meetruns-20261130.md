---
case: acc-logo-uitval-meetruns-20261130
status: confirmed
created: 2026-11-30T22:30:00+01:00
owner_repo: logoRecognition
affected_repos: [logoRecognition]
environment: ACC
trigger: "Twee meetruns op 30-11 (352 etiketten) naar ACC logoRecognition: run 1 15 fouten met HTTP-status 0, run 2 24 fouten. Waarom vallen verzoeken uit onder deze last: dienst, proxy/netwerk of meetclient?"
severity: low
---

# ACC logoherkenning: uitval tijdens de meetruns van 30-11

> [!note] Klok
> Alle tijden in UTC, tenzij er "CET" staat. De Mac staat op CET (UTC+1, `date` vs `date -u`); bestandstijden en `pmset`-regels zijn CET. ACC-logs en de database zijn UTC.

## Hand-off Brief

De status-0-fouten komen **niet** van ACC. De Mac waarop de meetclient draaide ging om 16:07:11 UTC in slaap (klep dicht, op batterij) en werd pas om 17:56:00 UTC weer volledig wakker. Tussendoor werd hij elke ±15 minuten een paar seconden half wakker ("DarkWake"). In die seconden stuurde de client precies twee etiketten (één per draad) en viel daarna weer stil. Open verbindingen en wachtende polls liepen tijdens de slaap dood: dat zijn de 8 status-0-fouten.

ACC zelf werkte de hele tijd: elk verzoek dat binnenkwam werd direct opgepakt en afgerond, er zijn geen herstarts, geen geheugentekort (OOM) en geen time-outs aan de serverkant. De "stilstanden van 14–15 minuten" uit het meetrapport zijn de slaapperiodes van de Mac.

Run 1 had **geen enkele** status-0-fout. De 25 fouten van run 1 zijn 11× HTTP 400 (altijd dezelfde etiketten), 7× te trage scan (`budget_exhausted`), 3× afgebroken verbinding tussen app en ml-service (`write EPIPE`) en 4× onleesbaar beeld (`invalid_image`).

## Case Info

- **Trigger:** verzoek van de orchestrator, zie frontmatter.
- **Omgeving:** ACC, Coolify-app `<app-id>` op `ACC-server`; meetclient `scripts/nutriscore_measure.py` op de Mac van Friso.
- **Methode:** client-code lezen, foutbestanden en antwoordbestanden van beide runs (mtime), ml-service-log die tijdens de runs is bewaard, `logo_scans`-tabel (alleen-lezen), kernel- en dockerjournaal op de ACC-server, Traefik-log, macOS-energielog (`pmset -g log`).
- **Schrijfacties:** geen. Alle databasequeries draaiden met `default_transaction_read_only=on`. Geen herstart, geen deploy, geen config.

## Evidence Inventory

| # | Bron | Commando / query | Wat het toont |
|---|---|---|---|
| E1 | Meetclient `origin/acc:scripts/nutriscore_measure.py` | `git show origin/acc:scripts/nutriscore_measure.py` | 2 draden (`workers=2`); per verzoek `timeout=60` (`_http`); POST 1 + max 3 herhalingen bij status 0/429/502/503/504; pollen elke 3 s tot `max_wait_s=300`; **status 0 = elke uitzondering die geen HTTP-fout is** (time-out, verbinding geweigerd/verbroken, DNS, én een 2xx met niet-JSON-body). Het soort uitzondering wordt niet vastgelegd. |
| E2 | Foutbestanden run 1 | `ls …/triman-groene-punt-2026-11-30-run1/_fouten` + `stat` + `cat` | 25 fouten: 11× `versturen 400`, 14× `verwerken failed`. **0× status 0.** |
| E3 | Foutbestanden run 2 (vóór retry) | idem, map `_fouten-poging1` | 24 fouten: 11× `versturen 400`, 5× `versturen 0`, 3× `wachten 0`, 5× `verwerken failed`. Status-0-tijden (CET): 17:13:36 (2×), 17:13:43, 17:13:49 (2×), 17:22:35, 17:22:38, 18:08:53. |
| E4 | Start/eind runs | `cat run1-start.txt run1-end.txt run2-start.txt run2-end.txt` (scratchpad sessie) | Run 1 13:54:20Z–15:52:34Z; run 2 15:53:16Z–18:32:22Z. |
| E5 | Antwoorden run 2 per 10 min | `TZ=UTC stat -f %Sm -t %H:%M *.json \| cut -c1-4 \| sort \| uniq -c` | Run 2: geen of bijna geen antwoorden tussen 16:10 en 17:10 en tussen 17:20 en 17:50. Run 1: elke 10 min 18–46 antwoorden, geen gat. |
| E6 | Bewaard ml-service-log run 2 (`ml-log-run2-full.txt`, 15:50–18:35Z, één container) | `awk '$1>="…16:08:33" && $1<="…16:22:50"' ml-log-run2-full.txt` | In 16:08:33–16:22:50 staan **alleen 29 `/health`-regels**, nul andere regels: de ml-service kreeg niets te doen. Na elk gat komen precies 2 scans tegelijk binnen. |
| E7 | `logo_scans`, toelatingen per minuut | zie query Q1 | Geen enkele toelating in 16:07:06–16:22:48, 16:22:48–16:38:35, 16:38:38–16:53:48, 16:53:51–17:08:55, 17:18:04–17:35:37, 17:35:38–17:51:42. Daarbuiten normaal verkeer. |
| E8 | `logo_scans`, grootste gaten | zie query Q2 | Run 2: zes gaten van 905–1052 s. Run 1: grootste gat 118 s. |
| E9 | macOS-energielog | `pmset -g log \| grep -E "^2026-11-30 (1[4-9]\|20):" \| grep -E " (Sleep\|Wake\|DarkWake) "` | 17:07:11 CET slaap ("Clamshell Sleep", batterij). DarkWakes om 17:13:06, 17:13:34, 17:22:35, 17:38:34, 17:53:46, 18:08:52, 18:10:28, 18:10:58, 18:12:44, 18:16:00, 18:35:34, 18:51:40 CET. Volledig wakker 18:56:00 CET (USB-C-lader). Tussen 14:36 en 17:07 CET geen slaap. |
| E10 | Beelden van de 8 status-0-etiketten | `shasum -a 256` van het verstuurde beeld; daarna Q3 op `image_hash` | `fce18f22…` toegelaten 16:06:40 **én** 16:07:06; `ed008238…` 16:06:59; `4cf94e7c…` 16:53:48. Alle vier `done`. De andere 5 status-0-beelden: geen toelating vóór de retry van 18:32. |
| E11 | Antwoordbestanden run 2 | `grep -l -E "9c76d95e\|84c18657\|a7e3c246\|ead15ab3" *.json` | Geen enkel antwoordbestand bevat deze vier scanId's: ACC rondde ze af, de client heeft ze nooit opgehaald. |
| E12 | Kernel-journaal ACC-server | `journalctl -k --since "2026-11-30 14:30" --until "2026-11-30 20:00"` | 1723 regels, alleen veth/bridge-meldingen; **geen OOM**. Tweede route: `journalctl --since … \| grep -ci oom` → 0; `dmesg \| grep -i oom` → niets. |
| E13 | Docker-daemonjournaal | `journalctl -u docker -u containerd --since "2026-11-30 14:30" --until "2026-11-30 22:00" \| grep -iE "oom\|<app-id>"` | Geen OOM, geen melding over de logo-containers. |
| E14 | Containers nu | `docker inspect` op de 4 containers | Opnieuw aangemaakt om 20:51:43Z (deploy); restart-teller dus niet bruikbaar voor de runs. Alle vier `network_mode: host`. App-logs staan niet op een volume (`/app/logs` in de container) → logs van vóór 20:51Z zijn weg. |
| E15 | `docker events` | `docker events --since 2026-11-01 --until now \| wc -l` | Slechts 245 events in het geheugen, vanaf ±21:20Z: geschiedenis van de runs is niet beschikbaar. |
| E16 | Traefik (`coolify-proxy`, v3.6, draait sinds 03-11) | `docker logs --since 2026-11-30T13:50:00Z --until 2026-11-30T18:40:00Z coolify-proxy` | Alleen configuratiefouten van een andere app (`app@docker`, entrypoint `websecure`); geen toegangslog, niets over `logo-detection`. |
| E17 | Mislukte scans per run | zie query Q4 | Run 1: 10× `recognition_unavailable` (7× `budget_exhausted` ±125 s, 3× `write EPIPE`), 4× `invalid_image`. Run 2: 1× `write EPIPE`, 4× `invalid_image`. |
| E18 | Tussenstand run 2 | aantal bestanden met mtime ≤ 18:19:30Z | 241 antwoorden + 17 fouten. |
| E19 | App-code toelating | `apps/api/src/services/pipeline/logo-scan-flow.ts` r. 150–240 | Toelating met eigen deadline (3 s → 503 `BUSY`), wachtrijplafond `LOGO_SCAN_MAX_QUEUED` (20), worker-concurrency `LOGO_SCAN_CONCURRENCY` (standaard 2). Een server die onder druk staat geeft dus 503, geen hangend verzoek. |

### Herbruikbare queries (database `logo_recognition` op <intern-ip>, via `psql` op de ACC-server met de `DATABASE_URL` uit de app-container, alleen-lezen)

```sql
-- Q1: toelatingen per minuut in run 2
SELECT to_char(date_trunc('minute', created_at AT TIME ZONE 'UTC'),'HH24:MI') m, count(*),
       string_agg(status||coalesce(':'||reason,''),',')
FROM logo_scans
WHERE created_at >= '2026-11-30 15:53:00+00' AND created_at < '2026-11-30 18:40:00+00'
GROUP BY 1 ORDER BY 1;

-- Q2: grootste gaten tussen twee toelatingen (beide runs)
WITH s AS (SELECT created_at, lag(created_at) OVER (ORDER BY created_at) p
           FROM logo_scans WHERE consumer='nutriscore-test'
           AND created_at >= '2026-11-30 13:54:00+00' AND created_at < '2026-11-30 18:33:00+00')
SELECT p, created_at, round(extract(epoch FROM created_at-p)) gap_s
FROM s WHERE p IS NOT NULL ORDER BY gap_s DESC LIMIT 12;

-- Q3: scans van de beelden die bij de client status 0 gaven
SELECT scan_id, created_at, status FROM logo_scans
WHERE image_hash IN ('fce18f2219ca2fb10b03a16e4e48e9123a02cbae4528a0afa291926fb2e0e0b2',
                     'ed0082386f6ed0afadf13d3ba2472ed3b53fc8b36371ccf20792a3aecde7f246',
                     '4cf94e7c837de9db12bf6fc00e0d602e2afee370b328e54a2240d4aefde1bf2c')
  AND created_at >= '2026-11-30 15:53:00+00' ORDER BY created_at;

-- Q4: uitkomsten per run
SELECT CASE WHEN created_at < '2026-11-30 15:53:00+00' THEN 'run1'
            WHEN created_at < '2026-11-30 18:32:30+00' THEN 'run2' ELSE 'retry' END r,
       status, coalesce(reason,'-'), count(*), max(processing_time_ms)
FROM logo_scans WHERE consumer='nutriscore-test'
  AND created_at >= '2026-11-30 13:54:00+00' AND created_at < '2026-11-30 18:40:00+00'
GROUP BY 1,2,3 ORDER BY 1,2,3;
```

## Confirmed Findings

1. VERIFIED: run 1 had nul status-0-fouten (E2). De bewering "run 1: 15 fouten met status 0" klopt niet.
2. VERIFIED: alle 8 status-0-fouten van run 2 vallen binnen enkele seconden na een DarkWake van de Mac: 16:13:36–16:13:49Z na DarkWakes 16:13:06/16:13:34Z; 16:22:35/16:22:38Z bij DarkWake 16:22:35Z; 17:08:53Z bij DarkWake 17:08:52Z (E3, E9).
3. VERIFIED: de zes toelatingsgaten van 905–1052 s in run 2 vallen precies tussen de DarkWakes, en elk gat eindigt 1–3 s ná een DarkWake met precies twee toelatingen (16:22:48 ×2, 16:38:35/38, 16:53:48/51, 17:08:55/57, 17:35:37/38, 17:51:42/43) (E7, E8, E9). Normaal verkeer hervat om 17:56:03Z, 3 s na de volledige wake van 17:56:00Z.
4. VERIFIED: tijdens die gaten deed de ml-service niets behalve health-checks (E6), en kwamen er geen verzoeken binnen bij de app (E7). Elk verzoek dat wél binnenkwam werd direct verwerkt en afgerond.
5. VERIFIED: ACC rondde 4 scans af die de client nooit ophaalde (E10, E11): `fce18f22` (2×), `ed008238`, `4cf94e7c`. Dat verklaart de 4 kostenregels "zonder antwoord" in run 2 (332 `done` tegen 328 antwoorden, Q4).
6. VERIFIED: geen OOM op de ACC-server tijdens de runs, via kernel-journaal, volledig journaal en `dmesg` (E12, E13).
7. VERIFIED: de klokvraag. "run2 klaar 18:32Z" is UTC en klopt (E4). "241 antwoorden + 17 fouten om 19:19" is **CET**: om 18:19:30Z stonden er 241 antwoorden en 17 foutbestanden (E18).
8. VERIFIED: de 11 HTTP-400's zijn in beide runs dezelfde 11 etiketten, en de 4 `invalid_image`-scans ook (E2, E3, E17). Dat is beeldafhankelijk, niet lastafhankelijk.

## Deduced Conclusions

- INFERENCE: de status 0 is een client-kant-fout door de slaap van de Mac. Na een DarkWake zijn TCP-verbindingen van vóór de slaap dood en is het netwerk nog niet stabiel, zodat een POST of poll mislukt; de `wachten 0`-fouten ontstaan omdat de wandklok tijdens de slaap doorloopt, zodat de 300-s-deadline bij de eerste poll na het ontwaken al verstreken is.
- INFERENCE: `fce18f22` werd twee keer toegelaten (16:06:40 en 16:07:06), vlak voor het scherm uitging (16:06:42Z) en de Mac sliep (16:07:11Z). Het eerste antwoord kwam niet aan, de client herhaalde de POST, en ACC maakte een tweede scan. Een POST-herhaling na status 0 is dus niet idempotent en kost dubbel.
- INFERENCE: `write EPIPE` (3× run 1, 1× run 2) is de bekende race tussen een hergebruikte keep-alive-verbinding van Node (axios; Node 20 zet keep-alive standaard aan) en uvicorn, dat een stille verbinding na 5 s sluit (`uvicorn` start zonder `--timeout-keep-alive`, `docker-compose.acc.yml` r. 134). Dit is een echte, kleine serverfout, los van de status 0.
- INFERENCE: `budget_exhausted` (7× in run 1, ±125 s, 0× in run 2) komt van trage modelaanroepen binnen de scan; de wachtrij speelde geen rol (client 2 draden = worker 2 plekken, grootste toelatingsgat run 1 118 s).

## Hypothesized Paths

| # | Hypothese | Wat zou ze voorspellen | Doodtest | Uitkomst |
|---|---|---|---|---|
| H1 | **Meetclient-machine sliep** (Mac dicht, op batterij) | Gaten zonder enig verkeer op ACC; korte uitbarstingen bij elke wake; status 0 direct na een wake; geen gat in run 1 | `pmset -g log` naast toelatingstijden en fouttijden | **CONFIRMED** (E3, E7, E8, E9; bevinding 2–4) |
| H2 | ACC-dienst stil (worker/toelating vol, geheugen, herstart, OOM) | Verzoeken komen binnen maar blijven liggen; of 503 `BUSY`; OOM in kernel; herstart in ml-log | Toelatingen tijdens gaten? ml-log onderbroken? OOM? | **REJECTED**: nul toelatingen in de gaten (E7), ml-service idle en één ononderbroken container (E6), geen OOM (E12, E13), een volle toelating geeft 503 en geen hang (E19) |
| H3 | Traefik/proxy-time-outs | Verzoeken die ACC bereiken maar half afgebroken worden; ook in run 1 | Toelatingen zonder antwoord bij de client in run 1? | **REJECTED als oorzaak van de gaten**: in de gaten bereikte niets de app (E7); run 1 nul status 0 (E2). Traefik heeft geen toegangslog (E16), dus een losse afgebroken verbinding is niet uit te sluiten, maar verklaart geen kwartier stilte |
| H4 | Client-time-out (60 s) te kort voor ACC | Status 0 verspreid over de run, ook bij lange scans (tot 147 s in run 1) | Status 0 in run 1? | **REJECTED**: run 1 had scans tot 147 s en nul status 0 (E2, Q4); de client pollt, de 60 s geldt per verzoek, niet per scan |
| H5 | Redis/DB-verbinding hing ±15 min (TCP-hertransmissie) | Toelatingen blijven hangen of worden later alsnog uitgevoerd; verzoeken komen wel binnen | Toelatingen tijdens gaten; samenval met Mac-slaap | **REJECTED**: gaten vallen exact samen met slaap van de client (E9) en eindigen op de seconde na elke wake |

## Recommended actions

1. **Meetclient laten doorlopen bij dichte klep** — code via BMAD, prioriteit midden. Run metingen met `caffeinate -i -s` (of de Mac aan de lader en open), en laat de client zelf een slaap herkennen: een sprong in de wandklok tussen twee polls ≥ 30 s → niet als fout tellen maar opnieuw pollen met dezelfde scanId.
2. **Status 0 uitsplitsen in de client** — code via BMAD, laag. Leg het soort uitzondering vast (time-out, verbinding verbroken, niet-JSON) in het foutbestand, zodat een volgende keer client- en serverkant direct te scheiden zijn.
3. **POST-herhaling niet dubbel laten rekenen** — code via BMAD, laag. Na status 0 bij versturen eerst kijken of de scan al bestaat (bv. een eigen idempotentiesleutel per etiket), in plaats van blind opnieuw te sturen.
4. **`write EPIPE` tussen app en ml-service** — code via BMAD, laag (4 van ±680 scans). Story-idee: keep-alive van de app korter dan die van uvicorn, of uvicorn `--timeout-keep-alive` ruim boven de idle-tijd van de app, plus één herhaling bij `EPIPE`/`ECONNRESET` vóór de eerste byte.
5. **Geen actie op ACC-capaciteit** — de dienst was niet de oorzaak.
6. **App-logs bewaren over een deploy heen** — config, vraagt goedkeuring, laag. `/app/logs` staat niet op een volume, dus elk onderzoek na een deploy mist de app-kant.

## Out of scope

- Waarom 11 etiketten een HTTP 400 krijgen en 4 een `invalid_image`: beeldafhankelijk, niet onderzocht.
- Of `budget_exhausted` door de modelaanbieder of door de scanopzet komt.
- Meetuitkomsten zelf: [triman-groene-punt-meting-20261130.md](triman-groene-punt-meting-20261130.md). Dat rapport noemt een "stilstand van de ml-service"; dit onderzoek laat zien dat die stilstand de slaap van de Mac was.
