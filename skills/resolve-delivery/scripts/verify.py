#!/usr/bin/env python3
"""Verify a local delivery against explicit requirements. Does not print paths or titles."""
import argparse
from fractions import Fraction
import json
from pathlib import Path
import subprocess
import sys


def inspect(f):
    if not f.is_file():
        raise ValueError("expected a local file")
    return json.loads(subprocess.check_output([
        "ffprobe", "-v", "error", "-show_entries",
        "stream=codec_type,codec_name,width,height,pix_fmt,avg_frame_rate,nb_frames,start_time,"
        "duration,sample_rate,channels,color_space,color_transfer,color_primaries,bit_rate,profile:"
        "chapter=start_time,end_time:chapter_tags=title", "-of", "json", str(f)]))


def tracks(meta, kind):
    return [x for x in meta.get("streams", []) if x["codec_type"] == kind]


def payload(f, kind):
    return subprocess.check_output(["ffmpeg", "-nostdin", "-v", "error", "-xerror",
        "-i", str(f), "-map", "0:"+kind, "-c", "copy", "-f", "streamhash", "-hash", "sha256", "-"])


def same_chapters(a, b, tolerance):
    for x, y in zip(a, b):
        title = x.get("tags", {}).get("title", "")
        if not title.strip() or title != y.get("tags", {}).get("title"):
            return False
        for key in ["start_time", "end_time"]:
            if abs(float(x[key])-float(y[key])) > tolerance:
                return False
    return len(a) == len(b)


def same_timing(a, b, tol):
    for x, y in zip(a, b):
        for key in ["start_time", "duration"]:
            if key not in x or key not in y or abs(float(x[key])-float(y[key])) > tol:
                return False
    return len(a) == len(b)


