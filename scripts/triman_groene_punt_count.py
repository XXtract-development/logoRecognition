#!/usr/bin/env python3
"""Telt per keurmerk (TRIMAN, GREEN_DOT) de twee CAP-2-maten van SPEC-triman-groene-punt op de 352 toetsetiketten.

Maat "gemeld door de route": een item met soort == code, ongeacht zekerheid.
Maat "geschreven door de keten": soort == code, zekerheid >= 0,9 en niet twijfelachtig (bewijs.redenen).
Waarheid: keurmerken (aanwezig/afwezig) is leidend. bevestigde_codes wijkt af en wordt alleen geteld.
Een etiket zonder antwoord telt als niet gevonden. Noemer gevonden = aanwezig; vals = % van de meldingen.

  python3 scripts/triman_groene_punt_count.py --uitslag <toets/uitslag.json> --antwoorden <run-map>
"""
import argparse
import json
import pathlib

CODES = ("TRIMAN", "GREEN_DOT")
DREMPEL = 0.9


def _twijfel(item):
    return "twijfelachtig" in ((item.get("bewijs") or {}).get("redenen") or "")


def _items(antwoorden, eid):
    """Items van het antwoord, of None als er geen (klaar) antwoord is."""
    f = antwoorden / f"{eid}.json"
    if not f.exists():
        return None
    d = json.loads(f.read_text(encoding="utf-8"))
    if d.get("status") != "done":
        return None
    return (d.get("logoResults") or {}).get("items") or []


def tel(uitslag, antwoorden):
    antwoorden = pathlib.Path(antwoorden)
    rapport = {}
    for code in CODES:
        maten = {m: {"tp": 0, "fn": 0, "fp": 0, "tn": 0} for m in ("route", "keten")}
        geen_antwoord = 0
        afwijkend = 0  # bevestigde_codes en keurmerken zijn niet eens
        for eid, truth in uitslag.items():
            status = (truth.get("keurmerken") or {}).get(code)
            bevestigd = code in (truth.get("bevestigde_codes") or [])
            if status in ("aanwezig", "afwezig") and bevestigd != (
                status == "aanwezig"
            ):
                afwijkend += 1
            items = _items(antwoorden, eid)
            if items is None:
                geen_antwoord += 1
                items = []
            gemeld = {
                "route": any(i.get("soort") == code for i in items),
                "keten": any(
                    i.get("soort") == code
                    and float(i.get("zekerheid") or 0) >= DREMPEL
                    and not _twijfel(i)
                    for i in items
                ),
            }
            if status not in ("aanwezig", "afwezig"):
                continue
            for m, g in gemeld.items():
                c = maten[m]
                if status == "aanwezig":
                    c["tp" if g else "fn"] += 1
                else:
                    c["fp" if g else "tn"] += 1
        pos = {m: c["tp"] + c["fn"] for m, c in maten.items()}
        neg = {m: c["fp"] + c["tn"] for m, c in maten.items()}
        rapport[code] = {
            "aantal_etiketten": len(uitslag),
            "geen_antwoord": geen_antwoord,
            "afwijkend_bevestigd_vs_keurmerken": afwijkend,
            "maten": {
                m: {
                    "gevonden": c["tp"],
                    "noemer_aanwezig": pos[m],
                    "gevonden_pct": (
                        round(100 * c["tp"] / pos[m], 1) if pos[m] else None
                    ),
                    "vals": c["fp"],
                    "meldingen": c["tp"] + c["fp"],
                    "vals_pct_van_meldingen": (
                        round(100 * c["fp"] / (c["tp"] + c["fp"]), 1)
                        if c["tp"] + c["fp"]
                        else 0.0
                    ),
                    "vals_pct_van_afwezig": (
                        round(100 * c["fp"] / neg[m], 1) if neg[m] else None
                    ),
                    "noemer_afwezig": neg[m],
                }
                for m, c in maten.items()
            },
        }
    return rapport


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--uitslag", required=True)
    ap.add_argument("--antwoorden", required=True)
    a = ap.parse_args()
    uitslag = json.loads(pathlib.Path(a.uitslag).read_text(encoding="utf-8"))
    print(json.dumps(tel(uitslag, a.antwoorden), indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
