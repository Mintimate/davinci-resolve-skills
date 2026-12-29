#!/usr/bin/env python3
"""Compare ordered source spans to actual exported frames. CFR and equal rasters only."""
import argparse
from contextlib import contextmanager
from fractions import Fraction
import json
import math
from pathlib import Path
import subprocess
import sys

import numpy as np


def probe(path):
    if not path.is_file():
        raise ValueError("Expected local video")
    data = json.loads(subprocess.check_output(["ffprobe", "-v", "error", "-select_streams", "v:0",
        "-show_entries", "stream=width,height,avg_frame_rate,r_frame_rate,nb_frames", "-of", "json", str(path)]))
    if not data.get("streams"):
        raise ValueError("Missing video stream")
    v = data["streams"][0]
    rate = Fraction(v["avg_frame_rate"])
    if rate <= 0 or rate != Fraction(v["r_frame_rate"]):
        raise ValueError("Review variable frame rate before comparing")
    count = v.get("nb_frames")
    if not count or count == "N/A":
        count = subprocess.check_output(["ffprobe", "-v", "error", "-select_streams", "v:0",
            "-count_frames", "-show_entries", "stream=nb_read_frames", "-of", "csv=p=0", str(path)])
    return (v["width"], v["height"], rate), int(count)


def span(value):
    try:
        start, at, n = map(int, value.split(":"))
        if min(start, at) < 0 or n <= 0:
            raise ValueError
        return start, at, n
    except ValueError:
        raise argparse.ArgumentTypeError("Expected source_frame:output_frame:count") from None


def check_spans(spans, source_frames, output_frames, full):
    source_end, output_end = 0, 0
    for source, dest, length in spans:
        if source < source_end or dest < output_end:
            raise ValueError("Spans overlap or run backwards")
        if full and source != source_end:
            raise ValueError("Gap in source coverage")
        source_end, output_end = source + length, dest + length
        if source_end > source_frames or output_end > output_frames:
            raise ValueError("Span outside an input")
    if full and source_end != source_frames:
        raise ValueError("Source not covered to its end")


@contextmanager
def decode(path, spans, side, width, height, ignored):
    # Use display-order frame numbers. Seeking by rounded timestamps can skip a boundary.
    ranges = "+".join(f"between(n\\,{s[side]}\\,{s[side]+s[2]-1})" for s in spans)
    filters = (f"select={ranges},crop=iw:ih-{ignored}:0:0:exact=1,"
               f"scale={width}:{height}:flags=area,format=gray")
    command = ["ffmpeg", "-v", "error", "-nostdin", "-xerror", "-threads", "3", "-noautorotate",
               "-i", str(path), "-map", "0:v:0", "-an", "-sn", "-dn", "-filter_threads", "1",
               "-vf", filters, "-fps_mode", "passthrough", "-frames:v", str(sum(s[2] for s in spans)),
               "-f", "rawvideo", "-"]
    with subprocess.Popen(command, stdout=subprocess.PIPE) as process:
        try:
            yield process.stdout
        finally:
            if process.poll() is None and sys.exc_info()[0] is not None:
                process.terminate()
            process.stdout.close()
        if process.wait():
            raise ValueError("Frame decode failed")


def compare(args):
    source, output = args.source.resolve(), args.output.resolve()
    if source.samefile(output):
        raise ValueError("Choose two separate files")
    (w, h, rate), sn = probe(source)
    raster, dn = probe(output)
    if (w, h, rate) != raster:
        raise ValueError("Use matching rasters and frame rates")
    if not 0 <= args.ignore_bottom < h:
        raise ValueError("Invalid ignored height")
    check_spans(args.span, sn, dn, args.full_source)
    width = min(w, args.width)
    height = max(1, round(width * (h - args.ignore_bottom) / w))
    pixels = width * height
    worst, lowest, flat, failed, examples = 0, 1, 0, 0, []

    def read(stream):
        frame = stream.read(pixels)
        if len(frame) != pixels:
            raise ValueError("Missing frame")
        return np.frombuffer(frame, np.uint8).astype(float)

    with decode(source, args.span, 0, width, height, args.ignore_bottom) as a, \
            decode(output, args.span, 1, width, height, args.ignore_bottom) as b:
        for start, at, n in args.span:
            for i in range(n):
                x, y = read(a), read(b)
                mae = float(np.mean(np.abs(x-y)))
                worst = max(worst, mae)
                x -= x.mean()
                y -= y.mean()
                energy = np.sqrt(np.sum(x*x) * np.sum(y*y))
                if energy <= 1e-8:
                    corr = None
                    flat += 1
                else:
                    corr = float(np.sum(x*y) / energy)
                    lowest = min(lowest, corr)
                if mae > args.max_mae or corr is None or corr < args.min_correlation:
                    failed += 1
                    if len(examples) < 5:
                        examples.append(dict(source_frame=start+i, output_frame=at+i,
                                             mae=round(mae, 4), correlation=corr))
    count = sum(s[2] for s in args.span)
    return dict(ok=failed == 0, frames=count, source_frames=sn, spans=len(args.span),
                comparison_size=[width, height], ignored_bottom=args.ignore_bottom,
                max_mae=round(worst, 5), min_correlation=round(lowest, 7) if flat < count else None,
                flat_frames=flat, flagged=failed, examples=examples)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("source", type=Path)
    p.add_argument("output", type=Path)
    p.add_argument("--span", type=span, action="append", required=True,
                   help="source_frame:output_frame:count, repeat in playback order")
    p.add_argument("--ignore-bottom", type=int, default=0, help="Rows occupied by a known overlay")
    p.add_argument("--full-source", action="store_true")
    p.add_argument("--width", type=int, default=320)
    p.add_argument("--max-mae", type=float, default=3)
    p.add_argument("--min-correlation", type=float, default=.98)
    args = p.parse_args()
    if not 0 <= args.max_mae < math.inf or not 0 <= args.min_correlation <= 1 or args.width < 1:
        p.error("Invalid thresholds or width")
    result = compare(args)
    print(json.dumps(result, allow_nan=False))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, ValueError, KeyError, ZeroDivisionError, subprocess.CalledProcessError) as e:
        sys.exit(str(e))
