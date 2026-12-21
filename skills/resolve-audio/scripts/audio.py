#!/usr/bin/env python3
"""Measure, audition, compare or gently process local audio without replacing originals."""
import argparse
from array import array
import hashlib
import json
import math
from pathlib import Path
import re
import subprocess
import sys
import wave

RATE = 48000


def run(args):
    result = subprocess.run(args, stdin=subprocess.DEVNULL, capture_output=True)
    if result.returncode:
        lines = result.stderr.decode(errors="replace").splitlines()
        raise ValueError("\n".join(lines[-4:]) or "Media command failed")
    return result.stdout, result.stderr.decode(errors="replace")


def number(value):
    if value is None or value == "N/A":
        return None
    x = float(value)
    return x if math.isfinite(x) else None


def stream_info(file, index):
    if index < 0 or not file.is_file():
        raise ValueError("Supply a local file and a non-negative audio stream index.")
    data, _ = run(["ffprobe", "-v", "error", "-select_streams", f"a:{index}",
                   "-show_entries", "stream=codec_name,channels,sample_rate,start_time,duration",
                   "-of", "json", str(file)])
    streams = json.loads(data)["streams"]
    if not streams:
        raise ValueError("Audio stream not found.")
    s = streams[0]
    return dict(stream=index, codec=s["codec_name"], channels=s["channels"],
                sample_rate=int(s["sample_rate"]), start_s=number(s.get("start_time")),
                duration_s=number(s.get("duration")))


def ff(file, index, level="error"):
    return ["ffmpeg", "-nostdin", "-hide_banner", "-nostats", "-v", level,
            "-i", str(file), "-map", f"0:a:{index}", "-vn", "-sn", "-dn"]


