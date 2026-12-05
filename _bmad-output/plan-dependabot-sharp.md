---
title: 'sharp 0.35.5 (PR-C)'
type: bugfix
ticket: ''
created: '2026-12-01'
status: built
baseline_revision: '1e9a942321ebe80d04bfa4deb80b6534d180a30e'
route: oneshot
route_source: auto
risk: medium
review: quick
review_source: pinned
lenses_ran: [quick-opus-bundled]
review_loop_iteration: 0
context: ['{project-root}/_bmad-output/specs/spec-dependabot-critical-high/SPEC.md']
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** High Dependabot alerts 4, 8, 14, 51-53 on sharp 0.33.5.

**Approach:** CAP-5 of the SPEC: sharp 0.35.5 in apps/api and packages/ml; the runtime stage of the root Dockerfile fails the build unless sharp >= 0.35.5 and encodes a PNG. Success: .github/tests/test_dependency_security.py passes, api type-check and tests stay green, image comparison recorded.

</frozen-after-approval>

## Implementation Notes

Route gate: intent gaps none; irreversibles none (revert PR restores; stored hashes are over raw upload bytes); under 100 hand-written lines -> oneshot. Implementation on haiku, review on opus per the task brief.

- Pins: apps/api and packages/ml `sharp` set to exact `0.35.5`. Lockfile refreshed with `pnpm install --lockfile-only` then `--frozen-lockfile` (ONNXRUNTIME_NODE_INSTALL=skip). No sharp below 0.35.5 left in pnpm-lock.yaml; no overrides added. Lockfile also moved sharp's transitive deps (@img/sharp-libvips 1.3.4, @img/colour, @emnapi/runtime, semver 7.8.6) and dropped color@4.2.3.
- Dockerfile runtime: two single-line `RUN node -e` gates after `USER appuser`. Version gate and PNG-encode gate both pass locally from apps/api (exit 0; negative check: 0.33.5 and 0.35.4 exit 1). Node resolves `sharp` from cwd `/app`; `/app/node_modules` comes from the backend-builder, which copies `.npmrc` (shamefully-hoist=true), so the root symlink exists. Not verified inside the image (no docker build, per brief).
- Checks: security test 9/9 OK; `npm run type-check` exit 0; `vitest run` 117 files passed, 9 skipped; 1687 tests passed, 2 skipped, 67 todo.
- versions.md: bullet added under 1 december 2026 / Beveiliging: onderdelen bijgewerkt.

## Changelog check 0.34/0.35 against apps/api/src, and image comparison

- `limitInputChannels` defaults to 5: images with more than 5 channels (e.g. CMYK TIFF with alpha and spot colours) are now refused cleanly (`InvalidImageError` / `LegacyImageError`) instead of processed. Kept as the safer default. How many real artworks have more than 5 channels is UNVERIFIED.
- `removeAlpha` now removes every alpha channel (`artwork-pipeline.ts`, `reference-content.ts`): matters only with more than one alpha channel.
- `rotate()` without angle now means `autoOrient()`: same behaviour; EXIF sample pixel-identical.
- x86-64-v2 CPU required: checked read-only on 2026-12-01, ACC-server (ACC) and PROD-server (prod) have it.
- Removed APIs (`failOnError`, `paletteBitDepth`, old `sharpen` options, `jp2k`) are not used; GIF no-loop default is irrelevant (no GIF output).
- Comparison 0.33.5 vs 0.35.5 (libvips 8.15.3 -> 8.18.7), synthetic images: JPEG, RGBA, grey, palette, 16-bit, EXIF-rotated, webp, TIFF, GIF: identical dimensions and pixels (normalized PNG size differs by under 100 bytes, far below `MAX_NORMALIZED_BYTES`).
- CMYK JPEG (with and without ICC profile) converts to sRGB differently: mean about 1.7/255, max 24-33, 5.5% of bytes differ by more than 8. A borderline CMYK reference could flip in `assertReferenceContent` (range > 8) and parity with `reference_content.py` shifts for CMYK input. Not measured on real artwork.
- `docker build` of the runtime stage not run locally (local Docker disk full); the gates first run in the acc image build, where a failure means no deploy (then revert).
- `test_cap5_docker_runtime_gate` checks the gate text only; negative run by hand: 0.33.5 and 0.35.4 exit 1.
- Deviation from the spec wording: the unused `sharp` dependency of `packages/ml` is removed instead of bumped.

## Review Triage Log

- medium, patched: CPU requirement not covered by the build gate -> checked both hosts.
- low, patched: deviations not recorded -> listed above.
- medium, noted: >5 channel images refused -> recorded as deliberate.
- medium, noted: CMYK colour shift -> recorded; reported to the coordinator.
- low, patched: unused sharp in packages/ml removed.
- low, noted: no local docker build; gate test is text-only.
