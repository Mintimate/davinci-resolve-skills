"""Exercise the actual CLI against disposable subtitles and generated media."""
from fractions import Fraction
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from xml.etree import ElementTree as ET

SCRIPT = Path(__file__).parents[1]/"skills/resolve-captions/scripts/retime.py"
MEDIA = shutil.which("ffmpeg") and shutil.which("ffprobe")
FF = ["ffmpeg", "-nostdin", "-n", "-v", "error"]


class Retime(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.plan = self.root/"edits.json"
        self.out = self.root/"new"
        self.srt = self.root/"before.srt"
        self.srt.write_text("1\n00:00:00,000 --> 00:00:01,001\n开场\n\n"
                            "2\n00:00:02,002 --> 00:00:04,004\n两行\n字幕\n", encoding="utf-8-sig")
        self.spec = dict(fps="30000/1001", source_frames=120, intro_frames=84, intro_title="片头",
                         chapters=[dict(frame=0, title="开场"), dict(frame=60, title="问题 #1; a=b")])

    def invoke(self, *extra, fail=False):
        self.plan.write_text(json.dumps(self.spec), encoding="utf-8")
        proc = subprocess.run([sys.executable, str(SCRIPT), str(self.plan),
                               "--srt", str(self.srt), "--out", str(self.out), *map(str, extra)],
                              text=True, capture_output=True)
        if fail:
            self.assertNotEqual(proc.returncode, 0, proc.stdout)
            self.assertNotIn("Traceback", proc.stderr)
            return
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertFalse(json.loads(proc.stdout)["imported"])
        return json.loads((self.out/"mapping.json").read_text(encoding="utf-8"))

    def test_prefix_frames_and_no_overwrite(self):
        data = self.invoke()
        self.assertEqual(data["output_frames"], 204)
        self.assertEqual([x["frame"] for x in data["chapters"]], [0,84,144])
        path = self.out/"captions.srt"
        text = path.read_text(encoding="utf-8")
        self.assertIn("00:00:02,803 --> 00:00:03,804", text)
        self.assertIn("00:00:04,805 --> 00:00:06,807", text)
        self.assertIn("两行\n字幕", text)
        self.invoke(fail=True)
        self.assertEqual(path.read_text(encoding="utf-8"), text)

    def test_keep_reorder_split_and_reuse(self):
        self.spec["keep"] = [[90,120],[0,30],[0,30]]
        data = self.invoke()
        self.assertEqual(data["output_frames"], 174)
        self.assertEqual(data["review_split_cues"], [2])
        self.assertEqual(data["removed_chapter_frames"], [60])
        self.assertEqual([v["frame"] for v in data["chapters"]], [0,114,144])
        self.assertEqual(data["output_cues"], 3)
        text = (self.out/"captions.srt").read_text(encoding="utf-8")
        self.assertLess(text.index("两行"),text.index("开场"))
        self.assertEqual(text.count("开场"),2)

    def test_reject_bad_ranges_chapters_and_cues(self):
        original = self.spec
        for update in [{"keep":[]},{"keep":[[1,121]]},{"keep":[[3,3]]},{"keep":[[True,5]]},
                       {"fps":"0"},{"fps":29.97},{"keep":[[1]]},{"source_frames":119},{"intro_frames":-1},{"unknown":1},
                       {"chapters":[{"title":"a","frame":60},{"title":"b","frame":60}]},
                       {"chapters":[{"title":"line\nbreak","frame":5}]}]:
            with self.subTest(update=update):
                self.spec = dict(original, **update)
                self.invoke(fail=True)
                self.assertFalse(self.out.exists())
        self.spec = original
        self.srt.write_text("1\n00:00:01,000 --> 00:00:01,001\nno frame\n",encoding="utf-8")
        self.invoke(fail=True)
        self.assertFalse(self.out.exists())

    @unittest.skipUnless(MEDIA, "requires FFmpeg")
    def test_ffmetadata_round_trip(self):
        data = self.invoke()
        f = self.root/"with.mp4"
        subprocess.run(FF+["-f","lavfi","-i","color=size=64x36:rate=30000/1001",
                            "-f","ffmetadata","-i",str(self.out/"chapters.ffmeta"),
                            "-map","0:v","-map_metadata","1","-map_chapters","1",
                            "-frames:v","204","-c:v","libx264",str(f)],check=True)
        chapters = json.loads(subprocess.check_output(["ffprobe","-v","error","-show_chapters",
                                                       "-of","json",str(f)]))["chapters"]
        self.assertEqual(len(chapters), 3)
        for want, got in zip(data["chapters"],chapters):
            self.assertEqual(got["tags"]["title"], want["title"])
            self.assertAlmostEqual(float(got["start_time"]), want["frame"]*1001/30000, delta=.001)

    @unittest.skipUnless(MEDIA, "requires FFmpeg")
    def test_fcpxml_moves_only_parent_with_nonzero_origin(self):
        movie = self.root/"intro 带声音.mov"
        subprocess.run(FF+["-f","lavfi","-i","color=size=160x90:rate=30000/1001:d=2.8028",
                           "-f","lavfi","-i","sine=frequency=440:sample_rate=48000:duration=2.8028",
                           "-c:v","libx264","-c:a","pcm_s16le",str(movie)], check=True)
        xml = self.root/"before.fcpxml"
        opts = ["--fcpxml",xml,"--intro",movie,"--timeline","New"]
        for version in ("1.8","1.10"):
            self.out = self.root/version
            link = ('<asset id="c" src="'+movie.as_uri()+'"/>' if version=="1.8" else
                    '<asset id="c"><media-rep kind="original-media" src="'+movie.as_uri()+'"/></asset>')
            source = f'''<fcpxml version="{version}"><resources>
<format id="r" frameDuration="1001/30000s" width="160" height="90"/>{link}
</resources><library><event><project name="Old" uid="old-project"><sequence format="r" tcStart="3600s" duration="1001/250s">
<spine><asset-clip offset="3600s" ref="c" start="1001/30000s" duration="1001/500s">
<asset-clip ref="c" lane="-1" offset="1001/30000s" duration="1001/500s"/>
<marker start="1001/30000s" value="speech"/></asset-clip>
<gap offset="1801001/500s" duration="1001/500s"/></spine></sequence></project></event></library></fcpxml>'''
            xml.write_text(source,encoding="utf-8")
            for invalid in (source.replace("3600s", "3601s", 1),source.replace("160","162",1),
                            source.replace("<marker", "<timeMap/><marker"),
                            source.replace(movie.as_uri(), "offline.mov")):
                xml.write_text(invalid,encoding="utf-8")
                self.invoke(*opts, fail=True)
                self.assertFalse(self.out.exists())
            xml.write_text(source,encoding="utf-8")
            self.spec["keep"] = [[0,90]]
            self.invoke(*opts,fail=True)
            del self.spec["keep"]
            self.invoke(*opts)
            self.assertEqual(xml.read_text(encoding="utf-8"),source)
            root = ET.parse(self.out/"timeline.fcpxml")
            self.assertEqual(root.find(".//project").get("name"),"New")
            self.assertNotIn("uid", root.find(".//project").attrib)
            self.assertEqual(root.find(".//asset[@id='prefix']").get("hasAudio"),"1")
            intro, body, gap = root.find(".//spine")
            self.assertEqual(intro.get("offset"),"3600s")
            self.assertEqual(Fraction(body.get("offset")[:-1]),3600+Fraction(84*1001,30000))
            self.assertEqual(Fraction(gap.get("offset")[:-1]),3600+Fraction(144*1001,30000))
            self.assertEqual(body.get("start"),"1001/30000s")
            self.assertEqual(body[0].get("offset"),"1001/30000s")
            self.assertEqual(body[1].get("start"),"1001/30000s")
