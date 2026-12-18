#!/usr/bin/env python3
"""Remap a single time base to SRT, chapters and optional prefix-only FCPXML."""
import argparse
from fractions import Fraction
import json
from pathlib import Path
import re


def require(ok, why):
    if not ok:
        raise ValueError(why)


def integer(n, minimum=0):
    require(type(n) is int and n >= minimum, "expected integer frame >= " + str(minimum))
    return n


def label(s):
    require(isinstance(s, str) and s.strip() and s.isprintable(), "expected single-line title")
    return s.strip()


def stamp(frame, rate):
    ms = round(frame * 1000 / rate)
    sec, ms = divmod(ms, 1000)
    mins, sec = divmod(sec, 60)
    return f"{mins//60:02d}:{mins%60:02d}:{sec:02d},{ms:03d}"


def parse_time(value, rate):
    m = re.fullmatch(r"(\d{2,}):([0-5]\d):([0-5]\d)[,.](\d{3})", value)
    require(m, "invalid SRT time")
    h, mins, sec, ms = map(int, m.groups())
    return round(((h*3600 + mins*60 + sec)*1000 + ms) * rate / 1000)


def read_cues(path, rate, total):
    cues = []
    for block in re.split(r"\n[ \t]*\n+", path.read_text(encoding="utf-8-sig").strip()):
        lines = block.splitlines()
        require(len(lines) >= 3 and lines[0].strip().isdigit(), "expected numbered SRT blocks")
        start, end = (parse_time(s.strip(), rate) for s in lines[1].split("-->"))
        require(0 <= start < end <= total, "empty or out-of-bounds cue " + lines[0])
        require(not cues or cues[-1][1] <= start, "overlapping or unsorted cues")
        cues.append((start, end, "\n".join(lines[2:])))
    return cues


def layout(spec):
    require(isinstance(spec, dict) and set(spec) <= {
        "fps", "source_frames", "intro_frames", "intro_title", "keep", "chapters"
    }, "unknown edit field")
    require(type(spec["fps"]) in (int, str), "supply fps as integer or exact fraction string")
    rate = Fraction(spec["fps"])
    require(0 < rate <= 1000, "invalid SRT frame rate")
    total = integer(spec["source_frames"], 1)
    intro = integer(spec.get("intro_frames", 0))
    require(intro or "intro_title" not in spec, "intro_title requires intro_frames")
    ranges = spec.get("keep", [[0, total]])
    require(isinstance(ranges, list) and ranges, "keep needs at least one range")
    spans = []
    cursor = intro
    for pair in ranges:
        require(isinstance(pair, list) and len(pair) == 2, "each keep range needs [start, end]")
        start, end = pair
        require(integer(start) < integer(end) <= total, "invalid source range")
        spans.append((start, end, cursor))
        cursor += end-start
    return rate, total, spans, cursor


def chapters(spec, total, spans):
    entries = spec.get("chapters", [])
    require(isinstance(entries, list), "chapters must be a list")
    if not entries and "intro_title" not in spec:
        return [], []
    points = []
    for entry in entries:
        require(isinstance(entry, dict) and set(entry) == {"frame", "title"}, "invalid chapter")
        f = integer(entry["frame"])
        require(f < total and (not points or f > points[-1][0]), "invalid chapter order or range")
        points.append((f, label(entry["title"])))
    out = [(0, label(spec["intro_title"]))] if "intro_title" in spec else []
    used = set()
    for a, b, dst in spans:
        for f, title in points:
            if a <= f < b:
                used.add(f)
                out.append((dst + f-a, title))
    require(out and out[0][0] == 0, "supply a chapter at the new start or an intro_title")
    return out, [f for f, _ in points if f not in used]


def chapter_files(points, end, rate):
    meta = [";FFMETADATA1"]
    text = []
    for i, (s, title) in enumerate(points):
        e = points[i+1][0] if i+1 < len(points) else end
        escaped = re.sub(r"([\\;#=])", r"\\\1", title)
        meta.extend(["[CHAPTER]", f"TIMEBASE={rate.denominator}/{rate.numerator}",
                     f"START={s}", f"END={e}", "title="+escaped])
        seconds = int(s / rate)
        text.append(f"{seconds//60:02d}:{seconds%60:02d} {title}")
    return {"chapters.ffmeta": "\n".join(meta)+"\n", "chapters.txt": "\n".join(text)+"\n"}


def unique(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, "duplicate field: " + key)
        result[key] = value
    return result


def run(args):
    spec = json.loads(args.plan.read_text(encoding="utf-8-sig"), object_pairs_hook=unique)
    rate, total, spans, end = layout(spec)
    intro = spans[0][2]
    points, skipped = chapters(spec, total, spans)
    result = dict(fps=str(rate), output_frames=end, intro_frames=intro,
                  spans=[dict(source=[a, b], target=[d, d+b-a]) for a, b, d in spans],
                  chapters=[dict(frame=f, title=t) for f, t in points],
                  removed_chapter_frames=skipped)
    outputs = chapter_files(points, end, rate) if points else {}
    if args.srt:
        cues = read_cues(args.srt, rate, total)
        rows = []
        used, review = set(), set()
        for a, b, d in spans:
            for i, (s, e, content) in enumerate(cues, 1):
                if e <= a or s >= b:
                    continue
                if s < a or e > b:
                    review.add(i)
                used.add(i)
                left = stamp(d + max(s,a)-a, rate)
                right = stamp(d + min(e,b)-a, rate)
                rows.append(f"{len(rows)+1}\n{left} --> {right}\n{content}\n")
        require(rows, "no cues retained")
        result.update(input_cues=len(cues), output_cues=len(rows), removed_cues=len(cues)-len(used),
                      review_split_cues=sorted(review))
        outputs["captions.srt"] = "\n".join(rows)
    if any([args.fcpxml, args.intro, args.timeline]):
        require(all([args.fcpxml, args.intro, args.timeline]) and intro and
                spans == [(0, total, intro)], "FCPXML requires prefix only, --fcpxml, --intro and --timeline")
        from prefix_xml import prepend
        outputs["timeline.fcpxml"] = prepend(
            args.fcpxml, args.intro, label(args.timeline), rate, total, intro, points
        )
    outputs["mapping.json"] = json.dumps(result, ensure_ascii=False, indent=2)+"\n"
    # Validate the entire plan before any writes. Never overwrite an existing directory.
    args.out.mkdir(exist_ok=False)
    for name, data in outputs.items():
        with (args.out/name).open("x", encoding="utf-8", newline="\n") as f:
            f.write(data)
    print(json.dumps(dict(output_frames=end, files=list(outputs), chapter_count=len(points),
                          cue_count=result.get("output_cues"), review_split_cues=result.get("review_split_cues"),
                          removed_chapter_frames=skipped, imported=False)))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan", type=Path)
    parser.add_argument("--out", type=Path, required=True, help="new folder in an existing directory")
    parser.add_argument("--srt", type=Path)
    parser.add_argument("--fcpxml", type=Path)
    parser.add_argument("--intro", type=Path)
    parser.add_argument("--timeline")
    try:
        run(parser.parse_args())
    except (OSError, ValueError, KeyError, ZeroDivisionError, TypeError) as exc:
        parser.error(str(exc))
