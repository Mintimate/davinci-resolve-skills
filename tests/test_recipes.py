"""Exercise the native Fusion recipe planner without opening Resolve."""
import importlib.util
import json
from pathlib import Path
import re
import subprocess
import sys
import unittest

BASE = Path(__file__).parents[1] / "skills" / "resolve-fusion-recipes"
SCRIPT = BASE / "scripts" / "recipe.py"
spec = importlib.util.spec_from_file_location("recipe", SCRIPT)
recipe = importlib.util.module_from_spec(spec)
spec.loader.exec_module(recipe)
EXAMPLES = {
    row["recipe"]: row for row in
    (json.loads(text) for text in re.findall(
        r"```json\n(.*?)\n```",
        (BASE / "references" / "recipes.md").read_text(encoding="utf-8"), re.S))
}


class Recipes(unittest.TestCase):
    def test_documented_examples_emit_tool_arguments(self):
        self.assertEqual(set(EXAMPLES), {"slide", "write_on", "scalar", "pop"})
        for name, args in EXAMPLES.items():
            p = subprocess.run([sys.executable, str(SCRIPT)], input=json.dumps(args),
                               text=True, capture_output=True, check=True)
            result = json.loads(p.stdout)
            self.assertEqual(result["check"]["range"], [120, 210])
            call = result["keyframe_fusion"]
            self.assertEqual(set(call), {"track", "index", "fusion_tool", "input", "easing", "keys"})
            self.assertEqual((call["track"], call["index"], call["fusion_tool"]),
                             (2, 0, args["tool"]))
            self.assertEqual(set(result["timeline_frames"]), {"width", "layout", "positions"})
            samples = [p["frame"] for p in result["timeline_frames"]["positions"]]
            self.assertEqual((samples[0], samples[-1]), (119, 210))
            field = "point" if name == "slide" else "value"
            keys = call["keys"]
            self.assertTrue(all(set(x) == {field, "seconds"} for x in keys))
            self.assertEqual([round(x["seconds"] * 30) for x in keys],
                             result["check"]["local_key_frames"])
            if name == "pop":
                self.assertEqual(result["check"]["local_key_frames"], [0, 10, 15, 79, 89])
                self.assertAlmostEqual(keys[1]["value"], args["size"] * 1.1)
            elif name == "write_on":
                self.assertEqual([x["value"] for x in keys], [0, 1])
                self.assertEqual(call["easing"], "linear")
            else:
                self.assertEqual([x[field] for x in keys],
                                 [args["from"], args["to"], args["to"], args["from"]])
                self.assertAlmostEqual(keys[-1]["seconds"], 89/30)

    def test_mcp_example_matches_plan(self):
        entry = (BASE / "SKILL.md").read_text(encoding="utf-8")
        args = json.loads(entry.split("```json\n", 1)[1].split("```", 1)[0])
        self.assertEqual(args, recipe.plan(EXAMPLES["write_on"])["keyframe_fusion"])

    def test_pop_uses_original_size_and_adds_peak_to_grid(self):
        q = dict(recipe="pop", kind="title", track=1, index=0, start=0, duration=120,
                 timeline_frames=120, fps=24, tool="Title", reg="TextPlus", input="Size",
                 type="Number", driver="static", existing_keys=0, comps=1, size=.09)
        plan = recipe.plan(q)
        self.assertEqual(plan["check"]["local_key_frames"], [0, 8, 12, 111, 119])
        self.assertIn({"frame": 8}, plan["timeline_frames"]["positions"])
        self.assertEqual([k["value"] for k in plan["keyframe_fusion"]["keys"]],
                         [0, .099, .09, .09, 0])
        for change in [{"input":"End"}, {"enter":2}, {"duration":20}, {"existing_keys":1},
                       {"driver":"connected"}, {"size":0}, {"size":True}, {"reg":"Transform"}]:
            with self.assertRaises(ValueError):
                recipe.plan(dict(q, **change))

    def test_fractional_fps_and_timeline_edges(self):
        plan = recipe.plan(dict(EXAMPLES["slide"], fps="30000/1001", start=0, timeline_frames=90))
        self.assertEqual(plan["check"]["local_key_frames"], [0, 12, 75, 89])
        self.assertAlmostEqual(plan["keyframe_fusion"]["keys"][1]["seconds"], .4004)
        frames = [p["frame"] for p in plan["timeline_frames"]["positions"]]
        self.assertEqual((min(frames), max(frames)), (0, 89))
        self.assertEqual(frames, sorted(set(frames)))

    def test_refuse_unsafe_or_ambiguous_targets(self):
        for change in (
            {"kind": "transition"}, {"kind": "compound"}, {"kind": "effect"}, {"kind": "video"},
            {"comps": 2}, {"comps": True}, {"driver": "connected"}, {"driver": "expression"},
            {"driver": "unknown"}, {"existing_keys": 1}, {"existing_keys": False}, {"clear": True},
            {"fps": "30000/0"}, {"fps": 0}, {"fps": "NaN"}, {"start": -1}, {"index": -1},
            {"track": 0}, {"duration": 26}, {"duration": 0}, {"enter": 90}, {"exit": 77},
            {"type": "Number"}, {"tool": ""}, {"easing": "maybe"}, {"to": [1.1, .5]},
            {"to": ["0", .5]}, {"to": [False, .5]}, {"timeline_frames": 209}, {"start": 1.2},
        ):
            with self.subTest(change=change), self.assertRaises((ValueError, ZeroDivisionError)):
                recipe.plan(dict(EXAMPLES["slide"], **change))
        for change in ({"reg": "Other"}, {"input": "StyledText"}, {"write_start": .3}):
            with self.assertRaises(ValueError):
                recipe.plan(dict(EXAMPLES["write_on"], **change))
        for change in ({"limits": [1, 0]}, {"to": 3}, {"to": float("inf")}, {"to": 0}):
            with self.assertRaises(ValueError):
                recipe.plan(dict(EXAMPLES["scalar"], **change))
        with self.assertRaises(ValueError):
            recipe.unique([("track", 1), ("track", 2)])


if __name__ == "__main__":
    unittest.main()
