from pathlib import Path
import re
import shlex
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

    def test_only_reviewed_logo_is_allowed(self):
        root = Path(__file__).resolve().parents[1]
        data = (root / "assets/logo.png").read_bytes()
        self.assertIn('src="assets/logo.png"', (root/"README.md").read_text(encoding="utf-8"))
        self.assertFalse(list(errors("assets/logo.png", data)))
        self.assertTrue(list(errors("assets/logo.png", data + b"extra")))
        self.assertTrue(list(errors("assets/other.png", data)))

    def test_direct_read_and_project_only_install(self):
        root = Path(__file__).resolve().parents[1]
        start = (root / "START.md").read_text(encoding="utf-8")
        targets = re.findall(r"\((skills/[^/]+/SKILL\.md)\)", start)
        self.assertCountEqual(targets, [p.relative_to(root).as_posix()
                                       for p in (root / "skills").glob("*/SKILL.md")])
        self.assertLess(len(start), 1200)
        self.assertNotIn("npx ", start)
        self.assertFalse((root / "tools" / "install.py").exists())
        readme = (root / "README.md").read_text(encoding="utf-8")
        self.assertNotIn("tools/install.py", readme)
        commands = re.findall(r"^npx skills add .+$", readme, re.M)
        self.assertTrue(commands)
        for cmd in commands:
            self.assertFalse({"-g", "--global", "--all"}.intersection(shlex.split(cmd)), cmd)
