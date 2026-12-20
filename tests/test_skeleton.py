"""Verify the encoded pictures with synthetic inputs, outside the checkout."""
import importlib.util
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / "skills/resolve-motion/scripts/render.py"
READY = importlib.util.find_spec("PIL") and shutil.which("ffmpeg") and shutil.which("ffprobe")


@unittest.skipUnless(READY, "requires Pillow, ffmpeg and ffprobe")
class SkeletonTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.out = Path(folder.name) / "private-cut.mov"

    def render(self, kind, *flags, fail=False):
        result = subprocess.run(
            [
                sys.executable,
                str(SCRIPT),
                str(self.out),
                "--size",
                "480x270",
                "--fps",
                "30000/1001",
                "--frames",
                "60",
                "--style",
                kind,
                *flags,
            ],
            capture_output=True,
            text=True,
            timeout=60,
        )
        if fail:
            self.assertNotEqual(result.returncode, 0)
            self.assertFalse(self.out.exists())
            return
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout)

    def decoded(self):
        from PIL import Image

        data = subprocess.check_output(
            [
                "ffmpeg",
                "-v",
                "error",
                "-nostdin",
                "-i",
                str(self.out),
                "-pix_fmt",
                "rgba",
                "-f",
                "rawvideo",
                "-",
            ],
            timeout=45,
        )
        size = 480 * 270 * 4
        self.assertEqual(len(data), 60 * size)
        return [Image.frombytes("RGBA", (480, 270), data[k : k + size]) for k in range(0, len(data), size)]

    def test_intro_logo_and_opaque_hold(self):
        from PIL import Image

        mark = self.out.with_suffix(".png")
        Image.new("RGBA", (18, 10), (0, 255, 0, 255)).save(mark)
        meta = self.render(
            "intro",
            "--logo",
            str(mark),
            "--cue",
            "19",
            "--cue",
            "30",
            "--cue",
            "42",
            "--start",
            "25",
            "--track",
            "2",
            "--timeline",
            "Cut_work",
        )
        self.assertEqual(meta["background"], "opaque")
        self.assertEqual(meta["events"], dict(base=19, middle=30, cap=42))
        self.assertEqual(meta["fps"], "30000/1001")
        samples = {pos["frame"] for pos in meta["timeline_frames"]["positions"]}
        self.assertTrue({24, 25, 44, 55, 67, 84, 85} <= samples)
        self.assertTrue(all(0 <= f < 60 for f in meta["review_frames"]))
        frames = self.decoded()
        self.assertTrue(all(frame.getchannel("A").getextrema() == (255, 255) for frame in frames))
        # At the last layer's impact the user mark has landed and stays in place.
        self.assertLess(frames[26].getpixel((354, 120))[1], 180)
        for n in (42, 59):
            self.assertGreater(frames[n].getpixel((354, 120))[1], 240)
        self.assertNotEqual(frames[19].tobytes(), frames[30].tobytes())

    def test_outro_clicks_and_public_summary(self):
        meta = self.render(
            "outro",
            "--accent",
            "30FF60",
            "--item",
            "Like",
            "--item",
            "Coin",
            "--item",
            "Save",
            "--title",
            "Demo",
            "--subtitle",
            "Form",
            "--public-summary",
            "--track",
            "2",
            "--start",
            "120",
            "--timeline",
            "Private",
        )
        self.assertFalse({"output", "append_clips", "timeline_frames"} & meta.keys())
        for key in [str(self.out.parent), "Private", "Demo", "private-cut"]:
            self.assertNotIn(key, json.dumps(meta))
        frames = self.decoded()
        self.assertEqual(meta["events"], dict(like=23, coin=33, save=43))
        for (name, n), x in zip(meta["events"].items(), (48, 147, 246)):
            self.assertTrue({n - 1, n} <= set(meta["review_frames"]))

            def green(frame):
                return sum(
                    g > 205 and r < 120 and b < 150
                    for r, g, b, _ in frame.crop((x - 14, 213, x + 15, 243)).getdata()
                )

            self.assertEqual(green(frames[n - 1]), 0, name)
            self.assertGreater(green(frames[n]), 18, name)
            self.assertGreater(green(frames[-1]), 18, name)
        # The spinning coin must be visible over the player before it hits the button.
        self.assertTrue(
            any(
                r > 210 and 125 < g < 225 and b < 110
                for f in frames[27:32]
                for r, g, b, _ in f.crop((98, 148, 164, 207)).getdata()
            )
        )

    def test_overlay_has_open_corners_and_fades(self):
        meta = self.render("outro", "--transparent", "--codec", "prores")
        self.assertEqual(meta["background"], "transparent")
        frames = self.decoded()
        for n in (0, 59):
            self.assertLess(max(frames[n].getchannel("A").getextrema()), 4)
        for n in (17, 38, 47):
            self.assertLess(frames[n].getpixel((0, 0))[3], 4)
            self.assertGreater(frames[n].getpixel((180, 125))[3], 245)

    def test_bad_requests_leave_no_movie(self):
        for kind, flags in [
            ("intro", ["--frames", "36"]),
            ("intro", ["--item", "label"]),
            ("outro", ["--item", "label"]),
            ("intro", ["--subtitle", "label"]),
            ("outro", ["--accent", "123"]),
            ("intro", ["--logo", "missing.png"]),
            ("outro", ["--cue", "20", "--cue", "26"]),
            ("outro", ["--cue", "20", "--cue", "21", "--cue", "42"]),
            ("outro", ["--cue", "20", "--cue", "32", "--cue", "55"]),
            ("lower", ["--transparent"]),
            ("card", ["--logo", "mark.png"]),
        ]:
            with self.subTest(kind=kind, flags=flags):
                self.render(kind, *flags, fail=True)
