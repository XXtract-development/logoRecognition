"""Public repository: comments and test titles name no database or environment host."""
import ast
import hashlib
import io
import ipaddress
import json
import re
import subprocess
import tokenize
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCOPE = ["apps", "tests/e2e", "scripts", "docker-compose*.yml"]

# Shapes only, so this file names no real host: database server, environment host,
# private network address.
HOSTS = re.compile(
    r"\b(?!(?:maria|mongo|influx|couch|rocks|level|dynamo|arango|cockroach)db)[a-z]+db\d{2}\b"
    r"|(?<![\w.-])(?:[a-z0-9-]+\.)+(?:acc|stage)\.[a-z0-9-]+\.(?:com|nl|net|org|io|dev|eu)\b"
    r"|\b(?:10\.\d{1,3}|192\.168|172\.(?:1[6-9]|2\d|3[01]))\.\d{1,3}\.\d{1,3}\b",
    re.I,
)
# Strings and regex literals are consumed so that a "//" inside them is not a comment.
JS_TOKEN = re.compile(
    r"""'(?:\\.|[^'\\\n])*'|"(?:\\.|[^"\\\n])*"|`(?:\\.|[^`\\])*`|(?P<comment>//[^\n]*|/\*.*?\*/)"""
    r"""|(?:[=(,:!&|?\[{};]|\breturn)[ \t]*/(?![/*])(?:\\.|\[(?:\\.|[^\]\\\n])*\]|[^/\\\[\n])+/""",
    re.S,
)
TITLE = r"""\(\s*(['"`])(?P<title>(?:\\.|(?!\1)[^\\])*)\1"""
# Not preceded by a dot: regex.test('..') and schema.describe('..') are not test titles.
JS_TITLES = [
    re.compile(r"(?<![.\w])(?:it|test|describe)"
               r"(?:\.(?:only|skip|todo|concurrent|sequential|fails|describe|serial|parallel|step|fixme|slow))*" + TITLE),
    re.compile(r"(?<![.\w])(?:it|test|describe)(?:\.\w+)*\.(?:each|for)(?:\((?:[^()]|\([^()]*\))*\)|`[^`]*`)" + TITLE),
]
SNAPSHOT_KEY = re.compile(r"exports\[`((?:\\.|[^`\\])*)`\]")
HASH_COMMENT = re.compile(r"""'(?:\\.|[^'\\\n])*'|"(?:\\.|[^"\\\n])*"|(?P<comment>(?<!\S)#[^\n]*)""")
MARKUP_COMMENT = re.compile(r"<!--.*?-->", re.S)
SQL_COMMENT = re.compile(r"""'(?:''|[^'])*'|(?P<comment>(?:--|//)[^\n]*|/\*.*?\*/)""", re.S)
HASH_SUFFIXES = {".sh", ".yml", ".yaml", ".toml", ".ini", ".conf", ".txt", ".example", ".service", ".timer"}


def hash_comments(text):
    return [m["comment"] for m in HASH_COMMENT.finditer(text) if m["comment"]]


def comments(name, text):
    """Comment, docstring and test-title texts of one file; string literals in code are skipped."""
    name = name.removesuffix(".backup")
    suffix = Path(name).suffix
    base = Path(name).name
    if suffix in {".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs", ".css"}:
        found = [m["comment"] for m in JS_TOKEN.finditer(text) if m["comment"]]
        return found + [m["title"] for pattern in JS_TITLES for m in pattern.finditer(text)]
    if suffix == ".py":
        try:
            found = [t.string for t in tokenize.generate_tokens(io.StringIO(text).readline)
                     if t.type == tokenize.COMMENT]
            kinds = (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)
            return found + [ast.get_docstring(n) or "" for n in ast.walk(ast.parse(text)) if isinstance(n, kinds)]
        except (SyntaxError, tokenize.TokenError):
            return hash_comments(text)
    if suffix == ".snap":
        return SNAPSHOT_KEY.findall(text)
    if suffix in {".xml", ".html", ".svg"}:
        return MARKUP_COMMENT.findall(text)
    if suffix in {".sql", ".prisma"}:
        return [m["comment"] for m in SQL_COMMENT.finditer(text) if m["comment"]]
    if suffix in HASH_SUFFIXES or base == "Makefile" or base.startswith(("Dockerfile", ".env")):
        return hash_comments(text)
    return []


