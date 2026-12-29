import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPT = Path(__file__).parents[1] / "skills/resolve-conform/scripts/conform.py"


class Conform(unittest.TestCase):
    def test_example_and_changed_narration(self):
        example = (SCRIPT.parents[1] / "references/manifest.md").read_text(encoding="utf-8")
        data = json.loads(example.split("```json\n")[1].split("```")[0])
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            script, srt = root / "input.json", root / "in.srt"
            for item in data["clips"]:
                (root / item["source"]).touch()
            script.write_text(json.dumps(data), encoding="utf-8")
            for i in (4, 5):
                srt.write_text("1\n00:00:00,000 --> 00:00:03,000\nA\n\n"
                               f"2\n00:00:0{i},000 --> 00:00:07,000\nB\n", encoding="utf-8")
                dest = root / str(i)
                cmd = [sys.executable, str(SCRIPT), str(script), "--srt", str(srt), "--out", str(dest)]
                summary = json.loads(subprocess.check_output(cmd))
                self.assertEqual(summary, dict(clips=4, chapters=2, frames=240))
                plan = json.loads((dest / "timeline.json").read_text(encoding="utf-8"))
                self.assertEqual(plan["clips"][1]["duration_frames"], i * 24)
                self.assertEqual(plan["clips"][2]["start_frame"], i * 24)
                self.assertEqual(plan["clips"][3]["start_frame"], i * 24 + 3)
                self.assertEqual((dest / "captions.srt").read_bytes(), srt.read_bytes())
                self.assertNotEqual(subprocess.run(cmd, capture_output=True).returncode, 0)
            for field, value in [("cue", 3), ("offset_frames", -1), ("track", "S1")]:
                changed = json.loads(json.dumps(data))
                changed["clips"][2][field] = value
                script.write_text(json.dumps(changed), encoding="utf-8")
                cmd[-1] = str(root / "bad")
                self.assertNotEqual(subprocess.run(cmd, capture_output=True).returncode, 0)
                self.assertFalse((root / "bad").exists())
