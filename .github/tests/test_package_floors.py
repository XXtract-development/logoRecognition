"""Minimum package versions, and parts of the repository that were removed."""
import json
import re
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LOCK = (ROOT / "pnpm-lock.yaml").read_text()

# One floor per release line: a major, or a minor for 0.x.
FLOORS = {
    "@babel/plugin-transform-modules-systemjs": ["7.29.4"],
    "@fastify/busboy": ["3.2.1"],
    "@grpc/grpc-js": ["1.14.5"],
    "@remix-run/router": ["1.23.2"],
    "axios": ["1.20.0"],
    "basic-ftp": ["5.3.1"],
    "brace-expansion": ["1.1.20", "2.1.6"],
    "browserslist": ["4.28.7"],
    "cross-spawn": ["7.1.1"],
    "fast-uri": ["3.1.7"],
    "fast-xml-parser": ["4.5.5"],
    "flatted": ["3.4.2"],
    "form-data": ["4.0.6"],
    "glob": ["10.5.0"],
    "handlebars": ["4.7.10"],
    "ip-address": ["10.3.1"],
    "joi": ["17.13.9"],
    "js-yaml": ["3.15.2", "4.3.2"],
    "lodash": ["4.18.0"],
    "lodash-es": ["4.18.0"],
    "minimatch": ["3.1.4", "5.1.8", "9.0.7"],
    "mysql2": ["3.22.0"],
    "nanoid": ["3.3.18"],
    "picomatch": ["2.3.2", "4.0.4"],
    "playwright": ["1.55.1"],
    "postcss": ["8.5.18"],
    "protobufjs": ["7.6.1"],
    "rollup": ["2.80.0", "4.59.0"],
    "shell-quote": ["1.9.0"],
    "source-map-js": ["1.2.2"],
    "tmp": ["0.2.6"],
    "ws": ["7.5.14", "8.23.0"],
}

# Floors that pass when the package is absent from the lockfile. basic-ftp, ip-address and lodash-es left it
# with the headless-browser dev tools.
ABSENT_OK = {"@grpc/grpc-js", "joi", "protobufjs", "basic-ftp", "ip-address", "lodash-es"}

# Direct dependencies: the minimum each manifest must allow. A caret range must keep this major and a lower
# bound at or above the minimum; @playwright/test must be an exact version.
MINIMUMS = {
    "package.json": {"@playwright/test": "1.61.1", "concurrently": "9.2.5"},
    "apps/api/package.json": {"axios": "1.20.0", "mysql2": "3.22.0"},
    "apps/web/package.json": {
        "axios": "1.20.0",
        "react-router-dom": "6.30.6",
        "@playwright/test": "1.61.1",
        "workbox-build": "7.4.1",
        "postcss": "8.5.18",
    },
}

DOCS_WITHOUT_ML_PACKAGE = [
    "README.md",
    "docs/README.md",
    "docs/index.md",
    "docs/project-overview.md",
    "docs/project-parts.json",
    "docs/source-tree.md",
    "docs/source-tree-analysis.md",
    "docs/technology-stack.md",
    "docs/development-guide.md",
    "docs/integration-architecture.md",
    "docs/02-architecture/tech-stack.md",
    "docs/_meta/project-parts-metadata.json",
]


def version(text):
    """(major, minor, patch, 1) for a release; a pre-release gets 0 in the last slot, so it sorts below its release."""
    match = re.fullmatch(r"(\d+)\.(\d+)\.(\d+)(-[0-9A-Za-z][0-9A-Za-z.-]*)?", text)
    assert match, text
    major, minor, patch, pre = match.groups()
    return (int(major), int(minor), int(patch), 0 if pre else 1)


def line(found):
    return found[:1] if found[0] else found[:2]


def resolved(name):
    """Every version of `name` in the lockfile's package list, pre-release suffix included."""
    pattern = rf"^  '?{re.escape(name)}@(\d+\.\d+\.\d+(?:-[0-9A-Za-z][0-9A-Za-z.-]*)?)"
    return {version(v) for v in re.findall(pattern, LOCK, re.M)}