def hits():
    listed = subprocess.run(["git", "ls-files", "-z", "--", *SCOPE], cwd=ROOT,
                            capture_output=True, check=True, text=True).stdout.split("\0")
    found = []
    for name in filter(None, listed):
        try:
            text = (ROOT / name).read_text()
        except (UnicodeDecodeError, FileNotFoundError):
            continue
        if not HOSTS.search(text):
            continue
        found += [f"{name}: {match}" for part in comments(name, text) for match in HOSTS.findall(part)]
    return found


# No tracked file at all names these, code values included.
# Shapes only, so nothing real is listed here.
INTERNAL = {
    "environment host": re.compile(
        r"(?<![\w.-])(?:[a-z0-9-]+\.)+(?:acc|stage)\.(?!example\.com\b)[a-z0-9-]+\.(?:com|nl|net|org|io|dev|eu)\b",
        re.I),
    "platform app identifier": re.compile(r"(?<![a-z0-9])[a-z][cgkosw048]{23}(?![a-z0-9])"),
    # One casing per name (lower, Capitalised or UPPER): any mix would also match random base64.
    "database server name": re.compile(
        r"\b(?!(?i:maria|mongo|influx|couch|rocks|level|dynamo|arango|cockroach|example)(?i:db))"
        r"(?:[A-Z]?[a-z]+(?:db|DB)|[A-Z]+DB)\d{2}\b"),
    "storage mount path": re.compile(r"/mnt/[\w-]*storage[\w-]*", re.I),
    "internal media host": re.compile(
        r"(?<![\w.-])media\.(?:(?:acc|stage)\.)?(?!(?:(?:acc|stage)\.)?(?:example\.com|unset\.invalid))"
        r"[a-z0-9-]+\.(?:com|nl|net|org|io|dev|eu)\b", re.I),
    "product file storage": re.compile(r"(?<![\w-])[a-z0-9-]+\.blob\.core\.windows\.net", re.I),
}
IPV4 = re.compile(r"(?<![\d.])\d{1,3}(?:\.\d{1,3}){3}(?![\d.])")
# Well-known resolvers and examples, and four-part version numbers that look like addresses.
NOT_SERVERS = {"1.1.1.1", "8.8.8.8", "1.2.3.4", "3.1.37.1", "4.8.1.78", "4.9.0.80"}
# Left out on purpose, with the reason.
EXCEPTIONS = {
    "docker-compose.acc.yml": "route host and mount path are values Compose needs",
    "docker-compose.prod.yml": "mount path is a value Compose needs",
    ".github/tests/fixtures/acc-minio-service.yml": "mirrors the ACC compose service",
    "scripts/deployment/production/": "production tooling checks exact production values",
}
SKIPPED = {"pnpm-lock.yaml"}
# A home directory names a person, apart from the usual container and shared folders.
PERSONAL_HOME = re.compile(r"(?<![\w.-])/(?:Users|home)/(?!(?:node|runner|appuser|Shared)(?![\w.-]))[A-Za-z][\w.-]*")
# The same name inside a folder name made from a path, or in a temporary test folder.
DERIVED_HOME = re.compile(r"-Users-[a-z][a-z0-9]*-Documents-|pytest-of-(?!user(?![a-z0-9]))[a-z][a-z0-9]*", re.I)
HINT = "use ~/ or a path relative to the repository"
# One row of the old file list: a converted artwork folder followed by a dated file name.
LIST_ROW = re.compile(r'"[0-9a-f]{40,}_converted","[0-9]{14}-')
SPECIALIST = ROOT / "apps/ml-service/app/assets/ghs/specialist"


def public_addresses(text):
    found = []
    for match in IPV4.findall(text):
        try:
            address = ipaddress.ip_address(match)
        except ValueError:
            continue
        if address.is_global and not address.is_multicast and match not in NOT_SERVERS:
            found.append(match)
    return found


