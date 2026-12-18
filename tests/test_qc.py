import json
import runpy
from fractions import Fraction
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

SCRIPT = Path(__file__).parents[1] / "skills/resolve-qc/scripts/inspect_video.py"


class Cadence(unittest.TestCase):
    def test_vfr_intervals_are_not_dropped_frames(self):
        cadence = runpy.run_path(str(SCRIPT))["cadence"]
        intervals = [1001]*30 + [2002]*4 + [4004]
        stats = cadence(intervals, Fraction(len(intervals)*30000, sum(intervals)), Fraction(1,30000))
        self.assertEqual(stats["cadence_status"], "review_vfr_or_timestamps")
        self.assertEqual(stats["irregular_steps"], 35)
        self.assertEqual(stats["dominant_step_ticks"], 1001)
        self.assertEqual([v["count"] for v in stats["step_histogram"]], [30,4,1])

    def test_rounding_empty_duplicate_and_bounded_histogram(self):
        cadence = runpy.run_path(str(SCRIPT))["cadence"]
        def read(values):
            return cadence(values, Fraction(30000,1001), Fraction(1,1000))
        self.assertEqual(read([33,34,33])["cadence_status"], "regular_within_tick")
        self.assertEqual(read([])["cadence_status"], "insufficient_data")
        self.assertEqual(read([33,0])["cadence_status"], "review_duplicate_pts")
        self.assertEqual(read(list(range(1,51)))["other_intervals"], 42)


@unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "requires FFmpeg")
class VideoInspection(unittest.TestCase):
    def test_local_change_with_continuous_clock(self):
        with tempfile.TemporaryDirectory() as d:
            src = Path(d) / "sample.mp4"
            frames = []
            for n in range(24):
                image = bytearray(96*64)
                x = 8 if n < 12 else 45
                for y in range(20, 28):
                    image[y*96+x:y*96+x+8] = bytes([255])*8
                frames.append(image)
            subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-n", "-f", "rawvideo",
                            "-pix_fmt", "gray", "-video_size", "96x64", "-framerate", "24",
                            "-i", "-", "-c:v", "libx264", "-bf", "2", "-g", "8", "-crf", "10",
                            "-pix_fmt", "yuv420p", str(src)], input=b"".join(frames), check=True)
            call = [sys.executable, str(SCRIPT), str(src), "--roi", "0,0,64,48", "--frames", "24"]
            data = json.loads(subprocess.check_output(call))
            self.assertEqual(data["irregular_steps"], 0)
            self.assertEqual(data["max_key_interval_packets"], 8)
            self.assertEqual(data["motion"]["quiet_then_change"][0]["before_frame"], 12)
            self.assertEqual(data["motion"]["active_intervals"], 1)
            self.assertNotEqual(subprocess.run(call+["--start", "5"], capture_output=True).returncode, 0)
            self.assertNotEqual(subprocess.run(call+["--roi", "90,0,32,16"], capture_output=True).returncode, 0)
