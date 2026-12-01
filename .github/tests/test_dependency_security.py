"""SPEC-dependabot-critical-high: guards the manifests and lockfile against
the vulnerable packages coming back."""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LOCK = (ROOT / "pnpm-lock.yaml").read_text()
MANIFESTS = [ROOT / "package.json", *ROOT.glob("apps/*/package.json"), *ROOT.glob("packages/*/package.json")]


def resolved(name):
    """Every version of `name` in the lockfile's package list."""
    return set(re.findall(rf"^  '?{re.escape(name)}@(\d+\.\d+\.\d+)", LOCK, re.M))


class Removed(unittest.TestCase):
    def assert_gone(self, name):
        for manifest in MANIFESTS:
            self.assertNotIn(f'"{name}"', manifest.read_text(), str(manifest))
        self.assertEqual(resolved(name), set(), f"{name} still in pnpm-lock.yaml")

    def test_cap1_jspdf(self):
        self.assert_gone("jspdf")
        self.assert_gone("jspdf-autotable")

    def test_cap1_no_references(self):
        for path in ["apps/web/src/utils/export.ts", "apps/web/vite.config.ts"]:
            self.assertNotIn("jspdf", (ROOT / path).read_text().lower(), path)

    def test_cap2_happy_dom(self):
        self.assert_gone("happy-dom")

    def test_cap2_dead_test_block(self):
        self.assertNotRegex((ROOT / "apps/web/vite.config.ts").read_text(), r"(?m)^  test:")


class Pinned(unittest.TestCase):
    def test_cap3_vitest(self):
        for name in ["vitest", "@vitest/ui", "@vitest/coverage-v8"]:
            self.assertEqual(resolved(name), {"2.1.9"}, name)


if __name__ == "__main__":
    unittest.main()
