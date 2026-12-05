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

SPECIFIERS = {
    "package.json": {"@playwright/test": "1.59.1", "concurrently": "^9.2.5"},
    "apps/api/package.json": {"axios": "^1.20.0", "mysql2": "^3.22.0"},
    "apps/web/package.json": {
        "axios": "^1.20.0",
        "react-router-dom": "^6.30.6",
        "@playwright/test": "1.59.1",
        "workbox-build": "^7.4.1",
        "postcss": "^8.5.18",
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
    return tuple(int(part) for part in text.split("."))


def line(parts):
    return parts[:1] if parts[0] else parts[:2]


def resolved(name):
    """Every version of `name` in the lockfile's package list."""
    return {version(v) for v in re.findall(rf"^  '?{re.escape(name)}@(\d+\.\d+\.\d+)", LOCK, re.M)}


def manifest(path):
    data = json.loads((ROOT / path).read_text())
    return {**data.get("dependencies", {}), **data.get("devDependencies", {})}


def tracked(*paths):
    return subprocess.run(["git", "ls-files", *paths], cwd=ROOT, capture_output=True,
                          text=True, check=True).stdout.split()


def read(path):
    return (ROOT / path).read_text(errors="ignore")


class Floors(unittest.TestCase):
    def test_resolved_versions_meet_floors(self):
        low = [
            f"{name} {'.'.join(map(str, found))} < {floor}"
            for name, floors in FLOORS.items()
            for floor in floors
            for found in resolved(name)
            if line(found) == line(version(floor)) and found < version(floor)
        ]
        self.assertEqual(low, [])

    def test_serialize_javascript(self):
        self.assertEqual({v for v in resolved("serialize-javascript") if v < (7, 0, 3)}, set())

    def test_manifest_specifiers(self):
        for path, wanted in SPECIFIERS.items():
            deps = manifest(path)
            for name, specifier in wanted.items():
                self.assertEqual(deps.get(name), specifier, f"{path}: {name}")

    def test_test_image_matches_playwright(self):
        tag = re.search(r"playwright:v([\d.]+)-", read("Dockerfile.test")).group(1)
        self.assertEqual(manifest("package.json")["@playwright/test"], tag)


class PasswordLibrary(unittest.TestCase):
    def test_major_6(self):
        self.assertRegex(manifest("apps/api/package.json")["bcrypt"], r"^\^6\.")

    def test_old_native_toolchain_gone(self):
        self.assertEqual(resolved("tar"), set())
        self.assertEqual(resolved("@mapbox/node-pre-gyp"), set())

    def test_image_build_loads_it(self):
        runtime = read("Dockerfile").split("AS runtime")[1]
        self.assertRegex(runtime, r"RUN node -e .*require\('bcrypt'\).*compareSync")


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
        for path in ["README.md", "docs/README.md", "docs/architecture-api.md", "apps/api/README.md"]:
            self.assertNotRegex(read(path), "(?i)opentelemetry", path)


class OldSetupScripts(unittest.TestCase):
    REMOVED = ["setup_complete_implementation.sh", "implement_us035_to_039.sh"]

    def test_files_gone(self):
        self.assertEqual(tracked(*[f"scripts/setup/{name}" for name in self.REMOVED]), [])

    def test_readme(self):
        for name in self.REMOVED:
            self.assertNotIn(name, read("scripts/README.md"))

    def test_no_script_names_the_removed_client(self):
        hits = [path for path in tracked("scripts") if "socket.io" in read(path)]
        self.assertEqual(hits, [])


if __name__ == "__main__":
    unittest.main()
