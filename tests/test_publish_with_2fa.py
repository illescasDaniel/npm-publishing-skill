import os
import subprocess
import sys
import unittest

SCRIPT = os.path.join(
    os.path.dirname(__file__),
    "..",
    "skills",
    "npm-publishing",
    "scripts",
    "publish-with-2fa.py",
)


class PublishWith2FATest(unittest.TestCase):
    def run_helper(self, code):
        return subprocess.run(
            [sys.executable, SCRIPT, "--", sys.executable, "-c", code],
            capture_output=True,
            text=True,
            timeout=20,
        )

    def test_leaves_browser_prompt_idle_while_child_polls_for_approval(self):
        approval_url = "https://www.npmjs.com/auth/cli/test-approval"
        result = self.run_helper(
            "import os, select, sys;"
            "assert os.isatty(sys.stdin.fileno()) and os.isatty(sys.stdout.fileno());"
            f"print({approval_url!r}, flush=True);"
            "print('Press ENTER to open in the browser...', flush=True);"
            "ready, _, _ = select.select([sys.stdin], [], [], 0.5);"
            "assert not ready, 'launcher was triggered';"
            "print('approval received')"
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn(approval_url, result.stdout)
        self.assertIn("approval received", result.stdout)

    def test_propagates_child_exit_code(self):
        result = self.run_helper("import sys; sys.exit(7)")
        self.assertEqual(result.returncode, 7)

    def test_forwards_output(self):
        result = self.run_helper("print('hello from child')")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("hello from child", result.stdout)


if __name__ == "__main__":
    unittest.main()
