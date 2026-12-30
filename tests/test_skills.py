import json
from pathlib import Path
import re
import unittest
import yaml

ROOT = Path(__file__).resolve().parents[1]


class SkillPackages(unittest.TestCase):
    def test_skill_identity_and_interface(self):
        entries = list((ROOT/"skills").glob("*/SKILL.md"))
        expected = {"rough-cut", "archive", "tutorial", "conform", "podcast", "captions", "color", "session", "edit", "template-library", "fusion-templates", "fusion-recipes",
                    "motion", "blender", "audio", "qc", "delivery"}
        self.assertEqual({f.parent.name for f in entries}, {"resolve-" + n for n in expected})
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn(f"全部 {len(entries)} 个技能", readme)
        for f in entries:
            self.assertIn(f"skills/{f.parent.name}/SKILL.md", readme)
        english = (ROOT / "README.en.md").read_text(encoding="utf-8")
        self.assertIn(f"all {len(entries)} skills", english)
        for file in entries:
            self.assertIn(f"skills/{file.parent.name}/SKILL.md", english)
            with self.subTest(skill=file.parent.name):
                title = file.parent.name
                header, body = file.read_text(encoding="utf-8").split("---\n", 2)[1:]
                front = yaml.safe_load(header)
                self.assertEqual(front["name"], title)
                self.assertRegex(title, r"^resolve-[a-z-]+$")
                self.assertEqual(front["metadata"]["author"], "Mintimate")
                self.assertTrue(front["description"])
                self.assertLess(len(body.splitlines()), 100)
                ui = yaml.safe_load((file.parent/"agents/openai.yaml").read_text(encoding="utf-8"))["interface"]
                self.assertIn("$"+title, ui["default_prompt"])
                self.assertTrue(25 <= len(ui["short_description"]) <= 64)

    def test_discovery_cost(self):
        descriptions = [yaml.safe_load(f.read_text(encoding="utf-8").split("---", 2)[1])["description"]
                        for f in (ROOT / "skills").glob("*/SKILL.md")]
        self.assertLess(sum(map(len, descriptions)), 900)
        sizes = [len(f.read_text(encoding="utf-8")) for f in (ROOT / "skills").glob("*/SKILL.md")]
        self.assertLess(sum(sizes), 13_000)
        self.assertLess(max(sizes), 1_200)

    def test_local_links_and_json(self):
        docs = list(ROOT.glob("*.md"))
        for d in ("examples", "skills"):
            docs.extend((ROOT/d).rglob("*.md"))
        for file in docs:
            source = file.read_text(encoding="utf-8")
            for dest in re.findall(r"\[[^\]]+\]\(([^)]+)\)", source):
                if dest.startswith(("https:", "#")):
                    continue
                path = (file.parent / dest.split("#")[0]).resolve()
                self.assertIn(ROOT, path.parents)
                self.assertTrue(path.is_file(), (file.name, dest))
            for body in re.findall(r"```json\n(.*?)\n```", source, re.S):
                self.assertIsInstance(json.loads(body), dict)
