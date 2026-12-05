"""SPEC-dependabot-critical-high: guards the manifests and lockfile against
the vulnerable packages coming back."""
import re
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LOCK = (ROOT / "pnpm-lock.yaml").read_text()
MANIFESTS = [ROOT / "package.json", *ROOT.glob("apps/*/package.json"), *ROOT.glob("packages/*/package.json"), *ROOT.glob("tests/*/package.json")]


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
        files = subprocess.run(["git", "ls-files", "apps", "packages", "Dockerfile"], cwd=ROOT,
                               capture_output=True, text=True, check=True).stdout.split()
        self.assertIn("apps/web/vite.config.ts", files)
        hits = [f for f in files if f.endswith((".ts", ".tsx", ".js", ".json", "Dockerfile"))
                and "jspdf" in (ROOT / f).read_text(errors="ignore").lower()]
        self.assertEqual(hits, [])

    def test_cap2_happy_dom(self):
        self.assert_gone("happy-dom")

    def test_cap2_dead_test_block(self):
        self.assertNotRegex((ROOT / "apps/web/vite.config.ts").read_text(), r"(?m)^  test:")


class Pinned(unittest.TestCase):
    def test_cap3_vitest(self):
        for name in ["vitest", "@vitest/ui", "@vitest/coverage-v8"]:
            self.assertEqual(resolved(name), {"4.1.12"}, name)

    def test_cap4_vite_direct(self):
        importer = LOCK.split("\n  apps/web:\n")[1].split("\n  packages/")[0]
        self.assertRegex(importer, r"\n      vite:\n        specifier: 6\.4\.4\n        version: 6\.4\.4")
        self.assertEqual({v for v in resolved("vite") if v.startswith("6.")}, {"6.4.4"})

    def test_cap4_asset_names_not_required(self):
        config = (ROOT / "apps/web/vite.config.ts").read_text()
        self.assertIn("assetInfo.names?.[0] ?? assetInfo.name ?? ''", config)

    def test_cap5_sharp_patched(self):
        versions = resolved("sharp")
        self.assertTrue(versions, "no sharp in pnpm-lock.yaml")
        old = {v for v in versions if tuple(map(int, v.split("."))) < (0, 35, 5)}
        self.assertEqual(old, set())

    def test_cap5_docker_runtime_gate(self):
        runtime = (ROOT / "Dockerfile").read_text().split("AS runtime")[1]
        self.assertRegex(runtime, r"RUN node -e .*sharp.*0\.35\.5")
        self.assertRegex(runtime, r"RUN node -e .*\.png\(\)\.toBuffer\(\)")


if __name__ == "__main__":
    unittest.main()
