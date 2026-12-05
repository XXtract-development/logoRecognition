"""The ACC deploy waits for the test jobs of the same commit.
"""
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
import unittest

import yaml

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / '.github/scripts/wait-for-ci-tests.sh'
BUILD_PUSH = ROOT / '.github/workflows/build-push.yml'
CI = ROOT / '.github/workflows/ci-cd.yml'
DOCS = ROOT / 'docs/04-deployment/ci-bouwstraat.md'
SHA = 'a' * 40
JOBS = ['Test Node.js Apps', 'Test ML Service', 'Pipeline Smoke Test (Epic 9)']

# Fake gh: replays numbered answers per kind (runs, jobs-<id>); the last one repeats.
# An answer starting with ERR fails the call.
FAKE_GH = r'''#!/bin/bash
echo "$*" >> "$FAKE/calls"
case "$*" in
  *"/actions/workflows/ci-cd.yml/runs?"*) kind=runs;;
  *"/actions/runs/"*"/jobs"*) id="$*"; id="${id#*actions/runs/}"; kind="jobs-${id%%/*}";;
  *) echo "unexpected gh call: $*" >&2; exit 99;;
esac
n=$(( $(cat "$FAKE/$kind.count" 2>/dev/null || echo 0) + 1 )); echo "$n" > "$FAKE/$kind.count"
file="$FAKE/$kind.$n"
while [ ! -f "$file" ] && [ "$n" -gt 1 ]; do n=$((n - 1)); file="$FAKE/$kind.$n"; done
[ -f "$file" ] || { echo "no answer for $kind" >&2; exit 98; }
if head -c 3 "$file" | grep -q ERR; then echo "gh: Server Error (HTTP 502)" >&2; exit 1; fi
cat "$file"
'''


def run_list(*runs):
    return json.dumps({'total_count': len(runs), 'workflow_runs': [
        {'id': i, 'status': s, 'run_number': i} for i, s in runs]})


def job_list(conclusions=None, status='completed', **overrides):
    """All three jobs successful unless told otherwise; None drops a job."""
    conclusions = {name: 'success' for name in JOBS} | (conclusions or {})
    jobs = [{'name': n, 'status': 'completed' if c != 'pending' else 'in_progress',
             'conclusion': None if c == 'pending' else c}
            for n, c in conclusions.items() if c is not None]
    jobs.append({'name': 'E2E Tests', 'status': status, 'conclusion': 'failure'})
    return json.dumps({'total_count': len(jobs), 'jobs': jobs})