def manifest(path):
    data = json.loads((ROOT / path).read_text())
    return {**data.get("dependencies", {}), **data.get("devDependencies", {})}


def tracked(*paths):
    return subprocess.run(["git", "ls-files", *paths], cwd=ROOT, capture_output=True,
                          text=True, check=True).stdout.split()


def read(path):
    return (ROOT / path).read_text(errors="ignore")


class Floors(unittest.TestCase):
    def test_every_floor_name_resolves(self):
        missing = [name for name in FLOORS if name not in ABSENT_OK and not resolved(name)]
        self.assertEqual(missing, [])

    def test_resolved_versions_meet_floors(self):
        low = [
            f"{name} {'.'.join(map(str, found[:3]))}{'' if found[3] else '-pre-release'} < {floor}"
            for name, floors in FLOORS.items()
            for floor in floors
            for found in resolved(name)
            if line(found) == line(version(floor)) and found < version(floor)
        ]
        self.assertEqual(low, [])

    def test_serialize_javascript(self):
        found = resolved("serialize-javascript")
        self.assertTrue(found, "serialize-javascript is not in the lockfile")
        self.assertEqual({v for v in found if v < version("7.0.3")}, set())

    def test_direct_dependencies_meet_minimums(self):
        for path, wanted in MINIMUMS.items():
            deps = manifest(path)
            for name, minimum in wanted.items():
                spec = deps.get(name)
                self.assertIsNotNone(spec, f"{path}: {name} is missing")
                if name == "@playwright/test":
                    self.assertRegex(spec, r"^\d+\.\d+\.\d+$", f"{path}: {name} must be an exact version")
                else:
                    self.assertRegex(spec, r"^\^\d+\.\d+\.\d+$", f"{path}: {name}")
                    self.assertEqual(version(spec[1:])[0], version(minimum)[0], f"{path}: {name} changed major")
                self.assertGreaterEqual(version(spec.lstrip("^")), version(minimum), f"{path}: {name}")

    def test_playwright_is_at_least_1_61_1(self):
        # 1.61.0 is the first release that supports Chromium on the ubuntu-26.04 CI runner; 1.61.1 is the version in use.
        for path in ["package.json", "apps/web/package.json"]:
            self.assertGreaterEqual(version(manifest(path)["@playwright/test"]), version("1.61.1"), path)

    def test_playwright_is_one_version_everywhere(self):
        root = manifest("package.json")["@playwright/test"]
        self.assertEqual(manifest("apps/web/package.json")["@playwright/test"], root)
        self.assertEqual(root, MINIMUMS["package.json"]["@playwright/test"])

    def test_test_image_matches_playwright(self):
        match = re.search(r"playwright:v([\d.]+)-", read("Dockerfile.test"))
        self.assertIsNotNone(match, "Dockerfile.test has no playwright image tag")
        self.assertEqual(manifest("package.json")["@playwright/test"], match.group(1))


class PasswordLibrary(unittest.TestCase):
    def test_major_6(self):
        self.assertRegex(manifest("apps/api/package.json")["bcrypt"], r"^\^6\.")

    def test_old_native_toolchain_gone(self):
        self.assertEqual(resolved("tar"), set())
        self.assertEqual(resolved("@mapbox/node-pre-gyp"), set())

    def test_image_build_loads_it(self):
        parts = re.split(r"(?i)AS runtime", read("Dockerfile"))
        self.assertEqual(len(parts), 2, "expected exactly one runtime stage")
        self.assertRegex(parts[1], r"RUN node -e .*require\('bcrypt'\).*\.compare\(")


