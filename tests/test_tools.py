import os
from pathlib import Path
import re
import shlex
import shutil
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
        multiline = b"safe\npassword:\n  " + b"x" * 20
        self.assertIn("assignment line=2", list(errors("file.md", multiline)))

    def test_media_references_and_video_ids(self):
        for path in ("/" + "Volumes/" + "sample disk", "clips/" + "sample take.MOV",
                     "Z:" + chr(92) + "sample" + chr(92) + "clip.mxf",
                     "folder" + "%2F" + "audio.wav", "shots/" + "scene.blend",
                     "shots/" + "scene.blend1", "renders/" + "image.exr"):
            self.assertIn("media-path line=2", list(errors("notes.md", ("ok\n" + path).encode())))
        for video in ("BV" + "x" * 10, "av" + "0" * 8, "b23.tv/" + "x" * 6,
                      "youtube.com/" + "watch?v=" + "x" * 11, "douyin.com/" + "video/" + "0" * 17):
            self.assertIn("video-id line=1", list(errors("notes.md", video.encode())))
        self.assertFalse(list(errors("notes.md", b'python scripts/sample.py example.mov\nroot/"test.mp4"')))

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


class PrivacyScan(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.repo = Path(temp.name) / "repo"
        self.script = self.repo / "tools" / "check_privacy.py"
        self.script.parent.mkdir(parents=True)
        shutil.copyfile(Path(__file__).resolve().parents[1] / "tools" / self.script.name, self.script)
        self.env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        subprocess.run(["git", "init", "-q"], cwd=self.repo, env=self.env, check=True)
        self.terms = self.repo.parent / "private-list.txt"

    def scan(self, *args, expected):
        result = subprocess.run([sys.executable, self.script, *args], cwd=self.repo, env=self.env,
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        self.assertEqual(result.returncode, expected, result.stdout)
        return result.stdout

    def test_worktree_includes_untracked_and_modified_files_without_echoing(self):
        self.terms.write_text("\nSYNTHETIC[7]\n", encoding="utf-8-sig")
        tracked = self.repo / "notes.md"
        tracked.write_text("safe", encoding="utf-8")
        subprocess.run(["git", "add", "notes.md"], cwd=self.repo, env=self.env, check=True)
        tracked.write_text("safe\nSynthetic[7]", encoding="utf-8")
        (self.repo / ".gitignore").write_text("scratch/\n", encoding="utf-8")
        (self.repo / "scratch").mkdir()
        (self.repo / "scratch" / "ignore.txt").write_text("Synthetic[7]", encoding="utf-8")
        (self.repo / "examples").mkdir()
        (self.repo / "examples" / "synthetic[7].md").write_text("safe\n\nＳｙｎｔｈｅｔｉｃ[7]", encoding="utf-8")
        self.scan("--terms-file", self.terms, expected=0)
        output = self.scan("--worktree", "--terms-file", self.terms, expected=1)
        for location in ("filename", "line=2", "line=3"):
            self.assertIn("private-term " + location, output)
        self.assertIn("findings=3", output)
        for hidden in ("synthetic", "Ｓｙｎｔｈｅｔｉｃ", "notes.md", self.terms.name):
            self.assertNotIn(hidden.casefold(), output.casefold())

    def test_reject_invalid_terms_files_without_disclosing_paths(self):
        for path, content in ((self.repo / "internal.txt", b"example"), (self.terms, None),
                              (self.terms, b" \n"), (self.terms, b"\xff")):
            if content is not None:
                path.write_bytes(content)
            output = self.scan("--terms-file", path, expected=2)
            self.assertNotIn(path.name, output)

    def test_worktree_rejects_symbolic_links(self):
        self.terms.write_text("BV" + "x" * 10, encoding="utf-8")
        try:
            (self.repo / "linked.txt").symlink_to(self.terms)
        except OSError:
            self.skipTest("Symlinks unavailable")
        output = self.scan("--worktree", expected=1)
        self.assertIn("non-file", output)
        self.assertNotIn("video-id", output)
