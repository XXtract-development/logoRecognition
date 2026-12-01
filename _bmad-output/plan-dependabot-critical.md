---
title: 'Resolve critical Dependabot alerts (PR-A)'
type: bugfix
ticket: ''
created: '2026-12-01'
status: built
baseline_revision: 'd9591f287c808b6ef2002e0afb8c59d7c80ebf7f'
route: oneshot
route_source: auto
risk: low
review: quick
review_source: pinned
lenses_ran: [quick-opus-bundled]
review_loop_iteration: 0
context: ['{project-root}/_bmad-output/specs/spec-dependabot-critical-high/SPEC.md']
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** Critical Dependabot alerts on jspdf, happy-dom and vitest are open on acc.

**Approach:** CAP-1, CAP-2, CAP-3 of the SPEC: remove jspdf, jspdf-autotable (with the never-called exportToPDF) and happy-dom (with the dead test block in vite.config.ts), pin vitest, @vitest/ui, @vitest/coverage-v8 to 2.1.9. Success: .github/tests/test_dependency_security.py passes and web/api type-check and tests stay green.

</frozen-after-approval>

## Implementation Notes

Route gate: intent gaps none; irreversibles none (revert PR restores); footprint under 100 hand-written lines (package.json, export.ts, vite.config.ts, versions.md, lockfile) -> oneshot. Implementation on haiku and review on opus per the task brief.

- Lockfile: first `pnpm install --no-frozen-lockfile` kept `happy-dom@15.11.7` as a resolved optional peer of vitest (via the hoisted copy). Removed its two stale entries (packages and snapshots) from the lockfile, then re-ran the same install; pnpm regenerated the rest. Remaining `happy-dom` text is vitest's peer metadata only.
- Lockfile unrelated movement: `@paulirish/trace_engine@0.0.59` (lighthouse chain) now resolves `third-party-web` 0.29.0 -> 0.30.0 and `legacy-javascript` 0.0.1 -> 0.0.4. `entities@4.5.0` and `whatwg-mimetype@3.0.0` are dropped (happy-dom only); `jsdom` keeps `whatwg-mimetype@4.0.0`.
- Formatter hook rewrote `vite.config.ts` and quoted CSV keys in `export.ts` on edit; both files were rewritten from HEAD with only the planned changes, so the diff holds no formatting noise.

## Verification

**Commands:**
- `python3 -m unittest discover -s .github/tests -p test_dependency_security.py` -- expected: OK
- `cd apps/web && npx tsc --noEmit && npx vitest run --maxWorkers=2 --minWorkers=1 && npx vite build` -- expected: pass
- `cd apps/api && npx tsc --noEmit && npx vitest run --maxWorkers=2 --minWorkers=1` -- expected: pass
- `pnpm install --frozen-lockfile` -- expected: pass

- Orchestrator check: lockfile regenerated from the acc lockfile with only happy-dom's stale peer entries pre-removed (pnpm keeps a resolved optional peer otherwise). legacy-javascript and third-party-web also move (dev only, lighthouse chain: pnpm re-resolves them on any lockfile write).
- The lockfile also gains/changes `deprecated:` metadata lines (opentelemetry, eslint, uuid, cron-parser and others): registry metadata pnpm writes, no version change.
- Results 2026-12-01: dependency tests 5/5 (.github/tests total 40 OK); frozen-lockfile install ok; web tsc ok, 201 tests, vite build ok; api tsc ok, 1687 tests; pnpm lint exit 0.

## Review Triage Log

- low/patch: unmentioned `deprecated:` metadata in lockfile — recorded above.
- low/patch: story 20-15 open point not updated — note added there.
- low/patch: jspdf reference test only covered two files — now all tracked sources under apps/, packages/, Dockerfile.
- low/patch: tests/* manifests not checked — added.
- low/patch: CSV test left globals changed — vi.spyOn.
- low/patch: no recorded results — recorded above.
