import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

from PIL import Image

SKILLS = Path(__file__).parents[1] / "skills"
BOX = SKILLS / "resolve-tutorial/scripts/callout.py"
SUB = SKILLS / "resolve-captions/scripts/position.py"


class Tutorial(unittest.TestCase):
    def test_letterbox_crop_and_reserved_area(self):
        with tempfile.TemporaryDirectory() as tmp:
            png = Path(tmp) / "focus.png"
            cmd = [sys.executable, str(BOX), "--source","1920x1080","--canvas","1280x720",
                   "--crop","100,50,400,300","--viewport","100,20,800,300","--box","150,100,100,40"]
            # Fit the 400x300 crop inside the viewport, leaving 200px on each side.
            info = json.loads(subprocess.check_output(cmd+["--png", str(png)]))
            self.assertEqual(info["box"], [350,70,100,40])
            with Image.open(png) as image:
                self.assertEqual(image.getbbox(), (350,70,450,110))
                self.assertEqual(image.getpixel((400,90))[3], 0)
            for args in (["--bottom","620"],["--box","90,0,50,30"],["--png",str(png)]):
                self.assertNotEqual(subprocess.run(cmd+args, capture_output=True).returncode,0)

    def generate(self, root):
        raw = root / "talk.srt"
        raw.write_text("1\n00:00:00,000 --> 00:00:01,000\nLine 1\nLine 2\n",encoding="utf-8")
        cmd = [sys.executable,str(SUB),str(raw),"--out",str(root/"result"),"--fps","30000/1001",
               "--frames","30","--size","640x360","--bar","50","--gap","15","--font","Arial",
               "--font-size","30"]
        data = json.loads(subprocess.check_output(cmd))
        self.assertEqual(data["margin_v"],67)
        ass = root/"result"/"talk.ass"
        self.assertIn(r"Line 1\NLine 2",ass.read_text(encoding="utf-8"))
        self.assertIn("00:00:01,001",(root/"result"/"talk.srt").read_text(encoding="utf-8"))
        self.assertNotEqual(subprocess.run(cmd,capture_output=True).returncode,0)
        return ass

    def test_position(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.generate(Path(tmp))

    @unittest.skipUnless(shutil.which("mpv") and shutil.which("ffmpeg"),"requires mpv and FFmpeg")
    def test_headless_subtitle_pixels_clear_chapter_bar(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            ass = self.generate(root)
            video = root/"black.mp4"
            subprocess.run(["ffmpeg","-v","error","-nostdin","-n","-f","lavfi","-i",
                            "color=black:s=640x360:r=30:d=1",str(video)],check=True)
            subprocess.run(["mpv","--no-config","--msg-level=all=error","--no-audio","--sub-auto=no",
                            "--start=0.3","--frames=1","--vo=image","--vo-image-outdir="+tmp,
                            "--vo-image-format=png","--vf=sub","--sub-file="+str(ass),"--sid=1",
                            str(video)], check=True,timeout=20)
            with Image.open(next(root.glob("*.png"))) as frame:
                bounds = frame.convert("L").point(lambda px: 255 if px>120 else 0).getbbox()
                self.assertIsNotNone(bounds)
                self.assertLess(bounds[3],310)
                self.assertGreater(bounds[3]-bounds[1],30)
