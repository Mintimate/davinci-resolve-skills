"""Synthetic frame-store, media and headless Blender checks. No live application required."""

import hashlib
import json
import os
import runpy
import shutil
import subprocess
import sys
import tempfile
import unittest
from fractions import Fraction
from pathlib import Path

from PIL import Image

SCRIPTS = Path(__file__).parents[1] / "skills/resolve-blender/scripts"
CLI = SCRIPTS / "render.py"
STORE = runpy.run_path(str(SCRIPTS / "frame_store.py"))
BLENDER = (
    os.environ.get("BLENDER_BIN")
    or shutil.which("blender")
    or "/Applications/Blender.app/Contents/MacOS/Blender"
)
MEDIA = bool(shutil.which("ffmpeg") and shutil.which("ffprobe"))


def call(*args, success=True):
    process = subprocess.run(
        [sys.executable, "-B", str(CLI), *map(str, args)],
        text=True,
        capture_output=True,
        timeout=120,
        check=False,
    )
    if success != (process.returncode == 0):
        raise AssertionError(process.stdout + process.stderr)
    return json.loads(process.stdout) if process.stdout else {}


def job(**overrides):
    base = {
        "size": [160, 90],
        "depth": 8,
        "first": 101,
        "last": 105,
        "preview": [],
        "fps": "30000/1001",
        "engine": "CYCLES",
        "device": "CPU",
        "alpha": True,
        "samples": 2,
        "display": "sRGB",
        "project": "source",
        "assets": "textures",
    }
    return {**base, **overrides}


def draw(number, path, alpha=True):
    image = Image.new("RGBA" if alpha else "RGB", (160, 90))
    image.paste((80, 110, 240, 255) if alpha else (80, 110, 240), (number - 90, 5, 90, 85))
    image.save(path)