class WaitScriptTests(unittest.TestCase):
    def run_script(self, answers, **env):
        self.assertTrue(SCRIPT.exists(), 'wait-for-ci-tests.sh must exist')
        with tempfile.TemporaryDirectory() as temp:
            base = Path(temp)
            (base / 'bin').mkdir()
            gh = base / 'bin/gh'
            gh.write_text(FAKE_GH)
            gh.chmod(0o755)
            for kind, sequence in answers.items():
                for n, text in enumerate(sequence, 1):
                    (base / f'{kind}.{n}').write_text(text)
            result = subprocess.run(
                ['bash', str(SCRIPT)], capture_output=True, text=True, timeout=30,
                env={**os.environ, 'PATH': f"{base / 'bin'}:{os.environ['PATH']}", 'FAKE': temp,
                     'REPO': 'owner/repo', 'DEPLOY_SHA': SHA, 'POLL_SECONDS': '0',
                     'RUN_APPEAR_SECONDS': '1', 'WAIT_SECONDS': '2',
                     'GITHUB_STEP_SUMMARY': str(base / 'summary'), **env})
            calls = (base / 'calls').read_text() if (base / 'calls').exists() else ''
            return result.returncode, result.stdout + result.stderr, calls

    def test_passes_when_all_three_jobs_succeeded(self):
        # The failing E2E job in the same run does not block.
        code, out, calls = self.run_script({'runs': [run_list((7, 'completed'))], 'jobs-7': [job_list()]})
        self.assertEqual(code, 0, out)
        query = calls.splitlines()[0]
        for part in (f'head_sha={SHA}', 'branch=acc', 'event=push'):
            self.assertIn(part, query)
        self.assertNotIn('filter=latest', query)  # the runs endpoint has no filter
        self.assertIn('/jobs?filter=latest', calls)

    def test_a_job_that_did_not_succeed_blocks_and_names_the_recovery(self):
        for job in JOBS:
            for conclusion in ('failure', 'cancelled', 'skipped', 'timed_out'):
                with self.subTest(job=job, conclusion=conclusion):
                    code, out, _ = self.run_script({'runs': [run_list((7, 'in_progress'))],
                                                    'jobs-7': [job_list({job: conclusion})]})
                    self.assertEqual(code, 1, out)
                    self.assertIn(job, out)
                    self.assertIn('deploy-acc', out)

    def test_a_job_missing_from_a_completed_run_blocks(self):
        for job in JOBS:
            with self.subTest(job=job):
                code, out, _ = self.run_script({'runs': [run_list((7, 'completed'))],
                                                'jobs-7': [job_list({job: None})]})
                self.assertEqual(code, 1, out)
                self.assertIn(job, out)

    def test_no_run_at_all_blocks(self):
        code, out, _ = self.run_script({'runs': [run_list()]}, WAIT_SECONDS='20')
        self.assertEqual(code, 1, out)

    def test_waits_for_a_late_run_and_unfinished_jobs(self):
        code, out, calls = self.run_script({
            'runs': [run_list(), run_list((7, 'queued')), run_list((7, 'in_progress'))],
            'jobs-7': [job_list({'Pipeline Smoke Test (Epic 9)': None}, status='in_progress'),
                       job_list({'Test ML Service': 'pending'}), job_list()],
        }, RUN_APPEAR_SECONDS='20', WAIT_SECONDS='20')
        # The first jobs answer lacks a job while the run is still going: not a verdict.
        self.assertEqual(code, 0, out)
        self.assertGreaterEqual(calls.count('/jobs'), 3)

    def test_jobs_that_never_finish_block(self):
        code, out, _ = self.run_script({'runs': [run_list((7, 'in_progress'))],
                                        'jobs-7': [job_list({'Test ML Service': 'pending'})]})
        self.assertEqual(code, 1, out)

    def test_the_newest_run_of_the_commit_decides(self):
        code, out, calls = self.run_script({
            'runs': [run_list((7, 'completed'), (9, 'completed'))],
            'jobs-7': [job_list()], 'jobs-9': [job_list({'Test Node.js Apps': 'failure'})]})
        self.assertEqual(code, 1, out)
        self.assertNotIn('runs/7/', calls)

    def test_failed_reads_of_both_kinds_count_together(self):
        # One jobs read fails, then four runs reads: five failed reads in a row, so the wait ends
        # before the recovering answers are reached.
        code, out, _ = self.run_script({
            'runs': [run_list((7, 'in_progress'))] + ['ERR'] * 4 + [run_list((7, 'in_progress'))],
            'jobs-7': ['ERR', job_list()]}, WAIT_SECONDS='20', RUN_APPEAR_SECONDS='20')
        self.assertEqual(code, 1, out)

    def test_four_failed_reads_in_a_row_are_survived(self):
        code, out, _ = self.run_script({'runs': ['ERR'] * 4 + [run_list((7, 'completed'))],
                                        'jobs-7': [job_list()]}, WAIT_SECONDS='20', RUN_APPEAR_SECONDS='20')
        self.assertEqual(code, 0, out)

    def test_five_failed_reads_in_a_row_block(self):
        for answers in ({'runs': ['ERR'] * 5 + [run_list((7, 'completed'))], 'jobs-7': [job_list()]},
                        {'runs': [run_list((7, 'completed'))], 'jobs-7': ['ERR'] * 5 + [job_list()]}):
            with self.subTest(answers=list(answers)):
                code, out, _ = self.run_script(answers, WAIT_SECONDS='20', RUN_APPEAR_SECONDS='20')
                self.assertEqual(code, 1, out)

    def test_unreadable_answers_block(self):
        good = [run_list((7, 'completed'))]
        for name, answers in {
            'runs not json': {'runs': ['<html>']},
            'runs without field': {'runs': ['{"message":"x"}']},
            'jobs not json': {'runs': good, 'jobs-7': ['<html>']},
            'jobs without field': {'runs': good, 'jobs-7': ['{"message":"x"}']},
            'empty answer': {'runs': ['']},
            'job without status': {'runs': good, 'jobs-7': [json.dumps({'jobs': [
                {'name': name, 'conclusion': 'success'} for name in JOBS]})]},
        }.items():
            with self.subTest(name):
                code, out, _ = self.run_script(answers)
                self.assertEqual(code, 1, out)

    def test_missing_sha_blocks(self):
        code, _, calls = self.run_script({'runs': [run_list()]}, DEPLOY_SHA='main')
        self.assertNotEqual(code, 0)
        self.assertEqual(calls, '')

    def test_default_limits(self):
        text = SCRIPT.read_text() if SCRIPT.exists() else ''
        for name, value in {'POLL_SECONDS': 30, 'RUN_APPEAR_SECONDS': 300, 'WAIT_SECONDS': 1800}.items():
            self.assertIn(f'${{{name}:-{value}}}', text)