def internal_names(text):
    found = [(kind, m.group(0)) for kind, shape in INTERNAL.items() for m in shape.finditer(text)]
    return found + [("public server address", a) for a in public_addresses(text)]


def tracked_files(exempt=True):
    listed = subprocess.run(["git", "ls-files", "-z"], cwd=ROOT, capture_output=True, check=True,
                            text=True).stdout.split("\0")
    for name in filter(None, listed):
        if Path(name).name in SKIPPED or exempt and any(
                name == e or (e.endswith("/") and name.startswith(e)) for e in EXCEPTIONS):
            continue
        try:
            yield name, (ROOT / name).read_text()
        except (UnicodeDecodeError, FileNotFoundError, IsADirectoryError):
            continue


class InternalNames(unittest.TestCase):
    def test_every_shape_is_seen(self):
        # Built from parts so that this file does not match its own check.
        for kind, text in {
            "environment host": "https://api." + "acc.somecompany.com/x",
            "platform app identifier": "app-" + "q" + "sw0k" * 5 + "cgo" + "-1",
            "database server name": "on somecompany" + "db07.",
            "storage mount path": "- /mnt/" + "some-storage-home/x:/data",
            "internal media host": "MEDIA=media." + "somecompany.com",
            "product file storage": "https://somestore." + "blob.core.windows.net/x",
            "public server address": "ssh root@" + ".".join(["93", "184", "216", "34"]),
        }.items():
            with self.subTest(kind):
                self.assertIn(kind, [k for k, _ in internal_names(text)])

    def test_database_name_in_any_usual_casing(self):
        for name in ("somecompany" + "db07", "Somecompany" + "DB07", "SOMECOMPANY" + "DB07"):
            with self.subTest(name):
                self.assertEqual([k for k, _ in internal_names(name)], ["database server name"])

    def test_neutral_values_pass(self):
        for text in ("https://catalog.acc.example.com", "https://media.unset.invalid", "exampledb01 mariadb10 MariaDB10",
                     "10.0.0.1 192.168.1.1 192.0.2.1 8.8.8.8 3.1.37.1 127.0.0.1", "/mnt/<storage>/x",
                     "<app-id>", "pipeline.stage.status.ok", "media.example.com media.acc.example.com",
                     "https://media.unset.invalid/source-01 upload.wikimedia.org social.media.com"):
            with self.subTest(text):
                self.assertEqual(internal_names(text), [])

    def test_no_tracked_file_names_them(self):
        found = sorted({f"{name}: {kind}: {match}" for name, text in tracked_files()
                        for kind, match in internal_names(text)})
        self.assertEqual(found, [], f"{len(found)} hits")


class PersonalPaths(unittest.TestCase):
    def test_personal_home_is_seen_and_container_folders_pass(self):
        for text in ("/Users/" + "somebody/code/x", '"/home/' + 'somebody/x"'):
            with self.subTest(text):
                self.assertTrue(PERSONAL_HOME.search(text))
        for text in ("/home/node/app", "/home/runner/work", "/home/appuser/.cache", "/Users/Shared/x",
                     "/api/users/me", "src/home/page", "~/Documents/x"):
            with self.subTest(text):
                self.assertIsNone(PERSONAL_HOME.search(text))
        for text in ("/tmp/-Users-" + "somebody-Documents-x", "/T/pytest-of-" + "somebody/pytest-1"):
            with self.subTest(text):
                self.assertTrue(DERIVED_HOME.search(text))
        for text in ("/T/pytest-of-user/pytest-1", "the-Users-list", "-Users-x"):
            with self.subTest(text):
                self.assertIsNone(DERIVED_HOME.search(text))

    def test_ac1_no_tracked_file_names_a_personal_home(self):
        found = sorted(name for name, text in tracked_files(exempt=False)
                       if PERSONAL_HOME.search(text) or DERIVED_HOME.search(text))
        self.assertEqual(found, [], f"{len(found)} files: {HINT}")


# Scripts that point into the repository work it out from their own location.
SHELL_ROOT = 'REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"'
SHELL_SCRIPTS = [f"scripts/{name}.sh" for name in (
    "deployment/start_backend", "deployment/start_uat", "setup/implement-a-plus-plus-grade",
    "setup/update_all_stories", "testing/UAT_test_final", "testing/final_system_test", "testing/test_all_fixes",
    "testing/test_compilation_errors", "testing/test_complete_functionality", "testing/test_robust_solution",
    "testing/test_training_readiness_complete", "testing/verify_auto_training")]
