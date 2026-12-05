---
title: 'Geen persoonlijke paden, beoordelaarnummers of downloadlinks in de openbare werkboom'
type: chore
ticket: '2'
created: '2026-12-05'
status: built
baseline_revision: 'f278bed6ba0c2aa112498d9dafea4370f066fcd6'
route: full
route_source: auto
risk: low
review: quick
review_source: pinned
lenses_ran: [quick]
review_loop_iteration: 0
context:
  - '{project-root}/_bmad-output/backlog/story-geen-persoonlijke-paden-en-herkomstlinks.md'
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** The public working tree still holds personal home paths, reviewer ids, source download links and the internal media host.

**Approach:** Replace them with neutral or location-derived values so that every reader keeps working. The failing tests in `.github/tests/test_comment_hosts.py` and the story (context) define done.

## Boundaries & Constraints

**Always:** Public repository: never write a real host, customer, brand or personal name into any new text, comment or commit message. Replace by pattern, not by listing names in a committed file. One-off helper scripts live outside the repository.

**Never:** Do not edit the tests to make them pass (report a wrong test instead). No push, PR or merge. No history rewrite. No retraining; weights, bias, support, labels, policy and model version stay equal. GTIN and GLN stay. Do not touch the existing guard exceptions' production tooling, `.agents`, `_bmad`, `.claude`. Do not repair old scripts that point at folders that no longer exist. Do not start servers or run these shell scripts.

</frozen-after-approval>

## Route Gate

Intent gaps: none. Irreversibles: none (history kept; a merge is revertable). Footprint: about 70 files, more than 100 lines. Route: full.

## Code Map

- `git grep -I -l -P '/Users/|-Users-|pytest-of-' -- . ':(exclude).github/tests'` -- the files to change (49 with a home path, a few more with a derived form).
- 12 shell scripts, 3 Python and 2 Node files -- listed in the test as `SHELL_SCRIPTS`, `PYTHON_SCRIPTS`, `NODE_SCRIPTS`, with the exact root expression each must use.
- `scripts/development/shrink_pngs.sh` -- the path is a usage example in a comment only: use a placeholder.
- `apps/ml-service/app/assets/ghs/specialist/{model,manifest}.json` -- provenance. Loader `app/services/ghs_specialist.py` checks the manifest sha256 against model.json bytes.
- `apps/ml-service/scripts/ghs-specialist.md` -- states the model checksum (update it) and names one brand source group in the training paragraph (make it generic).
- 3 documents name the internal media host, 2 name the product file storage host -- the test output of `test_no_tracked_file_names_them` lists them.

## Tasks & Acceptance

**Execution:**
- [x] `apps/ml-service/app/assets/ghs/specialist/{model,manifest}.json` -- with a throwaway script outside the repo: one global mapping, built by walking model.json first, then manifest.json. (a) every entry of any `reviewerIds` list -> `reviewer-NN` (same id, same number); (b) every string holding `://`, in every field (`sourceURL`, `sourceURLs`, `productJoins[].source_url`, any other), except inside sources with `officialReference` true -> `https://media.unset.invalid/source-NN` (same original, same number; different, different; an existing neutral link with a file name is renumbered too); (c) each `familyId` that is not `production-gtin:*`, `PROVISIONAL_SOURCE_PRODUCT_COMPONENT:*` or `ccohs-official-*` -> `supplier-group-NN-provisional`, replacing that value wherever it occurs. NN is two digits in order of first appearance. Write model.json as `json.dumps(sort_keys=True, separators=(",", ":")) + "\n"`, manifest.json as `json.dumps(indent=2) + "\n"` (both verified byte-identical on the unchanged files), then set manifest `sha256` to the new model.json bytes.
- [x] `apps/ml-service/scripts/ghs-specialist.md` -- new checksum; remove the brand name (call it one provisional supplier source group); model version unchanged; keep the existing sentence the test checks.
- [x] shell scripts -- add the `SHELL_ROOT` line near the top (after the shebang and `set` lines) and replace `/Users/<name>/Documents/projects/logoRecognition` with `$REPO_ROOT`. Every use sits inside double quotes (add them where the word was unquoted, so a repo path with spaces works). Inside a single-quoted string, close and reopen or switch quoting so the variable expands; inside heredoc bodies only replace where the heredoc is unquoted, otherwise use a relative path.
- [x] Python files -- derive with `Path(__file__).resolve().parents[N]` (N in the test); a former worktree folder segment in the old path (the part directly after `logoRecognition/`) is dropped. Use `str(...)` where a string is needed.
- [x] Node files -- `const path = require('path');` and `const REPO_ROOT = path.resolve(__dirname, '..', '..');`, build paths with `path.join(REPO_ROOT, ...)`.
- [x] every other file with a home path -- replace by pattern `/(Users|home)/<segment>` -> `~` (keep `/home/node|runner|appuser` and `/Users/Shared`). Also truncated path forms in logs that still carry part of the name (lines with `...`). `-Users-<name>-Documents-` -> `-Users-x-Documents-`; `pytest-of-<name>` -> `pytest-of-user`. `coverage.xml` `<source>` becomes `.`. JSON and XML must still parse. After this, `git grep -i` for the full local account name (`id -un`) must return nothing outside `.git`. Only the full name is checked; a first name in running text is outside this story.
- [x] documents naming the media host or storage host -- replace the host with `media.unset.invalid`; replace a full storage link's whole path with `https://media.unset.invalid/source`, keeping a generic `{GLN}/{GTIN}` pattern text if it explains a naming rule.

