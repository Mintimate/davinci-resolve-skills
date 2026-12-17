from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from tools.check_privacy import errors


class RepositoryTools(unittest.TestCase):
    def test_reject_sensitive_strings_and_media(self):
        for text in ("a" + "@example.invalid", "ghp" + "_" + "a" * 24,
                     "https://example.invalid/?" + "token=" + "x",
                     "/" + "Users/" + "sample/Movies/example",
                     "C:" + chr(92) + "Users" + chr(92) + "test" + chr(92)):
            self.assertTrue(list(errors("file.md", text.encode())))
        self.assertTrue(list(errors("recording.mov", b"test")))
        self.assertFalse(list(errors("file.md", "示例 Demo".encode())))

    def test_idempotent_install(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            tool = root / "tools" / "install.py"
            tool.parent.mkdir()
            tool.write_bytes((Path(__file__).parents[1] / "tools" / tool.name).read_bytes())
            source = root / "skills" / "resolve-demo"
            source.mkdir(parents=True)
            (source / "SKILL.md").write_text("sample")
            cmd = [sys.executable, str(tool), "--dest", str(root / "target")]
            subprocess.run(cmd + ["--dry-run"], check=True, capture_output=True)
            self.assertFalse((root / "target").exists())
            subprocess.run(cmd, check=True, capture_output=True)
            leaf = root / "target" / source.name / "SKILL.md"
            self.assertEqual(leaf.read_text(), "sample")
            leaf.write_text("local edits")
            subprocess.run(cmd, check=True, capture_output=True)
            self.assertEqual(leaf.read_text(), "local edits")
            self.assertNotEqual(subprocess.run(cmd + ["unknown"], capture_output=True).returncode, 0)