INVESTIGATIONS = "_bmad-output/implementation-artifacts/investigations/nutriscore-k4aa-ronde2-"
PYTHON_SCRIPTS = {"tests/validation/test_category_endpoint.py": "parents[2]",
                  INVESTIGATIONS + "cmp.py": "parents[3]", INVESTIGATIONS + "gate_old.py": "parents[3]"}
NODE_SCRIPTS = ["tests/validation/complete_frontend_test.js", "tests/validation/test_automatic_training.js"]
SINGLE_QUOTED = re.compile(r"""(?m)(?:^|[\s=(\[,])'[^'\n]*\$\{?REPO_ROOT[^'\n]*'""")


class RelocatedScripts(unittest.TestCase):
    def test_ac2_scripts_derive_the_repository_from_their_own_location(self):
        for name in SHELL_SCRIPTS:
            with self.subTest(name):
                text = (ROOT / name).read_text()
                self.assertIn(SHELL_ROOT, text)
                self.assertLess(text.index(SHELL_ROOT), text.index("$REPO_ROOT"))
                self.assertIsNone(SINGLE_QUOTED.search(text))
                subprocess.run(["bash", "-n", str(ROOT / name)], check=True)
        for name, parent in PYTHON_SCRIPTS.items():
            with self.subTest(name):
                text = (ROOT / name).read_text()
                self.assertIn(f"Path(__file__).resolve().{parent}", text)
                compile(text, name, "exec")
        for name in NODE_SCRIPTS:
            with self.subTest(name):
                self.assertIn("path.resolve(__dirname, '..', '..')", (ROOT / name).read_text())


class SpecialistArtifact(unittest.TestCase):
    def test_ac1_host_is_neutral(self):
        for name in ("model.json", "manifest.json"):
            with self.subTest(name):
                text = (SPECIALIST / name).read_text()
                self.assertEqual(internal_names(text), [])
                self.assertIn("media.unset.invalid", text)

    def test_ac2_manifest_checksum_matches_model(self):
        manifest = json.loads((SPECIALIST / "manifest.json").read_text())
        self.assertEqual(manifest["sha256"], hashlib.sha256((SPECIALIST / "model.json").read_bytes()).hexdigest())

    def test_ac4_model_notes_name_the_shipped_checksum(self):
        manifest = json.loads((SPECIALIST / "manifest.json").read_text())
        notes = (ROOT / "apps/ml-service/scripts/ghs-specialist.md").read_text()
        self.assertIn(manifest["sha256"], notes)
        self.assertIn(manifest["version"], notes)
        self.assertIn("de versie duidt de gewichten aan, de controlesom het bestand", notes)


def strings(value, key=""):
    if isinstance(value, dict):
        for name, child in value.items():
            yield from strings(child, name)
    elif isinstance(value, list):
        for child in value:
            yield from strings(child, key)
    elif isinstance(value, str):
        yield key, value


# Allowed forms only, so that no real address, reviewer or brand has to be listed.
NEUTRAL_LINK = re.compile(r"https://media\.unset\.invalid/source-\d{2}")
NEUTRAL_FAMILY = re.compile(r"production-gtin:\d+|PROVISIONAL_SOURCE_PRODUCT_COMPONENT:\d+"
                            r"|ccohs-official-ghs-[a-z_]+|supplier-group-\d{2}-provisional")


