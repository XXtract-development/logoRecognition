"""CI signs in against a real MySQL server; these parts must stay wired together."""
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def read(path):
    return (ROOT / path).read_text() if (ROOT / path).exists() else ""


class LoginCheck(unittest.TestCase):
    def test_test_file_is_in_the_integration_run(self):
        self.assertTrue((ROOT / "apps/api/src/__tests__/integration/login-mysql.itest.ts").is_file())
        self.assertIn("src/__tests__/integration/**/*.itest.ts", read("apps/api/vitest.integration.config.ts"))

    def test_runner_provides_a_throwaway_mysql(self):
        script = read("apps/api/scripts/run-pg-integration-tests.sh")
        for needed in ["mysql:8.0.46", "--tls-version=", "export AUTH_DATABASE_URL",
                       "export AUTH_TEST_ADMIN_URL", "127.0.0.1:0:3306"]:
            self.assertIn(needed, script)

    def test_it_cannot_be_switched_off_quietly(self):
        itest = read("apps/api/src/__tests__/integration/login-mysql.itest.ts")
        self.assertNotRegex(itest, r"\.(skip|skipIf|runIf|todo|only)\b")
        workflow = read(".github/workflows/ci-cd.yml")
        start = workflow.index("- name: Run API integration tests")
        step = workflow[start:workflow.index("- name:", start + 1)]
        self.assertIn("test:integration", step)
        self.assertNotRegex(step, r"(?m)^\s*(continue-on-error|if):")

    def test_ci_runs_it(self):
        self.assertIn("@logo-recognition/api test:integration", read(".github/workflows/ci-cd.yml"))
        self.assertIn("run-pg-integration-tests.sh", read("apps/api/package.json"))


if __name__ == "__main__":
    unittest.main()
