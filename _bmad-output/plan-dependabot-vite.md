---
title: 'Vite 6.4.4 for the web app (PR-B)'
type: bugfix
ticket: ''
created: '2026-12-01'
status: built
baseline_revision: '0c633a5943ae4068a2b0df3f0a1a6ef73a6fab2c'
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

**Problem:** High Dependabot alerts 40 and 47 on the web build tool vite 6.0.3.

**Approach:** CAP-4 of the SPEC: pin apps/web vite to 6.4.4; assetFileNames no longer depends on a defined assetInfo.name. Success: .github/tests/test_dependency_security.py passes, web type-check, tests and vite build stay green.

</frozen-after-approval>

## Implementation Notes

Route gate: intent gaps none; irreversibles none (revert PR restores); under 100 hand-written lines -> oneshot. Implementation on haiku, review on opus per the task brief.

- Implemented: apps/web/package.json vite 6.0.3 -> 6.4.4; pnpm-lock.yaml regenerated with --lockfile-only, then --frozen-lockfile install ok (vite 6.4.4 resolved); vite.config.ts assetFileNames uses `assetInfo.names?.[0] ?? assetInfo.name ?? ''`; versions.md bullet added under 1 december 2026.
- Surprise: the PostToolUse formatter reformatted all of vite.config.ts on Edit (trailing commas across the file). Restored from HEAD and applied the one-line change via python; the diff is now one line.
- Verified: test_dependency_security.py 7 tests OK; type-check exit 0; vitest 34 files passed, 2 skipped, 201 tests passed, 20 todo, 0 failed; vite build exit 0 (PWA 38 precache entries).
- Not exercised: the build emits only assets/css, so the img branch of assetFileNames was not hit by the build.

Review fixes: assetFileNames now uses path.extname with a 'misc' fallback (removes TS2345; built file set unchanged); CI gets a `vite build` step. The 201 web unit tests run on vitest's vite 5 and are no evidence for vite 6.4; evidence is `vite build` (local, CI) and the Docker build log for the merge commit.

## Review Triage Log

- medium, patched: extType possibly undefined (TS2345), dotless/multi-dot names -> path.extname.
- low, patched: guard test only matched text of the old expression -> asserts the new one.
- medium, deferred: tsconfig.node.json type-check in CI blocked by an older TS2769 in vitest.config.ts (vite 5 vs 6 plugin types).
- medium, patched: ACC bundle name does not prove the vite version -> evidence is the image build log.
- medium, patched: no web build on PRs -> CI step added.
- low, noted: unit tests are not evidence for vite 6.4.
- low, rejected: dev server host check; ACC does not use the dev server, local use is via localhost.
- false: lockfile changes only vite and its esbuild.
- low, patched: plan frontmatter closed; handover left untracked.
