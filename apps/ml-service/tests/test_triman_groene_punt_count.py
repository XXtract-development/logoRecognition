"""Telling SPEC-triman-groene-punt CAP-2: gemeld door de route en geschreven door de keten, per keurmerk."""

import importlib.util
import json
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[3] / "scripts/triman_groene_punt_count.py"


def _mod():
    spec = importlib.util.spec_from_file_location("triman_groene_punt_count", SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _antwoord(dir_, eid, items, status="done"):
    (dir_ / f"{eid}.json").write_text(
        json.dumps({"status": status, "logoResults": {"items": items}})
    )


# SPEC-triman-groene-punt CAP-2: noemer aanwezig, route telt elk voorstel, keten alleen zekerheid >= 0,9 zonder twijfel.
def test_cap2_two_measures_and_no_answer_counts_as_not_found(tmp_path):
    uitslag = {
        "a": {"keurmerken": {"TRIMAN": "aanwezig"}, "bevestigde_codes": ["TRIMAN"]},
        "b": {"keurmerken": {"TRIMAN": "aanwezig"}, "bevestigde_codes": ["TRIMAN"]},
        "c": {
            "keurmerken": {"TRIMAN": "afwezig"},
            "bevestigde_codes": ["TRIMAN"],
        },  # bevestigd, maar afwezig in keurmerken
        "d": {"keurmerken": {"TRIMAN": "afwezig"}, "bevestigde_codes": []},
    }
    _antwoord(
        tmp_path,
        "a",
        [{"soort": "TRIMAN", "zekerheid": 0.95, "bewijs": {"redenen": ""}}],
    )
    _antwoord(
        tmp_path,
        "b",
        [{"soort": "TRIMAN", "zekerheid": 0.5, "bewijs": {"redenen": "twijfelachtig"}}],
    )
    _antwoord(
        tmp_path,
        "c",
        [{"soort": "TRIMAN", "zekerheid": 0.99, "bewijs": {"redenen": ""}}],
    )
    # d heeft geen antwoord-bestand: telt als niet gevonden (en niet als vals)

    rapport = _mod().tel(uitslag, tmp_path)["TRIMAN"]
    route, keten = rapport["maten"]["route"], rapport["maten"]["keten"]

    assert rapport["aantal_etiketten"] == 4 and rapport["geen_antwoord"] == 1
    assert rapport["afwijkend_bevestigd_vs_keurmerken"] == 1  # c
    # route: a en b gevonden (b telt ook al is twijfelachtig), c vals, d geen antwoord
    assert (
        route["gevonden"],
        route["noemer_aanwezig"],
        route["vals"],
        route["noemer_afwezig"],
    ) == (2, 2, 1, 2)
    # keten: alleen a telt; b is twijfelachtig, c is vals met zekerheid 0,99
    assert (keten["gevonden"], keten["noemer_aanwezig"], keten["vals"]) == (1, 2, 1)
    assert keten["gevonden_pct"] == 50.0
    # vals telt als deel van de meldingen (fp / (tp + fp)), niet van alle afwezige etiketten
    assert route["vals_pct_van_meldingen"] == 33.3  # 1 van 3 meldingen
    assert keten["vals_pct_van_meldingen"] == 50.0  # 1 van 2 meldingen
