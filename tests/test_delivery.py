from pathlib import Path
import json
import subprocess
import shutil
import sys
import tempfile
import unittest

SCRIPT = Path(__file__).parents[1] / "skills/resolve-delivery/scripts/verify.py"
FF = ["ffmpeg", "-v", "error", "-nostdin", "-n"]


@unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "requires FFmpeg")
class Delivery(unittest.TestCase):
    def test_check_and_remux(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            video = d / "input.mp4"
            meta = d / "chapters.ffmeta"
            meta.write_text(";FFMETADATA1\n[CHAPTER]\nTIMEBASE=1/1000\nSTART=0\nEND=1000\ntitle=Part A\n", encoding="utf-8")
            subprocess.run(FF+["-f","lavfi","-i","testsrc2=s=160x90:r=30:d=1",
                               "-f","lavfi","-i","sine=frequency=600:duration=1:sample_rate=48000",
                               "-i",str(meta),"-map","0:v","-map","1:a","-map_chapters","2",
                               "-map_metadata","2","-c:v","libx264","-c:a","aac",str(video)],check=True)
            clean = d / "render.mp4"
            subprocess.run(FF+["-i",str(video),"-map","0:v","-map","0:a","-map_chapters","-1",
                               "-c","copy",str(clean)], check=True)
            result = d / "delivery.mp4"
            subprocess.run(FF+["-i",str(clean),"-i",str(video),"-map","0:v:0","-map","0:a:0",
                               "-map_metadata:g","-1","-map_chapters","1","-c","copy",
                               "-write_tmcd","0","-movflags","+faststart",str(result)],check=True)
            cmd = [sys.executable, str(SCRIPT), str(result), "--fps","30","--size","160x90",
                   "--frames","30","--audio","--chapters","1","--same-video",str(clean),
                   "--same-audio",str(clean),"--same-chapters",str(video),"--decode"]
            p = subprocess.run(cmd, capture_output=True, text=True)
            self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
            self.assertTrue(json.loads(p.stdout)["ok"])
            wrong = subprocess.run([sys.executable,str(SCRIPT),str(clean),"--frames","29",
                                    "--same-chapters",str(video)],capture_output=True,text=True)
            self.assertEqual(wrong.returncode,1)
            self.assertFalse(json.loads(wrong.stdout)["ok"])
