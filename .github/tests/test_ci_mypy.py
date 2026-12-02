"""CI mypy must really check the whole ML service and fail the job on any error."""
from pathlib import Path
import re
import subprocess
import sys
import unittest
import yaml

ROOT = Path(__file__).resolve().parents[2]
WORKFLOW = ROOT / '.github/workflows/ci-cd.yml'
ML_SERVICE = ROOT / 'apps/ml-service'


def ci_mypy_line():
    job = yaml.safe_load(WORKFLOW.read_text())['jobs']['test-ml-service']
    step = next(s for s in job['steps'] if s.get('name') == 'Run type checking')
    for scope in (job, step):
        assert not scope.get('continue-on-error'), 'type checking must be blocking'
    assert 'if' not in step, 'type checking must always run'
    return next(l.strip() for l in step['run'].splitlines() if l.strip().startswith('mypy '))


def ci_mypy_args():
    return ci_mypy_line().split()[1:]


class CiMypyTests(unittest.TestCase):
    def test_ci_command_cannot_swallow_a_mypy_failure(self):
        line = ci_mypy_line()
        self.assertNotRegex(line, r'[|;&]')

    def test_ci_command_resolves_the_package_root(self):
        self.assertIn('--explicit-package-bases', ci_mypy_args())

    def test_mypy_checks_all_files_and_passes(self):
        # Same arguments as CI; --platform linux so a local run matches the runner.
        result = subprocess.run(
            [sys.executable, '-m', 'mypy', *ci_mypy_args(), '--platform', 'linux'],
            cwd=ML_SERVICE, capture_output=True, text=True, timeout=600)
        output = result.stdout + result.stderr
        # A fatal stop ("Source file found twice") reports no checked file count.
        checked = re.search(r'(?:checked|no issues found in) (\d+) source files?', output)
        self.assertIsNotNone(checked, output)
        # A narrowed path or an exclude would leave files unread and pass silently.
        self.assertEqual(int(checked[1]), len(list((ML_SERVICE / 'app').rglob('*.py'))), output)
        self.assertNotIn('errors prevented further checking', output)
        self.assertEqual(result.returncode, 0, output)


if __name__ == '__main__':
    unittest.main()
