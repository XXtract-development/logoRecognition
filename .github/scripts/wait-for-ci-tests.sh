#!/usr/bin/env bash
# Wait until the test jobs of DEPLOY_SHA succeeded in its newest push run of ci-cd.yml on acc.
# Exit 0 only when every required job succeeded. Every other outcome exits 1, so the next
# step (move-acc-deploy-branch.sh) does not run and acc-deploy stays where it is.
set -uo pipefail

: "${REPO:?Set REPO (owner/name)}"
: "${DEPLOY_SHA:?Set DEPLOY_SHA (the commit both images were built from)}"
POLL_SECONDS="${POLL_SECONDS:-30}"
RUN_APPEAR_SECONDS="${RUN_APPEAR_SECONDS:-300}"
WAIT_SECONDS="${WAIT_SECONDS:-1800}"
MAX_FAILED_READS=5
REQUIRED_JOBS=("Test Node.js Apps" "Test ML Service" "Pipeline Smoke Test (Epic 9)")
sha_re='^[0-9a-f]{40}$'
[[ "$DEPLOY_SHA" =~ $sha_re ]] || { echo "DEPLOY_SHA is no full commit: $DEPLOY_SHA" >&2; exit 1; }

fail() {
  echo "$1" >&2
  echo "acc-deploy is not moved. Once CI is green for this commit, use Re-run failed jobs on this run (job deploy-acc)." >&2
  exit 1
}

# Newest run of ci-cd.yml for this commit: "none" or "<run id> <status>". Exit 2 when unreadable.
RUN_PARSER='
import json, sys
try:
    runs = json.load(sys.stdin)["workflow_runs"]
    if not runs:
        print("none")
    else:
        newest = max(runs, key=lambda run: run["id"])
        print(newest["id"], newest["status"])
except (ValueError, KeyError, TypeError):
    sys.exit(2)
'

# Verdict over the required jobs: "ok", "pending" or "fail: <reason>". Exit 2 when unreadable.
JOB_PARSER='
import json, sys
run_status, names = sys.argv[1], sys.argv[2:]
try:
    jobs = {job["name"]: job for job in json.load(sys.stdin)["jobs"]}
except (ValueError, KeyError, TypeError):
    sys.exit(2)
pending = False
for name in names:
    job = jobs.get(name)
    if job is None:
        if run_status == "completed":
            print(f"fail: job {name} is missing from the completed run")
            sys.exit(0)
        pending = True
    elif job.get("status") != "completed":
        pending = True
    elif job.get("conclusion") != "success":
        conclusion = job.get("conclusion")
        print(f"fail: job {name} ended with {conclusion}")
        sys.exit(0)
print("pending" if pending else "ok")
'

runs_fails=0
jobs_fails=0
body=""
# One API read into $body; $2 is "runs" or "jobs". Five failed reads of the same kind in a row end the wait.
read_api() {
  local n
  if body=$(gh api "$1"); then
    if [[ "$2" == runs ]]; then runs_fails=0; else jobs_fails=0; fi
    return 0
  fi
  if [[ "$2" == runs ]]; then runs_fails=$((runs_fails + 1)); n=$runs_fails; else jobs_fails=$((jobs_fails + 1)); n=$jobs_fails; fi
  echo "API read failed ($n in a row): $1" >&2
  (( n >= MAX_FAILED_READS )) && fail "Five failed API reads in a row; giving up."
  return 1
}

start=$SECONDS
first_seen=""
while :; do
  if ! read_api "repos/$REPO/actions/workflows/ci-cd.yml/runs?head_sha=$DEPLOY_SHA&branch=acc&event=push&filter=latest&per_page=20" runs; then
    sleep "$POLL_SECONDS"
    continue
  fi
  if ! run=$(printf '%s' "$body" | python3 -c "$RUN_PARSER"); then
    fail "The answer for the CI run of $DEPLOY_SHA is not the expected JSON."
  fi
  if [[ "$run" == "none" ]]; then
    (( SECONDS - start >= RUN_APPEAR_SECONDS )) && fail "No push run of ci-cd.yml on acc for $DEPLOY_SHA within ${RUN_APPEAR_SECONDS} seconds."
    sleep "$POLL_SECONDS"
    continue
  fi
  read -r run_id run_status <<< "$run"
  [[ -n "$first_seen" ]] || first_seen=$SECONDS
  (( SECONDS - first_seen >= WAIT_SECONDS )) && fail "The test jobs of run $run_id did not finish within ${WAIT_SECONDS} seconds."

  if ! read_api "repos/$REPO/actions/runs/$run_id/jobs?filter=latest&per_page=100" jobs; then
    sleep "$POLL_SECONDS"
    continue
  fi
  if ! verdict=$(printf '%s' "$body" | python3 -c "$JOB_PARSER" "$run_status" "${REQUIRED_JOBS[@]}"); then
    fail "The answer for the jobs of run $run_id is not the expected JSON."
  fi
  case "$verdict" in
    ok) echo "The test jobs of $DEPLOY_SHA succeeded in run $run_id."; exit 0;;
    fail:*) fail "${verdict#fail: } in run $run_id.";;
  esac
  sleep "$POLL_SECONDS"
done
