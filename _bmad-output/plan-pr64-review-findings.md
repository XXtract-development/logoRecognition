---
title: 'PR #64 review findings (item 247)'
type: bugfix
ticket: ''
created: '2026-12-02'
status: built
baseline_revision: '26a69d96603b1c4460c75cfc555323eab5393bcc'
route: oneshot
route_source: auto
risk: low
review: quick
review_source: pinned
lenses_ran: [quick]
review_loop_iteration: 0
context: []
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** A zero query vector passes the guard added in PR #64; pgvector's cosine on it is NaN and the clamp `max(0,min(1,NaN))` turns that into similarity 1.0, so an arbitrary reference matches at 100%. Test gaps (transaction per ref, model/storage args, valid-vector path) and wrong trace evidence were also found.

**Approach:** Guard rejects a zero vector (ValueError "nulvector"); reference searches skip rows with non-finite similarity; add the missing tests; correct the trace. Route gate: no intent gaps, no irreversibles, footprint one source file plus tests.

</frozen-after-approval>

## Implementation Notes

Red run (ATDD): `pytest tests/unit/test_query_embedding_zero_nan_pr64.py ...` -> 5 failed, 43 passed, 1 skipped on acc code. Mutations of restore script (transaction removed, `_load_and_embed(None,None,r)`) now fail 4 and 5 tests.

## Verification

**Commands:**
- `pytest tests/unit/test_query_embedding_zero_nan_pr64.py tests/unit/test_query_embedding_guard.py tests/unit/test_restore_recyclable_refs_run_orchestration.py tests/unit/test_ivfflat_probes_19_14.py tests/unit/test_reference_pool_fingerprint_20_20.py` -- expected: all pass

Fix: `_validate_query_embedding` weigert norm < 1e-12 (nul en bijna-nul; pgvector sommeert a*a in float32, ~1e-23 per element underflowt); beide referentiezoekfuncties slaan rijen met niet-eindige similarity over (`database.py`). Tests: `test_query_embedding_zero_nan_pr64.py` (nieuw), run-orchestratie-test sterker (transactie per ref geteld, model/storage identiteit), `np.zeros` -> `np.ones` in twee bestaande tests.
Geen versions.md-regel: voor gebruikers verandert niets merkbaars.

## Review Triage Log

Quick-lens, Opus, 8 bevindingen:
- Trace niet gecorrigeerd -> real, patch (via bmad-testarch-trace).
- Bijna-nul query (1e-23) geeft 1.0 via pgvector-underflow -> medium (INFERENCE), patch: normdrempel + test.
- Nul-embedding aan referentiekant (`restore_recyclable_refs.py:102`) -> low, defer (deferred-work).
- Harvest-lussen breken op ValueError per crop -> low, defer (deferred-work).
- Transactie-test miste mutatie "om de hele lus" -> patch (entered==3, niet in_txn bij load).
- Geen NaN-test voor find_similar_logos -> patch (test toegevoegd).
- float32-randgevallen (1e-50, -0.0) ongetest -> patch (test toegevoegd).
- Mutatiecontrole van de plan-claims: alle gevangen (geen actie).
