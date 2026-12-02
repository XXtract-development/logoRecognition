"""CI mypy must really check the ML service, and cleaned files must stay clean."""
from pathlib import Path
import re
import subprocess
import sys
import unittest
import yaml

ROOT = Path(__file__).resolve().parents[2]
WORKFLOW = ROOT / '.github/workflows/ci-cd.yml'
ML_SERVICE = ROOT / 'apps/ml-service'
# Files with zero mypy errors. Only ever add to this list.
CLEAN_FILES = ('app/api/artwork.py', 'app/services/storage.py')
# Errors still open elsewhere (item 321 part 2). Only ever lower this number.
MAX_ERRORS = 42


def ci_mypy_args():
    steps = yaml.safe_load(WORKFLOW.read_text())['jobs']['test-ml-service']['steps']
    run = next(s['run'] for s in steps if s.get('name') == 'Run type checking')
    line = next(l for l in run.splitlines() if l.strip().startswith('mypy '))
    return line.split('||')[0].split()[1:]


class CiMypyTests(unittest.TestCase):
    def test_ci_command_resolves_the_package_root(self):
        self.assertIn('--explicit-package-bases', ci_mypy_args())

    def test_mypy_checks_all_files_and_cleaned_files_have_no_errors(self):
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
        dirty = [l for l in output.splitlines()
                 if re.match(r'(%s):\d+: error:' % '|'.join(map(re.escape, CLEAN_FILES)), l)]
        self.assertEqual(dirty, [])
        total = [l for l in output.splitlines() if re.match(r'app/\S+:\d+: error:', l)]
        self.assertLessEqual(len(total), MAX_ERRORS, output)


if __name__ == '__main__':
    unittest.main()