class Sequence(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.root = Path(work.name)
        self.directory = self.root / "片段 01"
        self.render = STORE["render_frames"]

    def test_exact_rates_and_custom_first_frame(self):
        self.assertEqual(STORE["frame_rate"](30, 1.00100004673), Fraction(30000, 1001))
        self.assertEqual(STORE["frame_rate"](24, 1), 24)
        part = self.render(self.directory, job(), draw, limit=2)
        self.assertEqual(part["next_frames"], [103, 104, 105])
        self.assertTrue((self.directory / "frame_000000.png").is_file())
        self.assertEqual(call("status", self.directory, success=False)["state"], "partial")
        with self.assertRaises(FileExistsError):
            self.render(self.directory, job(), draw)

    def test_failed_frame_is_not_published(self):
        def failure(n, p):
            if n == 102:
                p.write_bytes(b"incomplete")
                raise RuntimeError("interrupted")
            draw(n, p)

        with self.assertRaises(RuntimeError):
            self.render(self.directory, job(), failure)
        self.assertFalse((self.directory / "frame_000001.png").exists())
        self.assertEqual(call("status", self.directory, "--deep", success=False)["ready"], 1)
        self.assertEqual(self.render(self.directory, job(), draw, resume=True)["rendered"], 4)

    def test_resume_preserves_untracked_output(self):
        self.render(self.directory, job(), draw, limit=1)
        other = self.directory / "frame_000002.png"
        other.write_bytes(b"not owned by this job")
        with self.assertRaisesRegex(ValueError, "Untracked output"):
            self.render(self.directory, job(), draw, resume=True)
        self.assertEqual(other.read_bytes(), b"not owned by this job")
        self.assertFalse((self.directory / "frame_000001.png").exists())

    def test_unregistered_file_created_mid_render_is_not_clobbered(self):
        target = self.directory / "frame_000000.png"

        def late(n, p):
            draw(n, p)
            target.write_bytes(b"concurrent file")

        with self.assertRaises(FileExistsError):
            self.render(self.directory, job(), late)
        self.assertEqual(target.read_bytes(), b"concurrent file")
        with self.assertRaisesRegex(ValueError, "Untracked output"):
            self.render(self.directory, job(), draw, resume=True)

    def test_resume_detects_same_length_corruption_and_refuses_drift(self):
        self.render(self.directory, job(), draw)
        first = self.directory / "frame_000000.png"
        original = first.read_bytes()
        modified = bytearray(original)
        modified[46] ^= 1
        first.write_bytes(modified)
        self.assertEqual(call("status", self.directory, "--deep", success=False)["next_frames"], [101])
        call("pack", self.directory, self.root / "blocked.mov", success=False)
        self.assertFalse((self.root / "blocked.mov").exists())
        for key, value in (
            ("device", "METAL"),
            ("project", "changed"),
            ("assets", "relinked"),
            ("samples", 16),
            ("last", 106),
            ("alpha", False),
        ):
            with self.assertRaises(ValueError):
                self.render(self.directory, job(**{key: value}), draw, resume=True)
        self.assertEqual(self.render(self.directory, job(), draw, resume=True)["rendered"], 1)
        self.assertEqual(first.read_bytes(), original)
        self.assertEqual(self.render(self.directory, job(), draw, resume=True)["rendered"], 0)

    def test_preview_and_disk_or_lock_refusals(self):
        state = self.render(self.directory, job(preview=[101, 103, 105]), draw)
        self.assertEqual((state["state"], state["ready"]), ("preview", 3))
        call("pack", self.directory, self.root / "preview.mov", success=False)
        with self.assertRaises(ValueError):
            self.render(self.directory, job(), draw, resume=True)
        with STORE["exclusive"](self.directory), self.assertRaises(ValueError):
            self.render(self.directory, job(preview=[101, 103, 105]), draw, resume=True)
        with self.assertRaises(ValueError):
            self.render(self.root / "other", job(), draw, reserve=10**30)

    def test_wrong_size_and_failed_publish_leave_existing_files_intact(self):
        with self.assertRaises(ValueError):
            self.render(self.directory, job(size=[480, 270]), draw)
        self.assertFalse((self.directory / "frame_000000.png").exists())
        src, dst = self.root / "clip.mov", self.root / "existing.mov"
        src.write_bytes(b"new")
        dst.write_bytes(b"kept")
        with self.assertRaises(FileExistsError):
            STORE["publish"](src, dst)
        self.assertEqual(dst.read_bytes(), b"kept")

    @unittest.skipUnless(MEDIA, "needs FFmpeg and ffprobe")
    def test_pack_opaque_and_alpha_and_refuse_overwrite(self):
        for alpha, profile in ((False, "HQ"), (True, "4444")):
            folder = self.directory / profile
            self.directory.mkdir(exist_ok=True)
            self.render(folder, job(alpha=alpha), lambda i, p, a=alpha: draw(i, p, a))
            movie = self.root / (profile + ".mov")
            result = call("pack", folder, movie, "--track", 3, "--at", 600)
            self.assertEqual(result["frames"], 5)
            self.assertEqual(result["fps"], "30000/1001")
            self.assertEqual(result["profile"], profile)
            self.assertEqual(result["clip"]["track"], "V3")
            self.assertEqual(result["end_exclusive"], 605)
            self.assertEqual(result["clip"]["source_in_frame"], 0)
            if alpha:
                self.assertEqual(result["alpha_range"], [0, 255])
            previous = movie.read_bytes()
            call("pack", folder, movie, success=False)
            self.assertEqual(previous, movie.read_bytes())

    @unittest.skipUnless(MEDIA, "needs FFmpeg and ffprobe")
    def test_odd_height_prores_and_scene_relative_marker(self):
        def odd(n, path):
            Image.new("RGB", (80, 45), (n, 50, 240)).save(path)

        marker = {"frame": 102, "name": "Contact"}
        spec = job(alpha=False, size=[80, 45], marker_count=1, markers=[marker])
        self.render(self.directory, spec, odd)
        report = call("pack", self.directory, self.root / "test.mov", "--at", 600)
        self.assertEqual(report["size"], [80, 45])
        self.assertEqual(report["markers"][0]["timeline_frame"], 601)

    @unittest.skipUnless(MEDIA, "needs FFmpeg and ffprobe")
    def test_uniform_alpha_does_not_pass_as_overlay(self):
        for value in (0, 255):

            def empty(n, p, a=value):
                Image.new("RGBA", (160, 90), (10, 100, 240, a)).save(p)

            folder = self.root / str(value)
            self.render(folder, job(), empty)
            target = self.root / "bad.mov"
            call("pack", folder, target, success=False)
            self.assertFalse(target.exists())


@unittest.skipUnless(Path(BLENDER).is_file() and MEDIA, "needs local Blender and FFmpeg")
class BlenderIntegration(unittest.TestCase):
    def test_independent_headless_scene_and_16bit_resume(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            project = root / "试验按钮.blend"
            call("demo", project, "--size", "160x90", "--fps", "24000/1001", "--frames", 8)
            original = hashlib.sha256(project.read_bytes()).digest()
            call("demo", project, success=False)
            probe = call("inspect", project, "--device", "cpu")
            self.assertEqual(probe["fps"], "24000/1001")
            self.assertEqual(probe["missing_assets"], 0)
            self.assertEqual(probe["marker_count"], 3)
            self.assertEqual(probe["markers"][0], {"frame": 3, "name": "Seat"})
            self.assertFalse(probe["sequencer"])
            call("render", project, root / "overflow", "--start", 10**9, "--end", 10**9 + 1, success=False)
            self.assertFalse((root / "overflow").exists())
            args = [project, root / "take", "--device", "cpu", "--samples", 2, "--start", 3, "--end", 7]
            call("render", *args, "--expect-fps", "24", success=False)
            self.assertFalse((root / "take").exists())
            trial = call(
                "preview",
                project,
                root / "preview",
                "--device",
                "cpu",
                "--samples",
                1,
                "--frames",
                3,
                6,
                "--scale",
                50,
            )
            self.assertEqual((trial["size"], trial["ready"], trial["depth"]), ([80, 45], 2, 8))
            partial = call("render", *args, "--limit", 2)
            self.assertEqual((partial["depth"], partial["next_frames"]), (16, [5, 6, 7]))
            finished = call("render", *args, "--resume")
            self.assertEqual((finished["state"], finished["rendered"]), ("complete", 3))
            packed = call("pack", root / "take", root / "test.mov")
            self.assertEqual(
                (packed["fps"], packed["frames"], packed["profile"]), ("24000/1001", 5, "4444")
            )
            self.assertEqual(hashlib.sha256(project.read_bytes()).digest(), original)
