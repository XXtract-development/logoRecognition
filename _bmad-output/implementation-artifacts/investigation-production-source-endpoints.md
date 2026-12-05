---
status: confirmed
owner: Codex/root
date: 2026-10-05
---
# Onderzoek: daadwerkelijke productiebronverbindingen

VERIFIED: catalog.xxtract.com resolveert lokaal naar<server-ip> maar HTTPSGETbereikt connecttimeout; vanaf de PROD-server faaltnaamresolutie (gaierror). Eenblindcanonicalprodadres levertgeenwerkendebronverbinding.

VERIFIED: catalog.stage.example.com werktvanafMac en PROD-server; exactX-API-Key uit actievecatalogcontainer levert404opbekendenietbestaandXML-id, ongeldigesleutel401. Container p40... DB_HOST<server-ip>/DB_DATABASExxtractCatalogService (productie). Stagehostnameisnaam van huidigepublieksroute, nieteenanderedataset.

VERIFIED: media.stage.example.com health200; naamnaar PROD-server<server-ip>, media-server-xscs... MONGO_URL<server-ip>/application en mount/media/Xmedia. De reedsgebruikte productie-trainingsmanifesten verwijzennaarzelfdemedia.stagehost. media.unset.invalid heeftgeenDNSresultaat indezecontrole.

INFERENCE: voorlogoRecognitionproductie moetde huidige gedeeldeproductiebronroute worden gebruikt, met exactebeperkte uitzonderingen in bronvalidator. Dit raaktgeenbestaandedatabases/broncontainers. AlleenMEDIASERVER_DOMAIN exacthttps://media.stage.example.com enCATALOG_API_BASE exacthttps://catalog.stage.example.com toestaan; andereACC/stageroutesblijvengeweigerd. Leg deze concreteinrichting vastnaastalgemenenaamconventie.

Authenticatie: centraleproductieportal gebruikt<server-ip>/<db-server>. ACCauthverbinding<intern-ip>mag nietmee; maakapartereadonlyidentity vanaf de PROD-server<intern-ip> alleenSELECTopusers. Geenportaalusers/wachtwoordenwijzigen.
