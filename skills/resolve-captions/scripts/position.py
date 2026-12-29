#!/usr/bin/env python3
"""Normalize SRT and produce a bottom-aligned ASS track above a chapter bar."""
import argparse
from fractions import Fraction
import json
from pathlib import Path
import re
import sys

from retime import read_cues, stamp


def ass_time(frame, rate):
    ticks = round(frame * 100 / rate)
    s, cs = divmod(ticks, 100)
    return f"{s//3600}:{s//60%60:02}:{s%60:02}.{cs:02}"


def literal(text):
    # Keep literal paths such as backslash-n from becoming ASS control sequences.
    safe = re.sub(r"\\(?=[Nnh])", lambda m: m[0] + "\u2060", text)
    return safe.replace("{", r"\{").replace("}", r"\}").replace("\n", r"\N")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("source", type=Path)
    p.add_argument("--out", type=Path, required=True, help="New folder")
    p.add_argument("--fps", type=Fraction, required=True)
    p.add_argument("--frames", type=int, required=True)
    p.add_argument("--size", required=True)
    p.add_argument("--bar", type=int, required=True, help="Reserved pixels from bottom")
    p.add_argument("--gap", type=int, default=12)
    p.add_argument("--font", required=True)
    p.add_argument("--font-size", type=int, required=True)
    a = p.parse_args()
    w, h = map(int, a.size.lower().split("x"))
    if not 0 < a.fps <= 120 or min(w, h, a.font_size, a.frames) <= 0 or min(a.bar, a.gap) < 0:
        p.error("Invalid size, time base or margin")
    if not a.font.strip() or not a.font.isprintable() or "," in a.font:
        p.error("Supply a font family name")
    outline = max(1, round(a.font_size/18))
    margin = a.bar + a.gap + outline
    if margin + 2*a.font_size > h:
        p.error("Insufficient space for two lines")
    cues = read_cues(a.source, a.fps, a.frames)
    header = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {w}
PlayResY: {h}
ScaledBorderAndShadow: yes
WrapStyle: 0

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Talk,{a.font},{a.font_size},&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,{outline},0,2,{w//20},{w//20},{margin},1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text"""
    ass, srt, long = [header], [], []
    for i, (first, end, text) in enumerate(cues, 1):
        start, stop = ass_time(first, a.fps), ass_time(end, a.fps)
        if start == stop:
            raise ValueError(f"Cue {i} is shorter than ASS precision")
        if text.count("\n") > 1:
            long.append(i)
        ass.append(f"Dialogue: 0,{start},{stop},Talk,,0,0,0,,{literal(text)}")
        srt.append(f"{i}\n{stamp(first,a.fps)} --> {stamp(end,a.fps)}\n{text}\n")
    a.out.mkdir()
    for extension, lines in ((".srt",srt), (".ass",ass)):
        (a.out / (a.source.stem + extension)).write_text("\n".join(lines)+"\n", encoding="utf-8")
    print(json.dumps(dict(cues=len(cues), margin_v=margin, over_two_lines=len(long), examples=long[:5])))


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, ZeroDivisionError) as exc:
        sys.exit(str(exc))
