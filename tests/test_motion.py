"""Offline checks only. All generated assets live in an isolated directory."""
import importlib.util
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

SCRIPT = (Path(__file__).resolve().parents[1] / "skills" /
          "resolve-motion" / "scripts" / "render.py")
READY = importlib.util.find_spec("PIL") and shutil.which("ffmpeg") and shutil.which("ffprobe")


@unittest.skipUnless(READY, "requires Pillow, ffmpeg and ffprobe")
class MotionTests(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.out = Path(work.name) / "demo clip.mov"

    def call(self, *args, success=True):
        p = subprocess.run([sys.executable, str(SCRIPT), str(self.out), "--size",
                            "480x270", "--fps", "30000/1001", "--frames", "60", *args],
                           capture_output=True, text=True, timeout=60)
        if not success:
            self.assertNotEqual(p.returncode, 0)
            return p.stderr
        self.assertEqual(p.returncode, 0, p.stderr)
        return json.loads(p.stdout)

    def masks(self):
        raw = subprocess.check_output([
            "ffmpeg", "-nostdin", "-v", "error", "-i", str(self.out),
            "-vf", "alphaextract,format=gray", "-f", "rawvideo", "-"], timeout=60)
        unit = 480 * 270
        self.assertEqual(len(raw), unit * 60)
        return [raw[i:i + unit] for i in range(0, len(raw), unit)]

    def test_lower_third_and_mcp(self):
        info = self.call("--style", "lower", "--start", "300", "--track", "3",
                         "--timeline", "Cut_work")
        self.assertEqual(info["append_clips"]["timeline"], "Cut_work")
        self.assertNotIn("warning", info)
        self.assertEqual(info["pixel_format"], "argb")
        self.assertEqual(info["fps"], "30000/1001")
        args = info["append_clips"]["clips"][0]
        self.assertAlmostEqual(args["record_seconds"], 10.01)
        self.assertAlmostEqual(args["duration_seconds"], 2.002)
        self.assertEqual(args["media"], "video")
        self.assertEqual(args["track"], 3)
        self.assertTrue(Path(args["source"]).samefile(self.out))
        times = [p["frame"] for p in info["timeline_frames"]["positions"]]
        self.assertEqual((min(times), max(times)), (299, 360))
        self.assertIn(300, times)
        self.assertIn(359, times)
        mask = self.masks()
        self.assertEqual((max(mask[0]), max(mask[-1])), (0, 0))
        self.assertEqual(max(mask[30][:480*130]), 0)
        self.assertLess(0, max(mask[6]))
        self.assertLess(max(mask[6]), max(mask[30]))
        self.assertGreater(max(mask[30]), 230)
        before = self.out.read_bytes()
        self.assertIn("already exists", self.call(success=False))
        self.assertEqual(before, self.out.read_bytes())

    def test_timeline_start_without_name(self):
        info = self.call("--start", "0", "--track", "2")
        self.assertNotIn("timeline", info["append_clips"])
        self.assertIn("warning", info)
        self.assertIn("check_bounds", info)
        times = [p["frame"] for p in info["timeline_frames"]["positions"]]
        self.assertEqual((min(times), max(times)), (0, 60))

    def test_card_stagger_and_hold(self):
        info = self.call("--style", "card", "--item", "First row", "--item", "Second row",
                         "--cue", "5", "--cue", "27")
        self.assertNotIn("append_clips", info)
        frames = subprocess.check_output([
            "ffmpeg", "-nostdin", "-v", "error", "-i", str(self.out),
            "-pix_fmt", "rgb24", "-f", "rawvideo", "-"], timeout=60)
        frame_size = 3 * 480 * 270

        def row(n, y):
            pos = frame_size * n + 480 * 3 * y
            return frames[pos:pos + 480 * 3 * 24]

        self.assertGreater(max(row(22, 110)), 200)
        self.assertLess(max(row(22, 154)), 100)
        self.assertGreater(max(row(41, 154)), 200)
        self.assertEqual(row(41, 154), row(45, 154))

    def test_flow_prores(self):
        info = self.call("--style", "flow", "--codec", "prores")
        self.assertTrue(info["pixel_format"].startswith("yuva444"))
        mask = self.masks()
        self.assertLess(max(mask[0]), 4)
        self.assertGreater(min(mask[36]), 245)
        self.assertLess(max(mask[-1]), 4)

    def test_chapters_follow_mapping_and_stay_below_picture(self):
        mapping = self.out.parent/"mapping.json"
        mapping.write_text(json.dumps(dict(fps="30000/1001",output_frames=60,chapters=[
            dict(frame=0,title="Intro"),dict(frame=5,title="Topic"),dict(frame=30,title="End")
        ])),encoding="utf-8")
        args=["--style","chapters","--mapping",str(mapping),
              "--item","Intro","--item","-","--item","End"]
        for invalid in (["--frames","61"],["--fps","30"],["--start","1","--track","6"],
                        ["--cue","2"],["--item","Extra"]):
            self.call(*args,*invalid,success=False)
            self.assertFalse(self.out.exists())
        report=self.call(*args,"--start","0","--track","6","--timeline","Cut_work")
        self.assertEqual(report["frames"],60)
        self.assertEqual(report["append_clips"]["clips"][0]["track"],6)
        samples={s["frame"] for s in report["timeline_frames"]["positions"]}
        self.assertTrue({29,30,31}.issubset(samples))
        masks=self.masks()
        self.assertEqual(max(masks[30][:480*245]),0)
        self.assertGreater(min(masks[30][-480*12:]),225)
        rgb=subprocess.check_output(["ffmpeg","-nostdin","-v","error","-i",str(self.out),
                                     "-pix_fmt","rgb24","-f","rawvideo","-"])
        def color(frame,x):
            pos=((frame*270+260)*480+x)*3
            return rgb[pos:pos+3]
        self.assertEqual(color(29,20),color(30,260))
        self.assertEqual(color(29,260),color(30,20))
        self.assertNotEqual(color(29,20),color(30,20))

    def test_errors_create_no_media(self):
        for args in (["--timeline", "Cut_work"], ["--cue", "29", "--cue", "5"], ["--start", "90"],
                     ["--font", "missing-font.ttf"], ["--title", "X" * 200],
                     ["--fps", "0"], ["--fps", "1/0"], ["--track", "0", "--start", "20"]):
            with self.subTest(args=args):
                self.call(*args, success=False)
                self.assertFalse(self.out.exists())


if __name__ == "__main__":
    unittest.main()
