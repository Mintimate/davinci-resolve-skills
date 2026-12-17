#!/usr/bin/env python3
"""Convert an edit decision to an MCP request. Does not access Resolve."""
import argparse
from fractions import Fraction
import json
from pathlib import Path


def literal(s):
    if not s.strip() or any(ord(c) < 32 or ord(c) == 127 for c in s):
        raise ValueError("empty name or control character")
    return json.dumps(s, ensure_ascii=False)


def make(a):
    rate = Fraction(a.fps)
    if rate <= 0 or min(a.start, a.source_in, a.timeline_start) < 0:
        raise ValueError("invalid rate or frame index")
    if min(a.track, a.frames, a.timeline_frames, a.source_frames) <= 0:
        raise ValueError("lengths and tracks must be positive")
    if a.original == a.timeline:
        raise ValueError("choose a working copy distinct from original")
    for val in (a.pool_id, a.timeline, a.original, a.project):
        literal(val)
    s, end = a.start, a.start + a.frames
    if end > a.timeline_frames or a.source_in + a.frames > a.source_frames:
        raise ValueError("out of timeline or source bounds")
    absolute = s + a.timeline_start
    samples = sorted(i for i in {s-1, s, s+a.frames//2, end-1, end} if 0 <= i < a.timeline_frames)
    info = {"range": [s, end], "absolute_first": absolute,
            "absolute_last": absolute + a.frames - 1, "verify": {
                "tool": "timeline_frames", "arguments": {"layout": "grid",
                "positions": [{"frame": i} for i in samples]}}}
    if a.mode == "append":
        if not a.free:
            raise ValueError("inspect target interval and layer order before using --free")
        clip = {"media_pool_id": a.pool_id, "media": "video", "track": a.track,
                "record_seconds": float(s/rate), "in_seconds": float(a.source_in/rate),
                "duration_seconds": float(a.frames/rate)}
        info["request"] = {"tool": "append_clips", "arguments": {
            "timeline": a.timeline, "clips": [clip]}}
    else:
        template = Path(__file__).with_name("take.lua").read_text(encoding="utf-8")
        opts = dict(project=a.project, timeline=a.timeline, original=a.original, uid=a.pool_id,
                    old=a.old, track=a.track, start=absolute, length=a.frames,
                    base=a.timeline_start, timeline_frames=a.timeline_frames,
                    source_in=a.source_in, source_frames=a.source_frames,
                    rate=float(rate), apply=a.apply)
        config = ",".join(k + "=" + (literal(v) if isinstance(v, str) else json.dumps(v))
                          for k, v in opts.items())
        info["request"] = {"tool": "run_lua", "arguments": {
            "code": "local cfg={" + config + "}\n" + template}}
        info["writes_if_sent"] = a.apply
    return info


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    for prop in ("project", "original", "timeline", "fps", "pool-id"):
        cli.add_argument("--" + prop, required=True)
    for prop in ("timeline-start", "timeline-frames", "track", "start", "frames", "source-frames"):
        cli.add_argument("--" + prop, required=True, type=int)
    cli.add_argument("--source-in", type=int, default=0)
    modes = cli.add_subparsers(dest="mode", required=True)
    modes.add_parser("append").add_argument("--free", action="store_true",
        help="Declare that you have verified the destination is free for the entire interval")
    take = modes.add_parser("take")
    take.add_argument("--old", required=True, help="Current timeline item name")
    take.add_argument("--apply", action="store_true", help="Emit a write-capable request after preflight")
    try:
        print(json.dumps(make(cli.parse_args()), ensure_ascii=False, indent=2))
    except (ValueError, ZeroDivisionError) as e:
        cli.error(str(e))

if __name__ == "__main__":
    main()
