---
id: SPEC-dependabot-critical-high
companions: []
sources: []
---

> **Canonical contract.** This SPEC is the complete contract. Measurements are in `.memlog.md`.

# Dependabot critical and high alerts on acc

## Why

Mandate. GitHub reports 5 critical and 25 high alerts. They are measured on `main`, which is 485 commits behind `acc`; on `acc` none of them is solved yet. Delivered as small PRs to `acc`: PR-A = CAP-1..3 (critical), PR-B = CAP-4, PR-C = CAP-5. Strictly sequential: each PR branches from `acc` after the previous merge; the lockfile is regenerated, never hand-merged.

## Capabilities

- **CAP-1: jspdf removed** (alerts 17, 23, 28, 31-37)
  - **intent:** The web app no longer depends on the vulnerable PDF library, which only a never-called export function used.
  - **success:** `jspdf` and `jspdf-autotable` are absent from every `package.json` and from `pnpm-lock.yaml`; no source or build config references them; web type-check, tests and `vite build` pass; JSON and CSV export are unchanged: the `export.ts` diff only removes the two jspdf imports and `exportToPDF`, and a test asserts the CSV header row.
- **CAP-2: happy-dom removed** (alerts 26, 38, 39, 56)
  - **intent:** The unused test environment is gone.
  - **success:** `happy-dom` is absent from every `package.json` and from `pnpm-lock.yaml`; the dead `test` block in `apps/web/vite.config.ts` is gone; the web tests still run under jsdom. This closes the jsdom/happy-dom open point of story 20-15.
- **CAP-3: vitest 2.1.9** (alert 16)
  - **intent:** The test runner is on the patched 2.x release.
  - **success:** `vitest`, `@vitest/ui`, `@vitest/coverage-v8` resolve to 2.1.9 only; web and api suites pass (the api runs on the web copy, hoisted; the single resolved version guarantees which one).
- **CAP-4: vite 6.4.4** (alerts 40, 47)
  - **intent:** The web build tool is on the patched 6.x release.
  - **success:** the direct `vite` dependency of `apps/web` resolves to 6.4.4; web type-check, tests and `vite build` pass; `assetFileNames` in `vite.config.ts` no longer depends on a defined `assetInfo.name`; the ACC frontend is checked with a cache-free request and the served bundle name differs from before the deploy. The unit tests run on vitest's own vite 5, so `vite build` plus the ACC check are the only evidence for vite 6.4. Known dev-server-only change: hosts other than localhost are blocked by default.
- **CAP-5: sharp 0.35.5** (alerts 4, 8, 14, 51-53)
  - **intent:** Image processing runs on the patched release.
  - **success:** every `sharp` in `pnpm-lock.yaml` is >= 0.35.5; api type-check and tests pass; the 0.34/0.35 changelogs are checked against the sharp calls in `apps/api/src` and deviations recorded; a one-off comparison 0.33.5 vs 0.35.5 on the same sample images (dimensions, normalized PNG size, flatten/sRGB pixel values) is recorded, because `MAX_NORMALIZED_BYTES` and the `reference-content.ts`/`reference_content.py` parity depend on them; the runtime stage of the root `Dockerfile` fails the build unless the installed sharp is >= 0.35.5 and encodes a PNG on node:20-alpine (the image re-resolves, `--no-frozen-lockfile`); after deploy the ACC app container is healthy.

## Constraints

- No jump to a new major of a framework; record it with the reason instead.
- No model training, model data, object storage or database change; no paid external AI calls; no manual container action; `main` untouched.
- Lockfile diffs contain only the target packages and what they pull in: start from the `acc` lockfile, pnpm 9.15.0, no full re-resolve.
- Squash-merge only after `gh pr checks` is green (the ACC deploy does not wait for `ci-cd.yml`), with the full head SHA.
- Before every merge to `acc`: no training or long job on ACC, checked read-only (n8n uses it). Every push to `acc` also rebuilds and restarts the ML service.
- After every deploy: running commit and container health checked. Unhealthy: revert PR to `acc` (redeploys the previous code); previous commit SHA noted before merge.
- `versions.md` in the same commit: "Beveiligingsupdates van onderliggende onderdelen; voor gebruikers verandert er niets."

## Non-goals

- Medium and low alerts.
- Alert 42 (vitest < 3.2.6): needs a new major of the test framework. Development only.
- Alert 1 (fastify < 5.7.2), 9-12 (< 5.12.2) and 5 (@fastify/static <= 10.1.0): need fastify 5 and static 10, new majors with breaking plugin changes. Separate work.
- Transitive `vite` 5.x pulled in by vitest 2 (development only; moves with the vitest major). It is inside the range of alert 47, so that alert can stay open after `main` receives `acc`, until the vitest major or a dismissal.
- Stale references in `scripts/setup/*.sh` and `docs/` (never run in build or CI).
- Node 20 in the runtime image (sharp 0.35.5 needs >= 20.9.0, which it meets; CI uses 22).
- Closing alerts on GitHub: that follows when `main` receives `acc`.

## Success signal

ACC runs the merged commits healthy, and `pnpm-lock.yaml` on `acc` holds no version in the vulnerable range of any critical alert except alert 42, nor of the high alerts of jspdf, happy-dom, sharp and the direct vite.