class MlWorkspacePackage(unittest.TestCase):
    def test_files_gone(self):
        self.assertEqual(tracked("packages/ml"), [])

    def test_build_files_forget_it(self):
        self.assertNotIn("packages/ml", read("Dockerfile"))
        self.assertNotIn("ONNXRUNTIME", read("Dockerfile"))
        self.assertNotIn("packages/ml", read("scripts/testing/run_comprehensive_tests.sh"))

    def test_lockfile(self):
        self.assertNotRegex(LOCK, r"(?m)^  packages/ml:")
        for name in ["onnxruntime-node", "@tensorflow/tfjs-node", "adm-zip"]:
            self.assertEqual(resolved(name), set(), name)

    def test_docs(self):
        hits = [path for path in DOCS_WITHOUT_ML_PACKAGE
                if "packages/ml" in read(path) or "@logo-recognition/ml" in read(path)]
        self.assertEqual(hits, [])


class TracingModule(unittest.TestCase):
    def test_module_gone(self):
        self.assertEqual(tracked("apps/api/src/core/telemetry.ts"), [])

    def test_manifest(self):
        deps = manifest("apps/api/package.json")
        self.assertEqual([name for name in deps if name.startswith("@opentelemetry/")], [])

    def test_no_imports(self):
        hits = [path for path in tracked("apps") if path.endswith((".ts", ".tsx", ".js"))
                and re.search(r"['\"]@opentelemetry/", read(path))]
        self.assertEqual(hits, [])

    def test_lockfile(self):
        for name in ["@opentelemetry/sdk-node", "@opentelemetry/auto-instrumentations-node",
                     "@opentelemetry/propagator-jaeger"]:
            self.assertEqual(resolved(name), set(), name)

    def test_docs(self):
        for path in ["README.md", "docs/README.md", "docs/architecture-api.md", "docs/02-architecture/overview.md",
                     "apps/api/README.md"]:
            self.assertNotRegex(read(path), "(?i)opentelemetry", path)


class OldSetupScripts(unittest.TestCase):
    REMOVED = ["setup_complete_implementation.sh", "implement_us035_to_039.sh",
               "implement_us035_039_complete.sh"]

    def test_files_gone(self):
        self.assertEqual(tracked(*[f"scripts/setup/{name}" for name in self.REMOVED]), [])

    def test_docs_do_not_name_them(self):
        for path in ["scripts/README.md", "docs/RESTRUCTURE_MIGRATION.md"]:
            for name in self.REMOVED:
                self.assertNotIn(name, read(path), path)

    def test_docs_count_the_remaining_scripts(self):
        left = len(tracked("scripts/setup/*.sh"))
        doc = read("docs/RESTRUCTURE_MIGRATION.md")
        self.assertIn(f"#### `/scripts/setup` ({left} bestanden)", doc)
        self.assertIn(f"**Setup scripts:** {left} bestanden", doc)

    def test_no_script_names_the_removed_client(self):
        hits = [path for path in tracked("scripts") if "socket.io" in read(path)]
        self.assertEqual(hits, [])


class HeadlessBrowserTools(unittest.TestCase):
    """Headless-browser dev tools that nothing in the build, the app or CI uses, and what only they pulled in."""
    REMOVED = ["puppeteer", "lighthouse", "basic-ftp", "extract-zip"]

    def test_manifests_do_not_declare_them(self):
        for path in ["package.json", "apps/web/package.json", "apps/api/package.json"]:
            deps = manifest(path)
            for name in ["puppeteer", "lighthouse"]:
                self.assertNotIn(name, deps, path)

    def test_lighthouse_script_gone(self):
        scripts = json.loads((ROOT / "apps/web/package.json").read_text()).get("scripts", {})
        self.assertNotIn("lighthouse", scripts)

    def test_lockfile_importers_do_not_list_them(self):
        for name in ["puppeteer", "lighthouse"]:
            self.assertNotRegex(LOCK, rf"(?m)^      {name}:$", name)

    def test_lockfile_packages_gone(self):
        for name in self.REMOVED:
            self.assertEqual(resolved(name), set(), name)


if __name__ == "__main__":
    unittest.main()
