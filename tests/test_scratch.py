import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch


SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "scratch.py"


class ScratchTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.cwd = Path(temp.name).resolve()
        self.root = self.cwd / "temporary files"
        config = str(self.cwd / "config")
        self.env = dict(os.environ, LOCALAPPDATA=config, XDG_CONFIG_HOME=config)

    def cli(self, *args, answer="", code=0, prompt=False):
        result = subprocess.run(
            [sys.executable, "-B", str(SCRIPT), *map(str, args)],
            cwd=self.cwd, env=self.env, capture_output=True, text=True, input=answer,
        )
        self.assertEqual(result.returncode, code, result.stderr)
        self.assertEqual("Where should Issue temporary files go?" in result.stderr, prompt)
        return result.stdout.strip()

    def test_unsupported_python_can_reuse_but_not_create_scratch_settings_or_tasks(self):
        with patch.object(sys, "path", [str(SCRIPT.parent), *sys.path]):
            import scratch

        with patch.dict(os.environ, self.env), patch("sys.version_info", (3, 11)):
            with self.assertRaisesRegex(scratch.ConfigError, "Python 3.13 or 3.14"):
                scratch.setup(str(self.root))
            self.assertFalse(self.root.exists())
            self.cli("setup", "--root", self.root)
            self.assertEqual(scratch.setup(None), self.root)
            with self.assertRaisesRegex(scratch.ConfigError, "Python 3.13 or 3.14"):
                scratch.new_task("team/repo", 17)
            self.assertFalse((self.root / "team").exists())

    def test_interactive_setup_asks_once_and_reuses_choice(self):
        chosen = self.cli("setup", answer=f"{self.root}\n", prompt=True)
        self.assertEqual(chosen, str(self.root))
        self.assertEqual(self.cli("setup"), str(self.root))
        task = Path(self.cli("new", "team/repo", 17))
        self.assertEqual(task.parent, self.root / "team/repo/issue-17")
        self.assertNotEqual(str(task), self.cli("new", "team/repo", 17))

    def test_missing_or_unsafe_paths_never_fall_back(self):
        self.cli("new", "team/repo", 17, code=2)
        for path in ("relative", self.cwd.anchor, self.cwd / ".." / "escape"):
            self.cli("setup", "--root", path, code=2)
        self.cli("setup", "--root", self.root)
        for repo in ("../repo", "team/../repo", "team\\path/repo", "/repo"):
            self.cli("new", repo, 17, code=2)
        self.cli("new", "team/repo", 0, code=2)
        self.root.rmdir()
        self.cli("new", "team/repo", 17, code=2)
        self.assertFalse(self.root.exists())

    def test_checkout_and_failed_setup_preserve_previous_choice(self):
        self.cli("setup", "--root", self.root)
        checkout = self.cwd / "checkout"
        (checkout / ".git").mkdir(parents=True)
        self.cli("setup", "--root", checkout / "test-data", code=2)
        self.assertFalse((checkout / "test-data").exists())
        self.assertEqual(self.cli("setup"), str(self.root))

    def test_run_isolated_across_retries_and_root_change(self):
        self.cli("setup", "--root", self.root)
        task = Path(self.cli("new", "team/repo", 17))
        self.cli("setup", "--root", self.cwd / "new root")
        helper = (
            "import json, os, pathlib, sys, tempfile\n"
            "run = pathlib.Path(os.environ['CODEX_ISSUE_RUN'])\n"
            "print(json.dumps([str(run), tempfile.gettempdir(), str(pathlib.Path.cwd())]))\n"
            "sys.exit(int(sys.argv[1]))"
        )
        runs = set()
        for role, code in (("worker", 0), ("reviewer", 3), ("reviewer", 0)):
            output = self.cli("run", task, role, "--", sys.executable, "-c", helper, code, code=code)
            run, tmp, cwd = map(Path, json.loads(output))
            self.assertEqual(run.parent, task)
            self.assertEqual(tmp, run / "tmp")
            self.assertEqual(cwd, self.cwd)
            runs.add(run)
        self.assertEqual(len(runs), 3)
        self.cli("run", self.root, "worker", sys.executable, "-V", code=2)
        self.cli("run", task, "../worker", sys.executable, "-V", code=2)
