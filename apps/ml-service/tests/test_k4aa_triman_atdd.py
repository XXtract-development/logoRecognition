"""ATDD voor SPEC-triman-groene-punt, CAP-1 (Triman herkenbaar op de letterlezer-route).

Geschreven in de rode stand: geen productiecode. Geen netwerk, geen database.
Elke test verwijst naar SPEC-triman-groene-punt.
"""

import hashlib
import json
import os
from pathlib import Path

import numpy as np
import pytest

# SPEC-triman-groene-punt CAP-1 (7): sha256 van de bronbytes van het GS1-gidsbeeld
# (ACC MinIO reference-logos/TRIMAN/gs1-guide.png, variant gs1-guide, id adc69d43-...).
TRIMAN_BRON_SHA256 = "14c4f9920d6bcfa9a6c88b50a3bae92ec34c91c74c6df858b28fb75cfba72b16"
BRON_PAD = (
    Path(__file__).resolve().parents[1] / "app/assets/k4aa/bron/triman-gs1-guide.png"
)
TOETS_BEELDEN = Path(
    os.path.expanduser("~/logo-meetset-20261018/proef-detector/toets/beelden")
)


@pytest.fixture
def k4(monkeypatch, tmp_path):
    from app.core.config import settings

    monkeypatch.setattr(settings, "MODEL_PATH", str(tmp_path / "models"))
    from app.services import k4aa

    return k4aa


# SPEC-triman-groene-punt CAP-1 (1): TRIMAN in de codelijst en in het antwoordschema.
def test_cap1_triman_in_top15_and_schema_enum(k4):
    assert "TRIMAN" in k4.TOP15
    assert len(k4.TOP15) == 18
    enum = k4.SCHEMA["properties"]["logos"]["items"]["properties"]["code"]["enum"]
    assert "TRIMAN" in enum


# SPEC-triman-groene-punt CAP-1 (2): TRIMAN in de prompt met een eigen omschrijving.
def test_cap1_triman_has_its_own_description(k4):
    assert "- TRIMAN:" in k4.INSTRUCTIE
    text = k4.OMSCHRIJVING["TRIMAN"].lower()
    assert text
    assert "pictogram" in text or "figure" in text
    assert (
        "not a material" in text or "geen materiaal" in text or "material code" in text
    )


# SPEC-triman-groene-punt CAP-1 (3): de GREEN_DOT-omschrijving noemt het verschil met Triman.
def test_cap1_green_dot_description_names_the_difference_with_triman(k4):
    assert "Triman" in k4.OMSCHRIJVING["GREEN_DOT"]


# SPEC-triman-groene-punt CAP-1 (4): de tekst "Triman: use ander" vervalt bij RECYCLABLE_GENERAL_CLAIM.
def test_cap1_recyclable_claim_no_longer_mentions_triman(k4):
    assert "Triman" not in k4.OMSCHRIJVING["RECYCLABLE_GENERAL_CLAIM"]


# SPEC-triman-groene-punt CAP-1 (5): een modelantwoord met TRIMAN wordt een detectie.
def test_cap1_parse_keeps_a_triman_answer(k4):
    content = json.dumps(
        {"logos": [{"code": "TRIMAN", "box_2d": [100, 100, 300, 300]}]}
    )
    out = k4.parse(content, 0, 0, 1000, 1000)
    assert len(out) == 1
    assert out[0]["code"] == "TRIMAN"


# SPEC-triman-groene-punt CAP-1 (6): SigLIP-bevestiging met vaste embeddings houdt TRIMAN.
def test_cap1_siglip_gate_confirms_triman_with_fixed_embeddings(k4):
    assert "TRIMAN" in k4.TOP15
    R = np.array(
        [
            [1.0, 0.0, 0.0, 0.0],  # TRIMAN-referentie
            [0.0, 1.0, 0.0, 0.0],  # GREEN_DOT-referentie
            [0.0, 0.0, 1.0, 0.0],  # WEIDEMELK-referentie
            [0.0, 0.0, 0.0, 1.0],  # EU_ORGANIC_FARMING-referentie
        ],
        np.float32,
    )
    codes = ["TRIMAN", "GREEN_DOT", "WEIDEMELK", "EU_ORGANIC_FARMING"]
    crop = np.array([[0.8, 0.6, 0.0, 0.0]], np.float32)  # cosinus 0,8 met TRIMAN
    tops = k4.top_codes(crop, R, codes)
    meldingen = [{"code": "TRIMAN", "vak": [0, 0, 10, 10], "orde": (0, 0)}]
    kept = k4.gate(meldingen, tops)
    assert [m["code"] for m in kept] == ["TRIMAN"]
    assert kept[0]["confidence"] == pytest.approx(0.8)


# SPEC-triman-groene-punt CAP-1 (7): het bronbeeld voor het blad is vastgelegd met een hash.
def test_cap1_triman_source_image_is_pinned_by_hash(k4):
    assert BRON_PAD.exists(), "bronbeeld ontbreekt: triman-gs1-guide.png"
    assert hashlib.sha256(BRON_PAD.read_bytes()).hexdigest() == TRIMAN_BRON_SHA256


# SPEC-triman-groene-punt CAP-1 (8): het bronbeeld komt niet voor onder de 352 toetsbeelden.
def test_cap1_triman_source_is_not_among_the_352_toets_images(k4):
    if not TOETS_BEELDEN.is_dir():
        pytest.skip(
            "toetsbeelden niet op deze machine; controle is lokaal uitgevoerd (zie rapport)"
        )
    hashes = {
        hashlib.sha256(p.read_bytes()).hexdigest()
        for p in TOETS_BEELDEN.iterdir()
        if p.is_file()
    }
    assert hashes, "toetsmap is leeg: de controle zou vanzelf slagen"
    assert hashlib.sha256(BRON_PAD.read_bytes()).hexdigest() not in hashes