def event(file, info, cue):
    """Pick a candidate inside a narrow window, never guess a snap from silence."""
    if not math.isfinite(cue) or cue < 0:
        raise ValueError("Cue must be a finite non-negative time in audio seconds.")
    start = max(0, round((cue - .12) * RATE))
    end = round((cue + .12) * RATE)
    # Decode through the cue so seek granularity does not pick an adjacent frame.
    filters = (f"aresample={RATE},asetpts=N/SR/TB,highpass=f=2200,atrim=start_sample={start}:"
               f"end_sample={end}")
    raw, _ = run(ff(file, info["stream"]) + ["-af", filters, "-f", "f32le", "-"])
    samples = array("f")
    samples.frombytes(raw)
    if sys.byteorder != "little":
        samples.byteswap()
    ch = info["channels"]
    if start + len(samples) // ch <= round(cue * RATE):
        raise ValueError("Cue is beyond the audio stream.")
    if not all(math.isfinite(x) for x in samples):
        raise ValueError("Non-finite audio samples.")
    pos = max(range(len(samples)), key=lambda i: abs(samples[i]))
    peak = abs(samples[pos])
    if peak < 1e-6:
        return {"candidate_s": None, "high_band_peak_dbfs": None}
    return {"candidate_s": round((start + pos // ch) / RATE, 6),
            "high_band_peak_dbfs": round(20 * math.log10(peak), 2)}


def measure(file, index, cue):
    report = stream_info(file, index)
    if cue is not None:
        report.update(event(file, report, cue))
    _, log = run(ff(file, index, "info") + [
        "-af", "loudnorm=print_format=json", "-f", "null", "-"])
    found = re.search(r'\{\s*"input_i"[^}]*\}', log)
    if not found:
        raise ValueError("No loudnorm report. Check audio duration and FFmpeg build.")
    stats = json.loads(found.group(0))
    report.update(integrated_lufs=number(stats["input_i"]),
                  true_peak_dbtp=number(stats["input_tp"]),
                  range_lu=number(stats["input_lra"]))
    return report


def stream_hash(file, index):
    data, _ = run(ff(file, index) + ["-c:a", "copy", "-f", "hash", "-hash", "sha256", "-"])
    if not data.startswith(b"SHA256="):
        raise ValueError("Cannot hash audio packets.")
    return data.strip()


def compare(args):
    a = measure(args.source, args.stream, args.cue)
    b = measure(args.after, args.after_stream, args.cue)
    same = stream_hash(args.source, args.stream) == stream_hash(args.after, args.after_stream)
    result = dict(before=a, after=b, same_audio_payload=same)
    for field in ("start_s", "duration_s", "candidate_s"):
        if a.get(field) is not None and b.get(field) is not None:
            result[field[:-2] + "_delta_ms"] = round(1000 * (b[field] - a[field]), 3)
    return result


def check_output(out):
    if out.suffix.lower() != ".wav" or out.exists() or out.is_symlink():
        raise ValueError("Choose an unused .wav output. No files were replaced.")


def preview(args):
    """Extract a short listening copy on the same decoded time base as --cue."""
    out = args.output
    check_output(out)
    if (not math.isfinite(args.start) or args.start < 0
            or not math.isfinite(args.seconds) or args.seconds <= 0):
        raise ValueError("Use a finite non-negative start and a positive duration.")
    info = stream_info(args.source, args.stream)
    rate, channels = info["sample_rate"], info["channels"]
    if channels not in (1, 2):
        raise ValueError("Choose a mono or stereo stream for listening.")
    start, length = round(args.start * rate), round(args.seconds * rate)
    if length < 1:
        raise ValueError("Select at least one sample.")
    # Sample offsets also work for streams whose first timestamp is not zero.
    trim = f"atrim=start_sample={start}:end_sample={start + length},asetpts=N/SR/TB"
    pcm, _ = run(ff(args.source, args.stream) + [
        "-xerror", "-af", trim, "-c:a", "pcm_s16le", "-f", "s16le", "-"])
    frames = len(pcm) // (channels * 2)
    if not frames:
        raise ValueError("No audio in the selected range.")
    fingerprint = hashlib.sha256(f"{rate}:{channels}:".encode())
    fingerprint.update(pcm)
    with out.open("xb") as target, wave.open(target, "wb") as wav:
        wav.setparams((channels, 2, rate, frames, "NONE", ""))
        wav.writeframes(pcm)
    return dict(preview_id=fingerprint.hexdigest()[:16], stream=args.stream,
                start_s=start / rate, duration_s=frames / rate, truncated=frames < length,
                sample_rate=rate, channels=channels)


def enhance(args):
    file, out, idx = args.source, args.output, args.stream
    check_output(out)
    info = stream_info(file, idx)
    if info["channels"] not in (1, 2):
        raise ValueError("Preview expects a mono or stereo dialogue stem.")
    if args.cue is not None:
        event(file, info, args.cue)  # Validate the time before writing anything.
    graph = f"[0:a:{idx}]aresample={RATE},asetpts=N/SR/TB,"
    processing = "highpass=f=65,acompressor=threshold=0.125:ratio=1.6:attack=24:release=180"
    if args.cue is None:
        graph += processing + "[voice]"
    else:
        # FFmpeg samples gain at the start of each 1 ms block. Add one block of
        # headroom so the full ±80 ms stays dry even for a fractional cue.
        fade = f"clip((abs(t-{args.cue:.8f})-0.081)/0.040,0,1)"
        graph += ("asplit=2[src][fx];"
                  f"[src]asetnsamples=n=48:p=0,volume='1-{fade}':eval=frame[dry];"
                  f"[fx]{processing},asetnsamples=n=48:p=0,volume='{fade}':eval=frame[wet];"
                  "[dry][wet]amix=inputs=2:duration=first:normalize=0[voice]")
    # The encoder refuses collisions even if another process creates out first.
    run(["ffmpeg", "-nostdin", "-v", "error", "-n", "-i", str(file),
         "-filter_complex", graph, "-map", "[voice]", "-map_metadata", "-1",
         "-map_chapters", "-1", "-c:a", "pcm_f32le", "-rf64", "auto", str(out)])
    return measure(out, 0, args.cue)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    subs = cli.add_subparsers(dest="command", required=True)
    for name in ("measure", "compare", "enhance", "preview"):
        p = subs.add_parser(name)
        p.add_argument("source", type=Path)
        p.add_argument("--stream", type=int, default=0, help="Zero-based audio stream")
        if name == "preview":
            p.add_argument("--start", type=float, default=0, help="Seconds from decoded audio start")
            p.add_argument("--seconds", type=float, default=8, help="Listening duration (default 8)")
        else:
            p.add_argument("--cue", type=float, help="Event seconds from decoded audio start")
        if name == "compare":
            p.add_argument("after", type=Path)
            p.add_argument("--after-stream", type=int, default=0)
        if name in ("enhance", "preview"):
            p.add_argument("output", type=Path, help="New WAV file only")
    args = cli.parse_args()
    try:
        args.source = args.source.resolve()
        if args.command == "compare":
            args.after = args.after.resolve()
            result = compare(args)
        elif args.command in ("enhance", "preview"):
            args.output = args.output.absolute()
            result = preview(args) if args.command == "preview" else enhance(args)
        else:
            result = measure(args.source, args.stream, args.cue)
        print(json.dumps(result, allow_nan=False))
    except (OSError, ValueError, KeyError, OverflowError) as exc:
        cli.error(str(exc))


if __name__ == "__main__":
    main()
