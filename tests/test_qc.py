import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

SCRIPT = Path(__file__).parents[1] / "skills/resolve-qc/scripts/inspect_video.py"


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
