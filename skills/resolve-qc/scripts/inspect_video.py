#!/usr/bin/env python3
"""Local, read-only timing and region checks. Emit bounded JSON, never raw footage."""
import argparse
from collections import Counter
from fractions import Fraction
import json
import math
from pathlib import Path
import subprocess
import sys


def cadence(deltas, rate, tick):
    """Measure presentation intervals, not lost frames. Allow timescale rounding."""
    step = 1 / (rate * tick)
    lo, hi = math.floor(step), math.ceil(step)
    unusual = [i+1 for i, d in enumerate(deltas) if d <= 0 or not lo <= d <= hi]
    counts = Counter(deltas)
    histogram = [dict(ticks=d, ms=round(float(d*tick*1000), 4), count=n)
                 for d, n in counts.most_common(8)]
    positive = Counter({d: n for d, n in counts.items() if d > 0})
    main = positive.most_common(1)[0][0] if positive else None
    if not deltas:
        status = "insufficient_data"
    elif min(deltas) <= 0:
        status = "review_duplicate_pts"
    elif unusual:
        status = "review_vfr_or_timestamps"
    else:
        status = "regular_within_tick"
    return dict(cadence_status=status, dominant_step_ticks=main,
                interval_count=len(deltas), step_histogram=histogram,
                other_intervals=len(deltas)-sum(row["count"] for row in histogram),
                irregular_steps=len(unusual), suspect_packet_indices=unusual[:10],
                max_step_ms=round(float(max(deltas, default=0)*tick*1000), 4))


def timing(path):
    args = ["ffprobe", "-v", "error", "-select_streams", "v:0", "-of", "json",
            "-show_entries", "stream=codec_name,width,height,pix_fmt,color_range,color_space,"
            "color_transfer,color_primaries,avg_frame_rate,r_frame_rate,time_base,duration,nb_frames,has_b_frames"]
    streams = json.loads(subprocess.check_output(args + [str(path)])).get("streams", [])
    if not streams:
        raise ValueError("missing video")
    info = streams[0]
    rate = Fraction(info["avg_frame_rate"])
    tick = Fraction(info["time_base"])
    if min(rate, tick) <= 0:
        raise ValueError("no usable time base")
    args = ["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_packets",
            "-show_entries", "packet=pts,dts,flags", "-of", "compact=p=0:nk=0", str(path)]
    items = []
    incomplete = 0
    last = None
    out_of_order = 0
    with subprocess.Popen(args, stdout=subprocess.PIPE, text=True) as proc:
        for line in proc.stdout:
            fields = dict(x.split("=", 1) for x in line.rstrip().split("|") if "=" in x)
            if "pts" not in fields:
                continue
            if fields["pts"] == "N/A":
                incomplete += 1
                continue
            items.append((int(fields["pts"]), "K" in fields.get("flags", "")))
            if fields.get("dts", "N/A") != "N/A":
                now = int(fields["dts"])
                out_of_order += int(last is not None and now <= last)
                last = now
        if proc.wait():
            raise ValueError("packet probe failed")
    if not items:
        raise ValueError("no timestamped video packets")
    items.sort()
    stats = cadence([b[0]-a[0] for a, b in zip(items, items[1:])], rate, tick)
    if incomplete:
        stats["cadence_status"] = "review_missing_pts"
    keys = [i for i, (_, key) in enumerate(items) if key]
    gaps = [b-a for a, b in zip(keys, keys[1:])]
    return dict(video=info, timestamped_packets=len(items), missing_pts=incomplete,
                non_increasing_dts=out_of_order, key_packets=len(keys),
                first_key=keys[0] if keys else None,
                max_key_interval_packets=max(gaps, default=None),
                tail_packets=len(items)-keys[-1] if keys else None,
                **stats)


def analyse_roi(path, report, args):
    x, y, w, h = (int(v) for v in args.roi.split(","))
    v = report["video"]
    if (min(x, y) < 0 or min(w, h) < 2 or x+w > v["width"] or y+h > v["height"]
            or w*h > 1024*1024):
        raise ValueError("choose a region inside the image, at most one megapixel")
    if args.start < 0 or not 2 <= args.frames <= 900 or not 1 <= args.delta <= 255:
        raise ValueError("expected start >= 0, 2..900 frames, delta 1..255")
    if not 1 <= args.pixels <= w*h:
        raise ValueError("invalid pixel threshold")
    if report["irregular_steps"] or report["missing_pts"]:
        raise ValueError("inspect presentation timestamps first; ROI assumes regular frame cadence")
    start = max(0, (args.start - .001) / float(Fraction(v["avg_frame_rate"])))
    cmd = ["ffmpeg", "-nostdin", "-loglevel", "error", "-xerror", "-ss", f"{start:.9f}",
           "-i", str(path), "-map", "0:v:0", "-an", "-frames:v", str(args.frames),
           "-vf", f"crop={w}:{h}:{x}:{y}:exact=1,format=gray", "-fps_mode", "passthrough",
           "-f", "rawvideo", "-"]
    changed = []
    prev = None
    with subprocess.Popen(cmd, stdout=subprocess.PIPE) as proc:
        for _ in range(args.frames):
            buf = proc.stdout.read(w*h)
            if len(buf) != w*h:
                break
            if prev is not None:
                changed.append(sum(abs(a-b) >= args.delta for a, b in zip(prev, buf)))
            prev = buf
        if proc.wait():
            raise ValueError("region decode failed")
    if len(changed) != args.frames-1:
        raise ValueError("requested range exceeds decodable video")
    peaks, holds = [], []
    run = 0
    for i, pixels in enumerate(changed, args.start+1):
        if pixels < args.pixels:
            run += 1
        else:
            if run >= 3:
                holds.append({"before_frame": i, "quiet_intervals": run, "changed_pixels": pixels})
            peaks.append((pixels, i))
            run = 0
    return dict(region=[x, y, w, h], start_frame=args.start, intervals=len(changed),
                active_intervals=len(peaks), quiet_then_change=holds[:12],
                most_changed_frames=[i for _, i in sorted(peaks, reverse=True)[:6]],
                trailing_quiet=run)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("video", type=Path)
    p.add_argument("--roi", help="x,y,width,height in decoded pixels, origin top left")
    p.add_argument("--start", type=int, default=0)
    p.add_argument("--frames", type=int, default=60)
    p.add_argument("--delta", type=int, default=36)
    p.add_argument("--pixels", type=int, default=18)
    args = p.parse_args()
    try:
        path = args.video.resolve(strict=True)
        if not path.is_file():
            raise ValueError("expected local file")
        data = timing(path)
        if args.roi:
            data["motion"] = analyse_roi(path, data, args)
        print(json.dumps(data, ensure_ascii=False, indent=2))
    except (OSError, KeyError, ValueError, ZeroDivisionError, subprocess.CalledProcessError) as exc:
        sys.exit(f"Check failed: {exc}")

if __name__ == "__main__":
    main()
