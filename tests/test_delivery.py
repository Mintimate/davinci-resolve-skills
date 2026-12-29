from pathlib import Path
import json
import runpy
import subprocess
import shutil
import sys
import tempfile
import unittest

SCRIPT = Path(__file__).parents[1] / "skills/resolve-delivery/scripts/verify.py"
FF = ["ffmpeg", "-v", "error", "-nostdin", "-n"]


@unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "requires FFmpeg")
class Delivery(unittest.TestCase):
    def test_same_chapters_requires_actual_titles(self):
        same = runpy.run_path(str(SCRIPT))["same_chapters"]
        for title in (None, "", "  "):
            tags = {} if title is None else {"title": title}
            chapter = {"start_time":"0", "end_time":"1", "tags":tags}
            self.assertFalse(same([chapter],[chapter],.01))

    def test_probe_only_and_fractional_rate(self):
        with tempfile.TemporaryDirectory() as tmp:
            f = Path(tmp)/"fractional.mp4"
            subprocess.run(FF+["-f","lavfi","-i","testsrc2=s=160x90:r=30000/1001:d=1",
                                "-c:v","libx264",str(f)],check=True)
            base = [sys.executable,str(SCRIPT),str(f)]
            info = json.loads(subprocess.check_output(base))
            self.assertIsNone(info["ok"])
            self.assertEqual(info["status"],"info_only")
            bad = subprocess.run(base+["--fps","29.97"],capture_output=True)
            self.assertEqual(bad.returncode,1)
            self.assertIn("30000/1001", json.loads(bad.stdout)["notes"][0])
            good = json.loads(subprocess.check_output(base+["--fps","30000/1001"]))
            self.assertEqual(good["status"],"passed")

    def test_check_requested_and_measured_settings(self):
        import hashlib
        with tempfile.TemporaryDirectory() as tmp:
            f = Path(tmp) / "test.mp4"
            subprocess.run(FF + ["-f", "lavfi", "-i", "testsrc2=s=160x90:r=24:d=1",
                                 "-c:v", "libx264", "-pix_fmt", "yuv420p", str(f)], check=True)
            cmd = [sys.executable, str(SCRIPT), str(f), "--requested-kbps", "200000"]
            info = json.loads(subprocess.check_output(cmd))
            self.assertIsNone(info["ok"])
            self.assertLess(info["metrics"]["video_kbps"], 200000)
            digest = hashlib.sha256(f.read_bytes()).hexdigest()
            good = json.loads(subprocess.check_output(cmd + ["--codec", "h264", "--pix-fmt", "yuv420p",
                                       "--subtitles", "0", "--sha256", digest]))
            self.assertTrue(good["ok"])
            wrong = subprocess.run(cmd + ["--profile", "Main 10", "--sample-rate", "48000",
                               "--sha256", "0"*64, "--min-video-kbps", "200000"], capture_output=True)
            self.assertEqual(wrong.returncode, 1)
            self.assertFalse(any(json.loads(wrong.stdout)["checks"].values()))
        m = runpy.run_path(str(SCRIPT))["measurements"]
        report = m({"start_time":"0","duration":"1"}, [{"start_time":"0","duration":"1.064"}], None)
        self.assertEqual(report["audio_end_minus_video_ms"], [64.0])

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
