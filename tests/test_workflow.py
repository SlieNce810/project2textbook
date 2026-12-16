"""Exercise the shipped CLI against temporary projects, including a real Git history."""

import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


REPO = Path(__file__).resolve().parents[1]
SCRIPT = REPO / ".agents/skills/project-to-textbook/scripts/workflow.py"


class WorkflowTests(unittest.TestCase):
    def setUp(self):
        sandbox = tempfile.TemporaryDirectory()
        self.addCleanup(sandbox.cleanup)
        self.root = Path(sandbox.name) / "学习 project"
        self.root.mkdir()

    def run_tool(self, *args, expected=0):
        result = subprocess.run(
            [sys.executable, "-X", "utf8", str(SCRIPT), *args],
            cwd=self.root, capture_output=True, encoding="utf-8",
        )
        self.assertEqual(result.returncode, expected, result.stdout + result.stderr)
        return result

    def test_init_preserves_notes_and_existing_instructions(self):
        rules = self.root / "AGENTS.md"
        original = "# 指南\r\n请保留本行".encode("utf-8")
        rules.write_bytes(original)
        folder = self.root / "docs/engineering"
        folder.mkdir(parents=True)
        notes = folder / "DECISIONS.md"
        notes.write_bytes(b"handwritten notes")
        self.run_tool("init")
        self.assertEqual(rules.read_bytes(), original)
        self.assertEqual({p.name for p in folder.iterdir()}, {
            "DECISIONS.md", "TECHNIQUES.md", "DEBUGGING.md", "EXPERIMENTS.md",
        })
        self.run_tool("init", "--agents")
        installed = rules.read_bytes()
        self.assertTrue(installed.startswith(original + b"\r\n\r\n"))
        self.assertIn(b"docs/engineering", installed)
        self.run_tool("init", "--agents")
        self.assertEqual(rules.read_bytes(), installed)
        self.assertEqual(notes.read_bytes(), b"handwritten notes")

    def test_nested_project_does_not_touch_parent(self):
        child = self.root / "child"
        child.mkdir()
        self.run_tool("init", "--root", "child", "--agents")
        self.assertTrue((child / "AGENTS.md").exists())
        self.assertFalse((self.root / "AGENTS.md").exists())
        self.assertFalse((self.root / "docs").exists())

    def test_check_follows_source_links_and_detects_stale_ranges(self):
        book = self.root / "docs/learning"
        book.mkdir(parents=True)
        source = self.root / "示例 (1).rs"
        source.write_bytes(b"first\nsecond")
        index = book / "README.md"
        index.write_text(
            "[source](<../../示例 (1).rs#L1-L2>)\n"
            "[encoded](../../示例%20%281%29.rs#L2)\n"
            "[url](https://example.com/foo) [anchor](#abc)\n"
            "`[ignore](dead.md)`\n```md\n[ignore](dead.md)\n```\n",
            encoding="utf-8",
        )
        self.run_tool("check")
        source.write_bytes(b"first\n")
        result = self.run_tool("check", expected=1)
        self.assertIn("#L1-L2", result.stderr)
        self.assertIn("#L2", result.stderr)
        self.assertNotIn("dead.md", result.stderr)

    def test_check_reports_missing_files_and_paths_outside_project(self):
        self.run_tool("check", "--book", "manual", expected=2)
        book = self.root / "manual"
        book.mkdir()
        (book / "README.md").write_text(
            "[missing](x.md)\n![img](../../other.png)\n[bad](README.md#L3-L1)",
            encoding="utf-8",
        )
        (self.root.parent / "other.png").touch()
        result = self.run_tool("check", "--book", "manual", expected=1)
        for link in ("x.md", "../../other.png", "README.md#L3-L1"):
            self.assertIn(link, result.stderr)

    @unittest.skipUnless(shutil.which("git"), "requires Git")
    def test_changes_tracks_renames_staged_unstaged_and_untracked(self):
        def git(*args):
            return subprocess.check_output(
                ["git", "-c", "user.name=Example", "-c", "user.email=test@example.invalid",
                 "-c", "commit.gpgsign=false", "-c", "core.autocrlf=false", *args],
                cwd=self.root, encoding="utf-8",
            ).strip()

        git("init", "-q")
        child = self.root / "module"
        child.mkdir()
        for path in (child / "old.rs", child / "lib.rs", self.root / "outside"):
            path.write_bytes(b"v1\n")
        git("add", ".")
        git("commit", "-qm", "base")
        base = git("rev-parse", "HEAD")
        git("mv", "module/old.rs", "module/new.rs")
        git("commit", "-qm", "rename")
        (child / "lib.rs").write_bytes(b"staged\n")
        git("add", "module/lib.rs")
        (child / "lib.rs").write_bytes(b"v1\n")
        (child / "说明.md").write_bytes(b"notes\n")
        (self.root / "outside").unlink()
        result = self.run_tool("changes", "--since", base, "--root", "module")
        report = json.loads(result.stdout)
        self.assertEqual(report["base"], base)
        self.assertEqual(report["head"], git("rev-parse", "HEAD"))
        self.assertEqual(report["base_to_worktree"], ["new.rs", "old.rs"])
        self.assertEqual(report["staged"], ["lib.rs"])
        self.assertEqual(report["unstaged"], ["lib.rs"])
        self.assertEqual(report["untracked"], ["说明.md"])
        self.run_tool("changes", "--since", "unknown-revision", expected=2)

    def test_missing_history_is_not_reported_as_no_changes(self):
        result = self.run_tool("changes", "--since", "HEAD", expected=2)
        self.assertEqual(result.stdout, "")


if __name__ == "__main__":
    unittest.main()
