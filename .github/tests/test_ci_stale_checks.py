"""Item 321: checks that only ran on main/develop must run and block on PRs to acc."""
from pathlib import Path
import json
import re
import unittest
import yaml

ROOT = Path(__file__).resolve().parents[2]
CI = yaml.safe_load((ROOT / '.github/workflows/ci-cd.yml').read_text())
ML_TESTS = [f'tests/test_{n}.py' for n in
            ('artwork_processing', 'localization_multiscale', 'localization_precision', 'pipeline_endpoint')]


SCAN_SCRIPT = """
test "$(git rev-list --count "$BASE_SHA..$HEAD_SHA")" -gt 0
rm -f .gitleaks.toml .gitleaksignore
docker run --rm --user "$(id -u):$(id -g)" -v "$PWD:/repo" ghcr.io/gitleaks/gitleaks:v8.30.1 git /repo --log-opts="$BASE_SHA..$HEAD_SHA --diff-merges=remerge" --ignore-gitleaks-allow --redact=100 --no-banner --no-color --verbose 2>&1 | tee "$RUNNER_TEMP/gitleaks.log"
if grep -qE '^[0-9:]+[AP]M ERR ' "$RUNNER_TEMP/gitleaks.log"; then exit 1; fi
"""


def commands(script):
    """The commands of a run block, comments dropped and continuations joined."""
    joined = script.replace('\\\n', ' ')
    return [' '.join(line.split()) for line in joined.splitlines()
            if line.strip() and not line.strip().startswith('#')]


def blocking_step(job_name, needle):
    """The one step of `job_name` that mentions `needle`, proven unable to swallow a failure."""
    assert job_name in CI['jobs'], f'job {job_name} is missing'
    job = CI['jobs'][job_name]
    steps = [s for s in job['steps'] if needle in s.get('run', '') + ' ' + s.get('uses', '')]
    assert len(steps) == 1, f'{job_name}: expected one step with {needle!r}, found {len(steps)}'
    for scope in (job, steps[0]):
        assert not scope.get('continue-on-error'), f'{job_name} must be blocking'
    assert 'defaults' not in CI and 'defaults' not in job, 'a default shell could drop -e'
    assert steps[0].get('shell') in (None, 'bash'), 'a custom shell could drop -e'
    assert 'if' not in steps[0], f'{job_name}: the check must not be conditional'
    return job, steps[0]


class StaleChecksTests(unittest.TestCase):
    def test_pull_requests_and_pushes_to_acc_trigger_ci(self):
        triggers = CI[True]  # YAML 1.1 reads the `on` key as boolean True
        for event in ('pull_request', 'push'):
            self.assertIn('acc', triggers[event]['branches'])

    def test_ac1_api_postgres_integration_tests_run(self):
        job, step = blocking_step('test-node', '@logo-recognition/api test:integration')
        self.assertNotIn('if', job)
        self.assertEqual(commands(step['run']),
                         ['pnpm --fail-if-no-match --filter @logo-recognition/api test:integration'])
        scripts = json.loads((ROOT / 'apps/api/package.json').read_text())['scripts']
        self.assertEqual(scripts['test:integration'], 'bash scripts/run-pg-integration-tests.sh')

    def test_ac2_repository_level_ml_tests_run(self):
        job, step = blocking_step('test-ml-service', ML_TESTS[0])
        self.assertNotIn('if', job)
        self.assertEqual(step['run'].split(), ['python', '-m', 'pytest', '-q', *ML_TESTS])
        for path in ML_TESTS:
            self.assertNotRegex((ROOT / path).read_text(),
                                r'(?m)^\s*@pytest\.mark\.(skip|xfail)|pytest\.(skip|importorskip)\(|^pytestmark')

    def test_ac3_dependency_review_blocks_high_in_all_scopes(self):
        job, step = blocking_step('dependency-review', 'actions/dependency-review-action@')
        self.assertEqual(job['if'], "github.event_name == 'pull_request'")
        # Exact: any extra input (warn-only, allow-ghsas, config-file, ...) can weaken the gate.
        self.assertEqual(step['with'], {'fail-on-severity': 'high',
                                        'fail-on-scopes': 'runtime, development, unknown'})

    def test_ac4_secret_scan_covers_only_pr_commits_and_redacts(self):
        job, step = blocking_step('secret-scan', 'gitleaks')
        self.assertEqual(job['if'], "github.event_name == 'pull_request'")
        checkout = next(s for s in job['steps'] if s.get('uses', '').startswith('actions/checkout@'))
        self.assertEqual(checkout['with'], {'fetch-depth': 0})
        self.assertEqual(step['shell'], 'bash')  # `shell: bash` adds pipefail
        self.assertEqual(step['env'], {'BASE_SHA': '${{ github.event.pull_request.base.sha }}',
                                       'HEAD_SHA': '${{ github.event.pull_request.head.sha }}'})
        self.assertEqual(commands(step['run']), commands(SCAN_SCRIPT))

    def test_ac5_new_jobs_are_read_only(self):
        for name in ('dependency-review', 'secret-scan'):
            self.assertIn(name, list(CI['jobs']))
            self.assertEqual(CI['jobs'][name]['permissions'], {'contents': 'read'})


if __name__ == '__main__':
    unittest.main()
