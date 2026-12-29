#!/usr/bin/env python3
"""Measure delay between corresponding mixes, preserving a short summary by default."""
import argparse
from contextlib import contextmanager
import json
import math
from pathlib import Path
import subprocess
import sys

import numpy as np

RATE = 16000


def start_time(path):
    if not path.is_file():
        raise ValueError("Expected a local input")
    raw = subprocess.check_output(["ffprobe", "-v", "error", "-select_streams", "a:0",
        "-show_entries", "stream=start_time:format=format_name", "-of", "json", str(path)])
    probe = json.loads(raw)
    if not probe.get("streams"):
        raise ValueError("Missing first audio stream")
    value = probe["streams"][0].get("start_time")
    if value is not None:
        return float(value)
    return 0.0 if probe.get("format", {}).get("format_name") == "wav" else None


@contextmanager
def decoded(path):
    cmd = ["ffmpeg", "-nostdin", "-v", "error", "-xerror", "-i", str(path), "-map", "0:a:0",
           "-vn", "-sn", "-dn", "-ac", "1", "-ar", str(RATE), "-f", "f32le", "-"]
    with subprocess.Popen(cmd, stdout=subprocess.PIPE) as process:
        try:
            yield process.stdout
        finally:
            if process.poll() is None and sys.exc_info()[0] is not None:
                process.terminate()
            process.stdout.close()
        if process.wait() != 0:
            raise ValueError("Audio decode failed")


def estimate(x, y, radius, min_corr):
    """Positive lag means the second recording trails the first."""
    n = min(len(x), len(y))
    if n < RATE // 4:
        return {"status": "short"}
    x, y = x[:n].astype(float), y[:n].astype(float)
    x -= x.mean()
    y -= y.mean()
    energy = float(np.sqrt(np.dot(x, x) * np.dot(y, y)))
    if not math.isfinite(energy) or energy < n * 1e-10:
        return {"status": "silent"}
    size = 1 << (2 * n - 1).bit_length()
    curve = np.fft.irfft(np.fft.rfft(y, size) * np.fft.rfft(x, size).conj(), size)
    bound = min(radius, n // 3)
    lags = np.arange(-bound, bound + 1)
    scores = curve[lags] / energy
    peak = int(np.argmax(scores))
    lag = int(lags[peak])
    other = scores[np.abs(lags - lag) > RATE // 200]
    score = float(scores[peak])
    if score < min_corr or abs(lag) == bound:
        status = "weak"
    elif len(other) and np.max(other) > 0.98 * score:
        status = "ambiguous"
    else:
        status = "measured"
    return dict(status=status, sample_lag_ms=1000 * lag / RATE, correlation=round(score, 6))


def measure(args):
    ref, output = args.reference.resolve(), args.output.resolve()
    if ref.samefile(output):
        raise ValueError("Choose two separate files")
    first, second = start_time(ref), start_time(output)
    delta = None if first is None or second is None else (second - first) * 1000
    rows, lengths = [], [0, 0]
    window = round(args.window * RATE)
    with decoded(ref) as a, decoded(output) as b:
        while True:
            x, y = [np.frombuffer(stream.read(window * 4), dtype="<f4") for stream in (a, b)]
            if not len(x) and not len(y):
                break
            if len(x) and len(y):
                row = estimate(x, y, round(args.search_ms * RATE / 1000), args.min_corr)
                row["start_s"] = lengths[0] / RATE
                if row["status"] == "measured" and delta is not None:
                    row["lag_ms"] = round(delta + row["sample_lag_ms"], 4)
                rows.append(row)
            lengths[0] += len(x)
            lengths[1] += len(y)
    valid = [r for r in rows if "lag_ms" in r]
    flagged = [r for r in rows if "lag_ms" not in r or abs(r["lag_ms"]) > args.tolerance_ms]
    tail = round(1000 * (lengths[1] - lengths[0]) / RATE, 3)
    ok = bool(valid) and not flagged and abs(tail) <= args.max_tail_ms
    if args.details:
        with args.details.open("x", encoding="utf-8") as handle:
            json.dump(rows, handle)
    return dict(ok=ok, windows=len(rows), measured=len(valid), start_delta_ms=delta,
                decoded_length_delta_ms=tail, flagged=len(flagged), examples=flagged[:5],
                max_abs_lag_ms=max((abs(r["lag_ms"]) for r in valid), default=None),
                min_correlation=min((r["correlation"] for r in valid), default=None))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("reference", type=Path)
    p.add_argument("output", type=Path)
    p.add_argument("--tolerance-ms", type=float, required=True)
    p.add_argument("--max-tail-ms", type=float, default=100)
    p.add_argument("--search-ms", type=float, default=250)
    p.add_argument("--window", type=float, default=15)
    p.add_argument("--min-corr", type=float, default=.6)
    p.add_argument("--details", type=Path)
    a = p.parse_args()
    if not (0 <= a.tolerance_ms < a.search_ms and 1 <= a.search_ms <= 1000 * a.window / 3
            and .5 <= a.window <= 120 and 0 < a.min_corr <= 1 and 0 <= a.max_tail_ms < math.inf):
        p.error("Invalid window, search radius, threshold or tolerance")
    result = measure(a)
    print(json.dumps(result, allow_nan=False))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, ValueError, subprocess.CalledProcessError) as e:
        sys.exit(str(e))
