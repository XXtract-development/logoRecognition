"""Public repository: comments and test titles name no database or environment host."""
import ast
import io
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
