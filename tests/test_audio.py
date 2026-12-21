"""Synthetic mono, stereo, silence and impulse checks. No project or media needed."""
from array import array
import json
import math
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
import wave

SCRIPT = Path(__file__).resolve().parents[1] / "skills/resolve-audio/scripts/audio.py"
RATE = 48000


@unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "FFmpeg missing")
class AudioTest(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.source = self.root / "dry voice.wav"
        self.out = self.root / "pass.wav"

    def signal(self, cue=.5, channels=1, frames=RATE):
        samples = array("h")
        for n in range(frames):
            x = 0 if cue is None else int(7000 * math.sin(2 * math.pi * 35 * n / RATE))
            if cue is not None and n == round(cue * RATE):
                x = 26500
            samples.append(x)
            if channels == 2:
                samples.append(-x)
        if sys.byteorder != "little":
            samples.byteswap()
        with wave.open(str(self.source), "wb") as wav:
            wav.setparams((channels, 2, RATE, frames, "NONE", ""))
            wav.writeframes(samples.tobytes())

    def cli(self, *args, error=False):
        p = subprocess.run([sys.executable, str(SCRIPT), *map(str, args)],
                           capture_output=True, text=True)
        if error:
            self.assertNotEqual(p.returncode, 0)
            return
        self.assertEqual(p.returncode, 0, p.stderr)
        return json.loads(p.stdout)

    def test_preview_defaults_to_eight_seconds_and_keeps_stereo(self):
        self.signal(channels=2, frames=RATE * 10)
        original = self.source.read_bytes()
        report = self.cli("preview", self.source, self.out, "--start", ".25")
        self.assertEqual(report["duration_s"], 8)
        self.assertFalse(report["truncated"])
        self.assertEqual(report["start_s"], .25)
        with wave.open(str(self.source)) as src, wave.open(str(self.out)) as clip:
            self.assertEqual((clip.getnchannels(), clip.getframerate()), (2, RATE))
            src.setpos(RATE // 4)
            self.assertEqual(clip.readframes(RATE * 10), src.readframes(RATE * 8))
        self.assertEqual(self.source.read_bytes(), original)

    def test_preview_uses_selected_stream_and_decoded_start(self):
        self.signal()
        media = self.root / "streams.mkv"
        subprocess.run([
            "ffmpeg", "-nostdin", "-v", "error", "-f", "lavfi", "-i",
            "anullsrc=r=44100:cl=mono:d=2", "-itsoffset", "0.75", "-i", str(self.source),
            "-map", "0:a", "-map", "1:a", "-c:a", "pcm_s16le", str(media)
        ], check=True)
        a = self.cli("preview", media, self.out, "--stream", "1", "--start", ".4", "--seconds", ".2")
        b = self.cli("preview", self.source, self.root / "voice.wav", "--start", ".4", "--seconds", ".2")
        self.assertEqual(a["stream"], 1)
        self.assertEqual(a["preview_id"], b["preview_id"])
        c = self.cli("preview", media, self.root / "silence.wav")
        self.assertEqual(c["sample_rate"], 44100)

    def test_preview_identifies_repeats_and_reports_short_tail(self):
        self.signal()
        a = self.cli("preview", self.source, self.out, "--start", ".5")
        self.assertTrue(a["truncated"])
        self.assertEqual(a["duration_s"], .5)
        b = self.cli("preview", self.source, self.root / "b.wav", "--start", ".5", "--seconds", ".5")
        self.assertFalse(b["truncated"])
        self.assertEqual(a["preview_id"], b["preview_id"])
        c = self.cli("preview", self.source, self.root / "c.wav", "--seconds", ".5")
        self.assertNotEqual(a["preview_id"], c["preview_id"])
        self.assertNotIn(str(self.root), json.dumps(a))

    def test_preview_rejects_invalid_ranges_stream_and_overwrite(self):
        self.signal()
        for key, value in [("--start", "-1"), ("--start", "1"), ("--seconds", "0"),
                           ("--seconds", "nan"), ("--seconds", "inf"), ("--stream", "1")]:
            self.cli("preview", self.source, self.out, key, value, error=True)
            self.assertFalse(self.out.exists())
        self.out.write_bytes(b"keep")
        self.cli("preview", self.source, self.out, error=True)
        self.assertEqual(self.out.read_bytes(), b"keep")

    def test_preserves_snap_but_processes_rest(self):
        self.signal(channels=2)
        original = self.source.read_bytes()
        flags = ["--cue", ".5"]
        out = self.cli("enhance", self.source, self.out, *flags)
        self.assertEqual((out["channels"], out["sample_rate"]), (2, RATE))
        self.assertAlmostEqual(out["duration_s"], 1.0, places=5)
        self.assertAlmostEqual(out["candidate_s"], .5, places=4)
        self.assertIsInstance(out["integrated_lufs"], float)
        info = self.cli("compare", self.source, self.out, *flags)
        self.assertFalse(info["same_audio_payload"])
        self.assertLess(abs(info["candidate_delta_ms"]), .2)
        pcm = subprocess.check_output(["ffmpeg", "-nostdin", "-v", "error", "-i",
                                       str(self.out), "-f", "s16le", "-"])
        with wave.open(str(self.source), "rb") as wav:
            dry = wav.readframes(RATE)
        self.assertEqual(len(dry), len(pcm))
        self.assertEqual(pcm[90000:100000], dry[90000:100000])
        self.assertNotEqual(pcm[5000:10000], dry[5000:10000])
        self.assertEqual(self.source.read_bytes(), original)

    def test_fractional_cue_protects_entire_core(self):
        # The impulse lands in the middle of a 48-sample volume block.
        center = RATE + 24
        radius = 80 * RATE // 1000
        cue = center / RATE
        self.signal(cue, frames=2 * RATE)
        self.cli("enhance", self.source, self.out, "--cue", cue)

        def decode(file):
            return subprocess.check_output([
                "ffmpeg", "-nostdin", "-v", "error", "-i", str(file), "-f", "f32le", "-"
            ])

        dry, wet = decode(self.source), decode(self.out)
        core = slice(4 * (center - radius), 4 * (center + radius + 1))
        self.assertEqual(len(wet), 2 * RATE * 4)
        self.assertTrue(wet[core] == dry[core], "Expected unaltered audio within ±80 ms")
        self.assertTrue(wet[:RATE] != dry[:RATE])

    def test_rejects_collision_bad_cue_and_missing_stream(self):
        self.signal()
        self.out.write_bytes(b"keep")
        self.cli("enhance", self.source, self.out, error=True)
        self.assertEqual(self.out.read_bytes(), b"keep")
        self.cli("enhance", self.source, self.source, error=True)
        self.cli("measure", self.source, "--stream", 1, error=True)
        other = self.root / "unused.wav"
        self.cli("enhance", self.source, other, "--cue", 2, error=True)
        self.assertFalse(other.exists())

    def test_shifted_impulse(self):
        self.signal(.5)
        self.source.rename(self.out)
        self.signal(.52)
        info = self.cli("compare", self.out, self.source, "--cue", .5)
        self.assertFalse(info["same_audio_payload"])
        self.assertAlmostEqual(info["candidate_delta_ms"], 20, places=1)

    def test_silence_and_comparison(self):
        self.signal(cue=None)
        same = self.cli("compare", self.source, self.source, "--cue", .2)
        self.assertTrue(same["same_audio_payload"])
        self.assertIsNone(same["before"]["integrated_lufs"])
        self.assertIsNone(same["before"]["candidate_s"])
        self.assertNotIn("candidate_delta_ms", same)
        mono = self.cli("enhance", self.source, self.out)
        self.assertEqual(mono["channels"], 1)


if __name__ == "__main__":
    unittest.main()