**Acceptance Criteria:**
- Given the changed tree, when `python3 -m unittest discover -s .github/tests -p test_comment_hosts.py` runs, then all tests pass.
- Given the old model files from `origin/acc` with the same mapping applied, when compared with the new ones, then they are equal apart from the manifest checksum.
- Given the merged change is deployed to ACC, when the ACC health check runs, then it answers 200, and `load_model()` in the running ML container returns the unchanged model version with a checksum that matches `manifest.json`.

## Implementation Notes

- Model: `model.json`/`manifest.json` neutralised with a throwaway script (outside the repo). 64 reviewer ids, 39 links, 1 brand family group; the official CCOHS links are kept. Structure compared to `origin/acc`: only string values and the manifest checksum changed. Checksum now `6134aa70dfde2a1a9eea2db08792d18704e51e0090e272f535b9fb8b4ba651db`.
- `-Users-<name>-Documents-` became `-Users-<user>-Documents-`, not `-Users-x-Documents-`: the test's derived-path pattern also rejects `-Users-x-Documents-`.
- Two files outside the plan's list needed a fix to pass the guard: `reference-contract-full-python-clean.log` (relative `../../Users/<name>` form) and `traceability/logo-scan-k4aa-gate.json` (a waiver record named the owner in full; now `projecteigenaar`).
- Left as is, outside the plan's verification: the owner's first name in prose in about 170 tracked files (a case-insensitive grep for the first name). A decision for the owner: replace in prose, or accept.
- Not run: `apps/ml-service` model tests (numpy and OpenCV are not installed here). `test_ci_mypy` fails because mypy is not installed in this environment (unrelated to this change).
- Left in place: a catalog host named in the `19-1-spike...md` (not a media or storage host, so outside the guard).

- Checks after the implementer (main agent): shell paths passed through `eval` are now quoted and escaped (probed with a repo path containing spaces); an archived doc snippet uses `$HOME` inside double quotes; the brand of the renamed source group was also named in two training notes and is now generic there. Model tests: 134 passed. One-off model compare against `origin/acc`: equal apart from the mapped values and the manifest checksum.

## Plan Change Log

## Review Triage Log

One bundled round (Opus, all angles). Final: `python3 -m unittest discover -s .github/tests` 128 run, 1 failure (mypy not installed locally).

| # | Finding | Verdict | Route and evidence |
|---|---------|---------|--------------------|
| 1 | Plan claimed that parts of the account name are gone; a first name is still in running text | medium | patch (plan wording corrected); the first name itself is outside the story: deferred |
| 2 | Plan wrote a catalog host out in full | medium | patch |
| 3 | Bare `.stage.<domain>` form passed the guard (2 documents) | medium | patch (shape and both documents) |
| 4 | Guard missed relative, truncated, escaped and Windows home paths | medium | patch, with positive cases |
| 5 | Derived folder names only matched one form | low | patch |
| 6 | Lockfile skipped by the personal-path scan | low | patch; no undecodable tracked file holds a home path |
| 7 | Model checks covered only part of both documents | medium | patch (whole documents, no UUID, equal provenance); a brand in another field cannot be tested without a name list: deferred |
| 8 | Relocation test did not see unquoted or quoted-heredoc use | low | patch |
| 9 | Model note made a false claim about the previous checksum | medium | patch (original wording restored) |
| 10 | Repository path pasted into a JS template literal | low | patch (passed through the environment) |
| 11 | Per-account temporary folder id left in two logs | low | patch and guard shape |
| 12 | Plan lacked the check after merge | low | patch (criterion added) |

## Verification

Results (run in the worktree, 5 Dec 2026):
- Target module: 23 tests OK. All `.github/tests` modules: 128 run, 1 failure, which is `test_ci_mypy` (mypy missing in this environment).
- The full local account name (`id -un`) in tracked files: 0 hits. Parts of the name were not checked; a first name in running text is outside this story.
- `bash -n` on every changed shell script: OK. `json.tool` on every changed JSON, and `coverage.xml` parses: OK. `node --check` on `tests/validation/*.js`: OK. `compile()` on the changed Python files: OK.

**Commands:**
- `python3 -m unittest discover -s .github/tests -p test_comment_hosts.py` -- expected: OK
- `git grep -I -i -c "$(id -un)"` -- expected: no output
- `for f in $(git diff --name-only origin/acc -- '*.sh'); do bash -n "$f" || echo "$f"; done` -- expected: no output
- `for f in $(git diff --name-only origin/acc -- '*.json'); do python3 -m json.tool "$f" >/dev/null || echo "$f"; done` -- expected: no output
- `for f in tests/validation/*.js; do node --check "$f"; done` -- expected: no output
