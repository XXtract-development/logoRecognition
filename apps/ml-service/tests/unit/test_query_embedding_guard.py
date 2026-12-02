"""SPEC-deferred-cleanup-2 CAP-1 — queryvector-guard in de pgvector-zoekfuncties.

Een verkeerd gevormde of niet-eindige queryvector moet vóór de databaseaanroep een
duidelijke ValueError geven (geen verbinding geopend). Geen database nodig.
"""

import numpy as np
import pytest

from app.core.config import settings
from app.services.database import DatabaseService

D = settings.EMBEDDING_DIM


class _Boom:
    entered = False

    def __call__(self):
        _Boom.entered = True
        raise AssertionError("get_connection mag niet worden betreden")


def _svc():
    _Boom.entered = False
    svc = DatabaseService()
    svc.get_connection = _Boom()  # type: ignore[method-assign]
    return svc


def _call(svc, method, v):
    if method == "by_codes":
        return svc.find_similar_references_by_codes(v, ["X"])
    return getattr(svc, method)(v)


METHODS = ["find_similar_references", "by_codes", "find_similar_logos"]


BAD = {
    "te-kort": np.ones(D - 1, dtype=np.float32),
    "2d": np.ones((1, D), dtype=np.float32),
    "leeg": np.array([], dtype=np.float32),
    "nan": np.append(np.ones(D - 1, dtype=np.float32), np.nan),
    "inf": np.append(np.ones(D - 1, dtype=np.float32), np.inf),
    "tekst": ["a"] * D,
    "object": np.array([object()] * D, dtype=object),
}
MSG = {
    "nan": "niet-eindig",
    "inf": "niet-eindig",
    "tekst": "niet numeriek",
    "object": "niet numeriek",
}


@pytest.mark.asyncio
@pytest.mark.parametrize("method", METHODS)
@pytest.mark.parametrize("name", list(BAD))
async def test_bad_query_vector_raises_before_connection(name, method):
    svc = _svc()
    with pytest.raises(ValueError, match=MSG.get(name, "vorm")):
        await _call(svc, method, BAD[name])
    assert not _Boom.entered


@pytest.mark.asyncio
async def test_error_message_names_expected_and_got_shape():
    with pytest.raises(ValueError, match=r"\(1, %d\).*\(%d,\)" % (D, D)):
        await _svc().find_similar_references(np.ones((1, D), dtype=np.float32))


@pytest.mark.asyncio
async def test_empty_code_list_still_returns_empty_without_validation():
    assert await _svc().find_similar_references_by_codes(BAD["te-kort"], []) == []