class WiringTests(unittest.TestCase):
    def job(self):
        return yaml.safe_load(BUILD_PUSH.read_text())['jobs']['deploy-acc']

    def test_wait_step_runs_before_the_branch_moves(self):
        runs = [s.get('run', '') for s in self.job()['steps']]
        wait = [i for i, r in enumerate(runs) if 'wait-for-ci-tests.sh' in r]
        move = [i for i, r in enumerate(runs) if 'move-acc-deploy-branch.sh' in r]
        self.assertEqual((len(wait), len(move)), (1, 1))
        self.assertLess(wait[0], move[0])
        step = self.job()['steps'][wait[0]]
        self.assertNotIn('continue-on-error', step)
        self.assertNotIn('if', step)
        self.assertNotIn('if', self.job()['steps'][move[0]])
        for key, value in {'DEPLOY_SHA': '${{ github.sha }}', 'GH_TOKEN': '${{ github.token }}',
                           'REPO': '${{ github.repository }}'}.items():
            self.assertEqual(step['env'].get(key), value)
        self.assertEqual(set(step['env']), {'DEPLOY_SHA', 'GH_TOKEN', 'REPO'}, 'no limits overridden')

    def test_job_has_a_time_limit_above_the_wait(self):
        self.assertEqual(self.job()['timeout-minutes'], 40)

    def test_job_names_in_the_script_exist_in_the_ci_workflow(self):
        self.assertTrue(SCRIPT.exists())
        block = re.search(r'REQUIRED_JOBS=\((.*?)\)\n', SCRIPT.read_text(), re.S)
        self.assertIsNotNone(block)
        required = re.findall(r'"([^"]+)"', block[1] + ')')
        self.assertEqual(sorted(required), sorted(JOBS))
        names = [job.get('name') for job in yaml.safe_load(CI.read_text())['jobs'].values()]
        for name in required:
            self.assertIn(name, names)

    def test_runbook_describes_the_wait_and_the_recovery(self):
        text = DOCS.read_text()
        for needle in ('wait-for-ci-tests.sh', 'Test Node.js Apps', 'Re-run failed jobs'):
            self.assertIn(needle, text)


class RootImageTests(unittest.TestCase):
    def test_every_install_uses_the_lockfile(self):
        installs = [line for line in (ROOT / 'Dockerfile').read_text().splitlines()
                    if line.startswith('RUN') and 'pnpm install' in line]
        self.assertEqual(len(installs), 2)
        for line in installs:
            self.assertIn('--frozen-lockfile', line)
            self.assertNotIn('--no-frozen-lockfile', line)


if __name__ == '__main__':
    unittest.main()
