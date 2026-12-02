"""PR #64 review-bevindingen 1 en 6 — nulvector/NaN en geldige-vector-doorloop.

Geen database: nepverbinding. Een nulvector heeft geen cosine (pgvector -> NaN) en
mag nooit via de klem als 100%-match eindigen; een realistische vector moet in alle
drie de zoekfuncties door de guard en als float32-lijst op $1 landen.
"""

import ast
from contextlib import asynccontextmanager

import numpy as np
import pytest

from app.core.config import settings
from app.services.database import DatabaseService

D = settings.EMBEDDING_DIM


class _Conn:
    def __init__(self, rows):
        self.rows = rows
        self.fetches = []

    def transaction(self):
        @asynccontextmanager
        async def _t():
            yield

        return _t()

    async def execute(self, sql, *args):
        return "SELECT 1"

    async def fetch(self, sql, *args):
        self.fetches.append((sql, args))
        return self.rows


def _svc(conn):
    svc = DatabaseService()

    @asynccontextmanager
    async def _cm():
        yield conn

    svc.get_connection = _cm  # type: ignore[method-assign]
    return svc


def _vec():
    rng = np.random.default_rng(7)
    v = rng.normal(size=D)  # float64, zoals een model-uitvoer kan zijn
    return v / np.linalg.norm(v)


def _ref_row(sim):
    return {
        "reference_logo_id": "id-1",
        "t3777_code": "FSC",
        "variant_label": "v1",
        "similarity": sim,
    }


async def _call(svc, method, v):
    if method == "by_codes":
        return await svc.find_similar_references_by_codes(
            v, ["FSC"], limit=1, threshold=0.0
        )
    return await getattr(svc, method)(v, limit=1, threshold=0.0)


REF_METHODS = ["find_similar_references", "by_codes"]
ALL_METHODS = REF_METHODS + ["find_similar_logos"]


@pytest.mark.asyncio
@pytest.mark.parametrize("method", ALL_METHODS)
async def test_zero_vector_is_rejected_before_connection(method):
    conn = _Conn([])
    with pytest.raises(ValueError, match="nulvector"):
        await _call(_svc(conn), method, np.zeros(D, dtype=np.float32))
    assert conn.fetches == []


ZEROISH = {
    "float64-onder-float32": np.full(D, 1e-50),
    "negatieve-nul": np.full(D, -0.0),
    "bijna-nul": np.full(D, 1e-22),
}


@pytest.mark.asyncio
@pytest.mark.parametrize("method", ALL_METHODS)
@pytest.mark.parametrize("name", list(ZEROISH))
async def test_zero_ish_vector_is_rejected(name, method):
    conn = _Conn([])
    with pytest.raises(ValueError, match="nulvector"):
        await _call(_svc(conn), method, ZEROISH[name])
    assert conn.fetches == []


@pytest.mark.asyncio
async def test_nan_similarity_row_in_find_similar_logos_is_no_match():
    row = {"similarity": float("nan"), "logo_id": "l1"}
    assert await _svc(_Conn([row])).find_similar_logos(_vec(), threshold=0.0) == []


@pytest.mark.asyncio
@pytest.mark.parametrize("method", REF_METHODS)
async def test_nan_similarity_row_is_no_match_not_100_percent(method):
    conn = _Conn([_ref_row(float("nan"))])
    out = await _call(_svc(conn), method, _vec())
    assert out == []


@pytest.mark.asyncio
@pytest.mark.parametrize("method", REF_METHODS)
async def test_finite_similarity_row_still_matches(method):
    out = await _call(_svc(_Conn([_ref_row(0.9)])), method, _vec())
    assert [r["similarity"] for r in out] == [0.9]


@pytest.mark.asyncio
@pytest.mark.parametrize("method", ALL_METHODS)
async def test_realistic_vector_passes_guard_and_binds_float32_list(method):
    conn = _Conn([])
    v = _vec()
    await _call(_svc(conn), method, v)
    _sql, args = conn.fetches[-1]
    bound = ast.literal_eval(args[0])
    assert len(bound) == D
    # float32-afronding van de invoer, niet de float64-invoer zelf
    assert bound == v.astype(np.float32).tolist()
    assert bound != v.tolist()
