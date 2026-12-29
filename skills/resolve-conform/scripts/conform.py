#!/usr/bin/env python3
"""Compile a dialogue-anchored edit to a local Resolve manifest. No project access."""
import argparse
from fractions import Fraction
import json
from pathlib import Path
import re
import sys


def integer(value, name, minimum=None):
    if type(value) is not int or (minimum is not None and value < minimum):
        raise ValueError("Invalid " + name)
    return value


def frames(stamp, rate):
    match = re.fullmatch(r"(\d{2,}):([0-5]\d):([0-5]\d),(\d{3})", stamp)
    if not match:
        raise ValueError("Invalid SRT timestamp")
    h, m, s, ms = map(int, match.groups())
    return round((h * 3600 + m * 60 + s + Fraction(ms, 1000)) * rate)


def timestamp(frame, rate):
    seconds, ms = divmod(round(frame * 1000 / rate), 1000)
    return f"{seconds//3600:02}:{seconds//60%60:02}:{seconds%60:02},{ms:03}"


def cues(path, rate, total):
    result, previous, blocks = {}, 0, []
    for block in re.split(r"\n[ \t]*\n+", path.read_text(encoding="utf-8-sig").strip()):
        lines = block.splitlines()
        if len(lines) < 3 or not lines[0].strip().isdigit():
            raise ValueError("Expected numbered SRT")
        i = int(lines[0])
        a, b = (frames(t.strip(), rate) for t in lines[1].split("-->"))
        if not i or i in result or not previous <= a < b <= total:
            raise ValueError(f"Check cue {i} for duplicate ID, order or range")
        result[i] = (a, b)
        previous = b
        blocks.append("\n".join([str(i), f"{timestamp(a, rate)} --> {timestamp(b, rate)}", *lines[2:]]))
    return result, "\n\n".join(blocks) + "\n"


def compile_plan(path, srt):
    spec = json.loads(path.read_text(encoding="utf-8-sig"))
    total = integer(spec.pop("duration_frames"), "duration_frames", 1)
    rate = Fraction(str(spec["fps"]))
    if not 0 < rate <= 120 or not spec["clips"]:
        raise ValueError("Invalid frame rate or empty clips")
    points, text = cues(srt, rate, total)

    def anchor(i):
        if i == "end":
            return total
        if integer(i, "cue", 0) == 0:
            return 0
        if i not in points:
            raise ValueError(f"Unknown cue {i}")
        return points[i][0]

    markers = []
    for chapter in spec.pop("chapters", []):
        at = anchor(chapter["cue"])
        name = chapter["title"].strip()
        if not name or at >= total or (markers and at <= markers[-1]["frame"]):
            raise ValueError("Check chapter order and title")
        markers.append(dict(frame=at, name=name))
    clips, timeline = [], {}
    for index, shot in enumerate(spec.pop("clips")):
        cue = integer(shot.pop("cue"), "cue", 0)
        at = anchor(cue) + integer(shot.pop("offset_frames", 0), "offset_frames")
        if "until_cue" in shot and "duration_frames" in shot:
            raise ValueError("Choose until_cue or duration_frames")
        if "until_cue" in shot:
            end = anchor(shot.pop("until_cue"))
        elif "duration_frames" in shot:
            end = at + integer(shot["duration_frames"], "duration_frames", 1)
        elif cue:
            end = points[cue][1]
        else:
            raise ValueError("Cue 0 needs a duration or end anchor")
        if not 0 <= at < end <= total or "start_frame" in shot:
            raise ValueError(f"Invalid range for clip {index}")
        if not re.fullmatch(r"[VA][1-9]\d*", shot["track"]):
            raise ValueError(f"Invalid track for clip {index}")
        src = (path.parent / Path(shot["source"]).expanduser()).resolve()
        if not src.is_file():
            raise ValueError(f"Missing source for clip {index}")
        integer(shot.get("source_in_frame", 0), "source_in_frame", 0)
        clips.append(dict(shot, source=str(src), start_frame=at, duration_frames=end - at))
        timeline.setdefault(shot["track"], []).append((at, end))
    for track, ranges in timeline.items():
        ranges.sort()
        if any(x[1] > y[0] for x, y in zip(ranges, ranges[1:])):
            raise ValueError(f"Review overlap on {track}")
    if max(end for ranges in timeline.values() for _, end in ranges) != total:
        raise ValueError("The edit does not reach duration_frames")
    return dict(spec, clips=clips), text, markers, total


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("spec", type=Path)
    cli.add_argument("--srt", type=Path, required=True)
    cli.add_argument("--out", type=Path, required=True)
    args = cli.parse_args()
    data, text, markers, total = compile_plan(args.spec.resolve(), args.srt)
    args.out.mkdir()
    for name, value in (("timeline.json", data), ("chapters.json", markers)):
        (args.out / name).write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding="utf-8")
    (args.out / "captions.srt").write_text(text, encoding="utf-8")
    print(json.dumps(dict(clips=len(data["clips"]), chapters=len(markers), frames=total)))


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, KeyError, TypeError, AttributeError, ZeroDivisionError) as exc:
        sys.exit(str(exc))