class ModelProvenance(unittest.TestCase):
    def sources(self):
        for name in ("model.json", "manifest.json"):
            for source in json.loads((SPECIALIST / name).read_text())["provenance"]["sources"]:
                yield name, source

    def test_ac3_only_the_public_reference_keeps_its_address(self):
        found = [(name, source["id"], key) for name, source in self.sources()
                 if not source.get("officialReference")
                 for key, value in strings(source) if "://" in value and not NEUTRAL_LINK.fullmatch(value)]
        self.assertEqual(found, [], f"{len(found)} addresses")

    def test_ac3_reviewers_are_numbered_and_still_distinct(self):
        lists = []

        def collect(value):
            if isinstance(value, dict):
                lists.extend([value["reviewerIds"]] if "reviewerIds" in value else [])
                for child in value.values():
                    collect(child)
            elif isinstance(value, list):
                for child in value:
                    collect(child)

        for _, source in self.sources():
            collect(source)
        self.assertTrue(lists)
        for ids in lists:
            self.assertTrue(all(re.fullmatch(r"reviewer-\d{2}", i) for i in ids), "reviewer id is not numbered")
            self.assertEqual((len(ids), len(set(ids))), (2, 2))

    def test_ac3_family_names_carry_no_brand(self):
        found = [(name, source["id"]) for name, source in self.sources()
                 if not NEUTRAL_FAMILY.fullmatch(source["familyId"])]
        self.assertEqual(found, [], f"{len(found)} sources")


class OldFileList(unittest.TestCase):
    def test_ac3_no_tracked_file_holds_the_list(self):
        found = [name for name, text in tracked_files() if LIST_ROW.search(text)]
        self.assertEqual(found, [])

    def test_ac3_overviews_no_longer_name_it(self):
        for name in ("scripts/README.md", "docs/RESTRUCTURE_MIGRATION.md"):
            with self.subTest(name):
                self.assertNotIn("`list.txt`", (ROOT / name).read_text())


class NeutralDefaults(unittest.TestCase):
    def test_service_defaults_are_unresolvable(self):
        api = ROOT / "apps/api"
        for path, expected in {
            "src/services/t3777-declarations.ts": "https://catalog.unset.invalid",
            "src/scripts/build-keurmerk-index.ts": "https://catalog.unset.invalid",
            "scripts/harvest-tradeitem-snapshot.ts": "https://catalog.unset.invalid",
            "src/services/mediaserver-client.ts": "https://media.unset.invalid",
        }.items():
            with self.subTest(path):
                self.assertIn(expected, (api / path).read_text())


class CommentHosts(unittest.TestCase):
    def test_the_scanner_sees_every_comment_form(self):
        db, env = "exampledb01", "api.acc.example.com"
        for name, text in {
            "a.ts": f"// {db}\n",
            "b.ts": f"/**\n * {env}\n */\n",
            "c.test.ts": f"it('reads {db}', () => {{}});\n",
            "d.py": f'def f():\n    """On {env}."""\n',
            "e.py": f"x = 1  # {db}\n",
            "f.xml": f"<a><!--\n GET {env}\n--></a>\n",
            "g.sql": f"-- {db}\n",
            "Dockerfile": f"# {env}\n",
            "h.yml": "# Server (10.1.2.3)\n",
            "i.yml": "# bridge 172.20.0.4\n",
            "j.service": f"# on {db}\n",
            "k.ts.backup": f"// {db}\n",
            "l.test.ts": f"it.each([[1, f(2)]])('reads {db}', () => {{}});\n",
            "m.snap": f"exports[`reads {db} 1`] = `x`;\n",
            "broken.py": f"def (:\n# {db}\n",
        }.items():
            with self.subTest(name):
                self.assertTrue(any(HOSTS.search(part) for part in comments(name, text)), name)

    def test_the_scanner_ignores_string_literals(self):
        env = "api.acc.example.com"
        for name, text in {
            "a.ts": f"const url = 'https://{env}';\nconst two = `https://{env}`;\n",
            "b.py": f'URL = "https://{env}"\n',
            "c.yml": f'url: "https://{env} # x"\n',
            "d.ts": f"const re = /^https?:\\/\\//.source + '{env}';\n",
            "e.ts": f"/acc/.test('https://{env}'); z.string().describe('{env}');\n",
            "f.ts": "// pipeline.stage.status.ok and state.acc.value.toFixed on mariadb10\n",
        }.items():
            with self.subTest(name):
                self.assertFalse(any(HOSTS.search(part) for part in comments(name, text)), name)

    def test_no_host_in_comments_or_titles(self):
        self.assertEqual(hits(), [])


if __name__ == "__main__":
    unittest.main()
