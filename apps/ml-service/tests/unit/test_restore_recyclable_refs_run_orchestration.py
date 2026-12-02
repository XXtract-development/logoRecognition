"""SPEC-deferred-cleanup-2 CAP-2 — orkestratie van restore_recyclable_refs.run().

Mocks op de bronmodules (run() importeert ze binnen de functie); geen database,
MinIO of model. Tellingen worden uit de eindregel gelezen.
"""

from contextlib import asynccontextmanager
from unittest.mock import AsyncMock, MagicMock

import numpy as np
import pytest

import scripts.restore_recyclable_refs as mod
from app.core.config import settings


class _Conn:
    in_txn = False
    entered = 0

    def transaction(self):
        outer = self

        @asynccontextmanager
        async def _t():
            outer.in_txn = True
            outer.entered += 1
            try:
                yield
            finally:
                outer.in_txn = False

        return _t()


def _rows(n):
    return [
        {"id": f"r{i}", "storage_path": f"p{i}.png", "variant_label": f"v{i}"}
        for i in range(n)
    ]


@pytest.fixture
def env(monkeypatch):
    """Patch model_manager/db_service/storage_service + helpers; geeft handles terug."""
    import importlib
    import sys

    # run() doet `from <module> import ...`: patch het object dat in sys.modules
    # staat (andere tests kunnen daar een stub plaatsen).
    for name in (
        "app.ml.model_manager",
        "app.services.database",
        "app.services.storage",
    ):
        if name not in sys.modules:
            importlib.import_module(name)
    mm = sys.modules["app.ml.model_manager"]
    dbm = sys.modules["app.services.database"]
    st = sys.modules["app.services.storage"]

    conn = _Conn()
    model = MagicMock(is_loaded=True, load_models=AsyncMock())

    @asynccontextmanager
    async def _get_connection():
        yield conn

    db = MagicMock(
        get_connection=_get_connection, reindex_reference_embeddings=AsyncMock()
    )
    monkeypatch.setattr(mm, "model_manager", model, raising=False)
    monkeypatch.setattr(dbm, "db_service", db, raising=False)
    storage = MagicMock()
    monkeypatch.setattr(st, "storage_service", storage, raising=False)

    h = MagicMock(model=model, db=db, conn=conn, rows=[], embeds={}, write={})

    async def dead(_conn):
        return h.rows

    async def load(_m, _s, row):
        assert not conn.in_txn, "transactie per ref, niet om de hele lus"
        assert _m is model, "model_manager moet doorgegeven worden"
        assert _s is storage, "storage_service moet doorgegeven worden"
        return h.embeds.get(row["id"], np.ones(settings.EMBEDDING_DIM, np.float32))

    async def write(_c, ref_id, _emb):
        assert conn.in_txn, "_write_ref moet binnen conn.transaction() draaien"
        return h.write.get(ref_id, "restored")

    h.load = AsyncMock(side_effect=load)
    h.writer = AsyncMock(side_effect=write)
    monkeypatch.setattr(mod, "_dead_refs", dead)
    monkeypatch.setattr(mod, "_load_and_embed", h.load)
    monkeypatch.setattr(mod, "_write_ref", h.writer)
    return h


@pytest.mark.asyncio
async def test_dry_run_writes_nothing_returns_0(env, capsys):
    env.rows = _rows(3)
    assert await mod.run(False) == 0
    env.load.assert_not_called()
    env.writer.assert_not_called()
    env.db.reindex_reference_embeddings.assert_not_called()
    assert "Dry-run" in capsys.readouterr().out


@pytest.mark.asyncio
async def test_apply_counts_each_outcome_and_reindexes_once(env, capsys):
    env.rows = _rows(4)
    env.embeds = {"r1": "skip-load", "r2": "skip-embed"}
    env.write = {"r3": "skip-exists"}
    assert await mod.run(True) == 0
    out = capsys.readouterr().out
    assert (
        "hersteld: 1, al-actief/embedding: 1, niet-laadbaar: 1, embedding-fout: 1"
        in out
    )
    env.db.reindex_reference_embeddings.assert_awaited_once()


@pytest.mark.asyncio
async def test_reindex_failure_is_not_fatal(env, capsys):
    env.rows = _rows(1)
    env.db.reindex_reference_embeddings.side_effect = RuntimeError("boem")
    assert await mod.run(True) == 0
    assert "REINDEX faalde" in capsys.readouterr().err


@pytest.mark.asyncio
async def test_nothing_restored_returns_1_without_reindex(env):
    env.rows = _rows(2)
    env.embeds = {"r0": "skip-load", "r1": "skip-load"}
    assert await mod.run(True) == 1
    env.db.reindex_reference_embeddings.assert_not_called()


@pytest.mark.asyncio
async def test_all_already_present_returns_0_without_reindex(env):
    env.rows = _rows(2)
    env.write = {"r0": "skip-exists", "r1": "skip-exists"}
    assert await mod.run(True) == 0
    env.db.reindex_reference_embeddings.assert_not_called()


@pytest.mark.asyncio
async def test_no_dead_refs_returns_0(env):
    assert await mod.run(True) == 0
    env.db.reindex_reference_embeddings.assert_not_called()


@pytest.mark.asyncio
async def test_loads_models_when_not_loaded(env):
    env.model.is_loaded = False
    await mod.run(False)
    env.model.load_models.assert_awaited_once()


@pytest.mark.asyncio
async def test_does_not_reload_models_when_loaded(env):
    await mod.run(False)
    env.model.load_models.assert_not_awaited()


@pytest.mark.asyncio
async def test_each_write_runs_in_its_own_transaction(env):
    env.rows = _rows(3)
    assert await mod.run(True) == 0
    assert env.writer.await_count == 3  # nep-write asserteert in_txn per aanroep
    assert env.conn.entered == 3
