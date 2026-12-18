"""Editorial timing is relative to the final timeline, not source timestamps."""
import json
from pathlib import Path
import subprocess
import sys
import unittest

SCRIPT = Path(__file__).parents[1] / "skills/resolve-template-library/scripts/cue.py"
COMMON = dict(fps=24, timeline_frames=2400)
CARD = dict(COMMON, card=[500, 554], edge="out", seconds=2, method="overlay")


def call(q, good=True):
    r = subprocess.run([sys.executable, str(SCRIPT)], input=json.dumps(q),
                       capture_output=True, text=True)
    if good:
        if r.returncode:
            raise AssertionError(r.stderr)
        return json.loads(r.stdout)
    if not r.returncode:
        raise AssertionError("should refuse " + str(q))


class Timing(unittest.TestCase):
    def test_stacked_sweeps_end_before_card(self):
        result = call(dict(CARD, observed=[[464, 500], [464, 500]]))
        self.assertEqual(result["range"], [530, 578])
        self.assertEqual(result["status"], "REVIEW")
        self.assertEqual(result["issues"], ["WRONG_RANGE", "MISSES_CUT", "STACKED_EFFECTS"])
        self.assertEqual(call(dict(CARD, edge="in"))["range"], [476, 524])
        samples = {p["frame"] for p in result["timeline_frames"]["positions"]}
        self.assertTrue({499, 500, 529, 530, 553, 554, 577, 578} <= samples)

    def test_ab_and_single_sided_use_different_evidence(self):
        ab = dict(COMMON, cut=554, seconds=2, method="fusion_ab")
        self.assertIn("SAME_AB_SOURCE", call(dict(ab, inputs=["A.Out", "A.Out"]))["issues"])
        self.assertIn("CHECK_AB_INPUTS", call(ab)["issues"])
        result = call(dict(ab, inputs=["A.Out", "B.Out"], observed=[[530, 578]]))
        self.assertEqual(result["status"], "CHECK_PICTURES")
        self.assertEqual(call(dict(CARD, method="native_edge"))["range"], [506, 554])
        self.assertIn("CROSSES_OTHER_CARD_EDGE",
                      call(dict(CARD, method="native_edge", seconds=3))["issues"])

    def test_caption_must_intersect_phrase(self):
        result = call(dict(COMMON, caption=[960, 1056], speech=[240, 288]))
        self.assertEqual(result["offset_seconds"], 30)
        self.assertEqual(result["issues"], ["NO_SPEECH_OVERLAP"])
        self.assertEqual(call(dict(COMMON, caption=[0, 15], speech=[14, 30]))["overlap_frames"], 1)
        self.assertEqual(call(dict(COMMON, caption=[15, 30], speech=[0, 15]))["overlap_frames"], 0)

    def test_fractional_and_invalid_boundaries(self):
        self.assertEqual(call(dict(CARD, fps="30000/1001"))["frames"], 60)
        for update in [{"edge":"unknown"}, {"seconds":False}, {"cut":10}, {"card":[0, 0]},
                       {"card":[800, 2400]}, {"observed":[[500, 400]]}, {"fps":"0/1"},
                       {"timeline_frames":True}, {"method":"movie"}, {"inputs":["A", "A"]}]:
            call(dict(CARD, **update), good=False)
