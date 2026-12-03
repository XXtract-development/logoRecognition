---
title: 'ACC storage image: point at the locally preserved MinIO build'
type: bugfix
ticket: ''
created: '2026-12-03'
status: built
baseline_revision: '814c90067b5062ca7ff766d3d6feed573ef5c589'
route: oneshot
route_source: auto
risk: high
review: quick
review_source: pinned
lenses_ran: [quick]
review_loop_iteration: 0
context: []
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** ACC is down: `docker-compose.acc.yml` pins a MinIO digest with `pull_policy: never`, that image is gone from the ACC host and cannot be downloaded anywhere.

**Approach:** Point the ACC MinIO service at the local tag `localhost/logo-recognition/minio:RELEASE.2025-09-07T16-13-09Z` (same image ID `sha256:69b2ec208575…` as before, copied read-only from production). Change nothing else. Coordinator approved this route.

**Success signal:** ACC health 200, app/ML/MinIO running, an existing object readable.

</frozen-after-approval>

## Suggested Review Order

## Implementation Notes

Route gate: intent gaps none; irreversibles none (one line, revertable); footprint two files. Before the change: `.minio.sys` copied to `recovery-20261203/`, image saved there as tar (sha256 26f2220e…7d5), loaded and tagged on the ACC host; image ID and rootfs layers equal to production. Test pin updated first and seen failing.

## Plan Change Log

## Review Triage Log

One Opus pass (quick lens): no blocker.

- important, deferred to coordinator -- image can be pruned again: reported with a proposal; tar kept in `recovery-20261203/` (reload: `docker load -i <tar> && docker tag sha256:69b2ec208575... localhost/logo-recognition/minio:RELEASE.2025-09-07T16-13-09Z`).
- medium, patched -- tag name resolved to Docker Hub: prefixed with `localhost/`.
- low, rejected -- fresh host has no image: unchanged from the digest pin.
- nit, patched -- older spec names the digest: note appended to `ci-contract.md`.

## Verification

**Commands:**
- `python3 -m unittest discover -s .github/tests` -- expected: all pass (mypy test needs mypy installed)
