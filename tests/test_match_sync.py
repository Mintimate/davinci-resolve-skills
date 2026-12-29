import importlib.util
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
import wave

BASE = Path(__file__).parents[1] / "skills"
MATCH = BASE / "resolve-qc/scripts/match.py"
SYNC = BASE / "resolve-audio/scripts/sync.py"


@unittest.skipUnless(importlib.util.find_spec("numpy") and shutil.which("ffmpeg") and shutil.which("ffprobe"),
                     "requires NumPy and FFmpeg")
class DeliveryComparison(unittest.TestCase):
    def test_positive_and_negative_lag_and_silence(self):
        import numpy as np
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            one, two = root / "a.wav", root / "b.wav"
            noise = np.random.default_rng(22).integers(-5000, 5000, size=48000, dtype=np.int16)
            def write(path, samples):
                with wave.open(str(path), "wb") as f:
                    f.setparams((1, 2, 16000, 0, "NONE", ""))
                    f.writeframes(samples.astype("<i2").tobytes())
            write(one, noise)
            write(two, np.roll(noise, 1200))
            def run(a, b, threshold):
                p = subprocess.run([sys.executable, str(SYNC), str(a), str(b), "--window", "1",
                                    "--tolerance-ms", str(threshold)], capture_output=True, text=True)
                return p.returncode, json.loads(p.stdout)
            bad, report = run(one, two, 5)
            self.assertEqual((bad, report["measured"], report["max_abs_lag_ms"]), (1,3,75))
            self.assertEqual(report["examples"][0]["lag_ms"], 75)
            self.assertEqual(run(two, one, 5)[1]["examples"][0]["lag_ms"], -75)
            self.assertEqual(run(one, two, 80)[0], 0)
            write(two, np.zeros_like(noise))
            bad, report = run(one, two, 5)
            self.assertEqual((bad, report["measured"]), (1, 0))

    def test_disjoint_spans_and_chapter_bar(self):
        with tempfile.TemporaryDirectory() as d:
            source, output = Path(d)/"source.mkv", Path(d)/"output.mkv"
            ff = ["ffmpeg", "-v", "error", "-nostdin", "-n", "-f", "lavfi", "-i",
                  "testsrc2=s=160x96:r=24:d=2", "-vf"]
            subprocess.run(ff + [r"select=lt(n\,12)+between(n\,24\,35),setpts=N/FRAME_RATE/TB",
                                 "-c:v","ffv1", str(source)], check=True)
            subprocess.run(ff + ["drawbox=0:80:160:16:white:t=fill", "-c:v","ffv1", str(output)], check=True)
            cmd = [sys.executable, str(MATCH), str(source), str(output), "--full-source",
                   "--span", "0:0:12", "--span", "12:24:12"]
            self.assertEqual(subprocess.run(cmd, capture_output=True).returncode, 1)
            result = json.loads(subprocess.check_output(cmd + ["--ignore-bottom", "16"]))
            self.assertEqual((result["frames"], result["flagged"]), (24, 0))
            for invalid in ("13:24:11","12:24:11","12:10:12","12:25:12"):
                p = subprocess.run(cmd[:-1] + [invalid,"--ignore-bottom","16","--max-mae","0.1"],
                                   capture_output=True)
                self.assertNotEqual(0, p.returncode)