def measurements(video, audio, requested):
    def end(stream):
        return Fraction(stream["start_time"]) + Fraction(stream["duration"])

    tails = []
    for stream in audio:
        try:
            tails.append(round(float(end(stream) - end(video)) * 1000, 3))
        except (KeyError, ValueError, ZeroDivisionError):
            tails.append(None)
    bitrate = video.get("bit_rate", "")
    return dict(requested_kbps=requested, video_kbps=int(bitrate) / 1000 if bitrate.isdigit() else None,
                audio_end_minus_video_ms=tails)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=Path)
    parser.add_argument("--size", help="Expected dimensions, e.g. 1920x1080")
    parser.add_argument("--fps", type=Fraction, help="Exact rate, e.g. 30000/1001")
    parser.add_argument("--frames", type=int)
    parser.add_argument("--chapters", type=int)
    parser.add_argument("--audio", action="store_true", help="Require at least one audio stream")
    parser.add_argument("--codec", help="Expected ffprobe video codec, e.g. hevc")
    parser.add_argument("--profile", help="Expected profile, e.g. Main 10")
    parser.add_argument("--pix-fmt", help="Expected video pixel format")
    parser.add_argument("--sample-rate", type=int, help="Expected Hz on every audio stream")
    parser.add_argument("--subtitles", type=int, help="Embedded subtitle stream count")
    parser.add_argument("--requested-kbps", type=int, help="Encoder request for comparison only")
    parser.add_argument("--min-video-kbps", type=int, help="Explicit minimum measured video bitrate")
    parser.add_argument("--sha256", help="Compare the entire file to a previous SHA-256 digest")
    parser.add_argument("--same-audio", type=Path, help="Compare all audio payloads and timing to this file")
    parser.add_argument("--same-video", type=Path, help="Compare encoded video packets after remux")
    parser.add_argument("--same-chapters", type=Path, help="Match titles and chapter edges")
    parser.add_argument("--decode", action="store_true", help="Decode video and all audio through EOF")
    opt = parser.parse_args()
    f = opt.file.resolve()
    meta = inspect(f)
    videos = tracks(meta, "video")
    if len(videos) != 1:
        raise ValueError("expected one video stream")
    v = videos[0]
    rate = Fraction(v["avg_frame_rate"])
    if rate <= 0:
        raise ValueError("invalid average frame rate")
    aud = tracks(meta, "audio")
    chapters = meta.get("chapters", [])
    checks = {}
    notes = []
    metrics = measurements(v, aud, opt.requested_kbps)
    for key, expected in (("codec_name", opt.codec), ("profile", opt.profile), ("pix_fmt", opt.pix_fmt)):
        if expected is not None:
            checks[key] = v.get(key) == expected
    if opt.sample_rate is not None:
        checks["sample_rate"] = bool(aud) and all(
            x.get("sample_rate") == str(opt.sample_rate) for x in aud)
    if opt.subtitles is not None:
        checks["subtitle_count"] = len(tracks(meta, "subtitle")) == opt.subtitles
    if opt.min_video_kbps is not None:
        measured = metrics["video_kbps"]
        checks["bitrate"] = measured is not None and measured >= opt.min_video_kbps
    if opt.sha256 is not None:
        import hashlib
        digest = hashlib.sha256()
        with f.open("rb") as handle:
            for block in iter(lambda: handle.read(1024 * 1024), b""):
                digest.update(block)
        checks["file_hash"] = digest.hexdigest() == opt.sha256.lower()
    if opt.size:
        checks["size"] = f'{v["width"]}x{v["height"]}' == opt.size.lower()
    if opt.fps is not None:
        checks["fps"] = rate == opt.fps
        if rate != opt.fps:
            notes.append(f"Measured fps is {rate}. Check the exact source and target time bases, "
                         "not a rounded display label.")
    if opt.frames is not None:
        count = v.get("nb_frames")
        if not count or count == "N/A":
            count = subprocess.check_output(["ffprobe", "-v", "error", "-count_frames",
                "-select_streams", "v:0", "-show_entries", "stream=nb_read_frames", "-of",
                "csv=p=0", str(f)]).strip()
        checks["frames"] = int(count) == opt.frames
    if opt.chapters is not None:
        checks["chapter_count"] = len(chapters) == opt.chapters
    if opt.audio:
        checks["audio_present"] = bool(aud)
    if opt.same_chapters:
        ref = inspect(opt.same_chapters.resolve()).get("chapters", [])
        checks["chapters_match"] = bool(ref) and same_chapters(chapters, ref, float(.5 / rate))
    for kind, ref, selected in [("audio", opt.same_audio, aud), ("video", opt.same_video, videos)]:
        if ref:
            ref = ref.resolve()
            other = tracks(inspect(ref), kind)
            count_ok = bool(selected) and len(other) == len(selected)
            checks[kind+"_payload"] = count_ok and payload(f, kind[0]) == payload(ref, kind[0])
            checks[kind+"_timing"] = count_ok and same_timing(selected, other, float(.5 / rate))
            if kind == "audio":
                checks["audio_layout"] = count_ok and all(
                    (x.get("channels"), x.get("sample_rate")) ==
                    (y.get("channels"), y.get("sample_rate")) for x, y in zip(selected, other))
    if opt.decode:
        cmd = ["ffmpeg", "-v", "error", "-nostdin", "-xerror", "-i", str(f),
               "-map", "0:v:0", "-map", "0:a?", "-f", "null", "-"]
        checks["decode"] = subprocess.run(cmd).returncode == 0
    ok = all(checks.values()) if checks else None
    if ok is None:
        notes.append("Inspection only. No acceptance checks were requested.")
    status = "info_only" if ok is None else ("passed" if ok else "failed")
    print(json.dumps(dict(video=v, audio=aud, chapters=len(chapters), checks=checks, metrics=metrics,
                          ok=ok, status=status, notes=notes), indent=2))
    return 1 if ok is False else 0

if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, ValueError, KeyError, ZeroDivisionError, subprocess.CalledProcessError) as exc:
        sys.exit("Cannot verify: " + str(exc))
