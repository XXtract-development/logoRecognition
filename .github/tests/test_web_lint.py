"""The web package lints with the same ESLint and flat config as the root.
"""
import json
from pathlib import Path
import unittest

import yaml

ROOT = Path(__file__).resolve().parents[2]
WEB = ROOT / 'apps/web'


class WebLint(unittest.TestCase):
    def test_script_is_plain_eslint(self):
        self.assertEqual(json.loads((WEB / 'package.json').read_text())['scripts']['lint'], 'eslint .')

    def test_no_second_eslint_or_ignored_config(self):
        package = json.loads((WEB / 'package.json').read_text())
        names = {**package.get('dependencies', {}), **package.get('devDependencies', {})}
        self.assertEqual([n for n in names if 'eslint' in n], [])
        self.assertEqual(sorted(p.name for p in WEB.glob('.eslintrc*')), [])

    def test_ci_runs_it_in_the_node_job(self):
        job = yaml.safe_load((ROOT / '.github/workflows/ci-cd.yml').read_text())['jobs']['test-node']
        runs = '\n'.join(step.get('run', '') for step in job['steps'])
        self.assertIn('pnpm --fail-if-no-match --filter @logo-recognition/web lint', runs)


if __name__ == '__main__':
    unittest.main()
