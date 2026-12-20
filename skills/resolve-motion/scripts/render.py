#!/usr/bin/env python3
"""Draw frame-accurate Resolve animations. No network or live edits."""
import argparse
from fractions import Fraction
from functools import lru_cache
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

try:
    from PIL import Image, ImageDraw, ImageFont
except ModuleNotFoundError:
    sys.exit("render needs Pillow 10+ in this Python environment")

INK = (9, 23, 39)
PANEL = (17, 41, 62)
WHITE = (242, 248, 255)
MINT = (105, 242, 205)
LINE = (47, 86, 113)


def ease(t):
    x = max(0., min(1., t))
    return x * x * (3 - 2 * x)


def mix(a, b, t):
    return tuple(round(x + t * (y - x)) for x, y in zip(a, b))


def rate(value):
    try:
        return Fraction(value)
    except (ValueError, ZeroDivisionError) as exc:
        raise argparse.ArgumentTypeError("invalid frame rate") from exc


def chapter_options(p, a):
    if not a.mapping or a.title or a.subtitle or a.cue or a.start not in (None, 0):
        p.error("chapters needs --mapping, no title/subtitle/cue and placement at zero")
    data = json.loads(a.mapping.read_text(encoding="utf-8-sig"))
    if not isinstance(data, dict) or not isinstance(data.get("fps"), str):
        p.error("expected mapping.json with exact fps")
    actual = rate(data["fps"])
    frames = data.get("output_frames")
    if type(frames) is not int or a.frames not in (None, frames) or a.fps not in (None, actual):
        p.error("frames or fps disagree with mapping")
    a.fps, a.frames = actual, frames
    entries = data.get("chapters")
    if not isinstance(entries, list) or not entries or not all(isinstance(e, dict) for e in entries):
        p.error("expected a nonempty chapter list")
    starts = [e.get("frame") for e in entries]
    if (any(type(s) is not int for s in starts) or starts[0] != 0 or starts[-1] >= frames
            or any(s >= e for s, e in zip(starts, starts[1:]))):
        p.error("expected ordered chapter frames starting at zero")
    labels = a.item or [e.get("title") for e in entries]
    if len(labels) != len(entries) or labels[0] == "-" or not all(isinstance(s, str) for s in labels):
        p.error("use one label per chapter, first must be visible")
    a.cue = [s for s, label in zip(starts, labels) if label != "-"]
    a.item = [label for label in labels if label != "-"]
    a.title = ""


def options():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("output", type=Path, help="new .mov file in an existing directory")
    p.add_argument("--style", choices=["lower", "card", "flow", "chapters", "intro", "outro"], default="card")
    p.add_argument("--accent", help="intro/outro accent color, six hex digits")
    p.add_argument("--logo", type=Path, help="intro/outro local PNG mark")
    p.add_argument("--transparent", action="store_true", help="intro/outro overlay for a separate background")
    p.add_argument("--mapping", type=Path, help="frame mapping from resolve-captions, chapters only")
    p.add_argument("--title")
    p.add_argument("--subtitle", help="second line for lower, intro or outro")
    p.add_argument("--item", action="append", help="repeat per row, node or outro button")
    p.add_argument("--cue", action="append", type=int, help="local reveal or impact frame, repeat per event")
    p.add_argument("--font", help="font file with all required glyphs")
    p.add_argument("--size", default="1280x720")
    p.add_argument("--fps", type=rate)
    p.add_argument("--frames", type=int)
    p.add_argument("--codec", choices=["qtrle", "prores"], default="qtrle")
    p.add_argument("--start", type=int, help="placement offset in timeline frames")
    p.add_argument("--track", type=int, help="target video track, V1 = 1")
    p.add_argument("--timeline", help="name of the verified working timeline")
    p.add_argument("--public-summary", action="store_true",
                   help="omit paths, placement requests and timeline identifiers from the JSON report")
    a = p.parse_args()
    a.output = a.output.expanduser().absolute()
    if a.output.suffix.lower() != ".mov" or not a.output.parent.is_dir():
        p.error("choose a .mov file in an existing directory")
    if a.output.exists() or a.output.is_symlink():
        p.error("output already exists, choose a new filename")
    try:
        a.width, a.height = map(int, a.size.lower().split("x"))
    except ValueError:
        p.error("use --size WIDTHxHEIGHT")
    if min(a.width, a.height) < 180 or a.width % 2 or a.height % 2:
        p.error("use even dimensions with both sides at least 180 pixels")
    a.bookend = a.style in ("intro", "outro")
    if not a.bookend and (a.logo or a.accent is not None or a.transparent):
        p.error("--logo, --accent and --transparent are for intro/outro only")
    if a.style == "chapters":
        chapter_options(p, a)
    elif a.mapping:
        p.error("--mapping is for chapters only")
    if a.fps is None:
        a.fps = Fraction(30)
    if a.frames is None:
        a.frames = round(5 * a.fps) if a.bookend else 150
    if a.frames < 20 or a.fps <= 0:
        p.error("need at least 20 frames and a positive frame rate")
    if (a.start is None) != (a.track is None):
        p.error("supply --start and --track together")
    if a.timeline is not None and (not a.timeline.strip() or a.start is None):
        p.error("--timeline needs a nonempty name plus --start and --track")
    if a.start is not None and (a.start < 0 or a.track < 1):
        p.error("need a nonnegative start and a positive video track")
    a.ramp = min(max(3, round(.4 * float(a.fps))), a.frames // 5)
    if a.bookend:
        import skeleton
        skeleton.configure(a)
        return a
    if a.style == "chapters":
        if any(not s.strip() or not s.isprintable() for s in a.item):
            p.error("expected short single-line labels")
        return a
    a.title = a.title or {"card": "Migration", "flow": "Data flow", "lower": "Speaker"}[a.style]
    if a.style == "lower":
        if a.item or a.cue:
            p.error("lower uses --title and --subtitle only")
        a.item = []
        a.subtitle = a.subtitle or "Session host"
    else:
        if a.subtitle is not None:
            p.error("use --item for card or flow")
        a.item = a.item or (["Source", "Process", "Result"] if a.style == "flow"
                            else ["Export a snapshot", "Check the record count"])
        if not 2 <= len(a.item) <= 3:
            p.error("use two or three items")
    texts = [a.title, *a.item] + ([a.subtitle] if a.subtitle else [])
    if any(not s.strip() or not s.isprintable() for s in texts):
        p.error("use non-empty, single-line text")
    if a.cue is None:
        a.cue = [round(a.frames * (.13 + .16 * i)) for i in range(len(a.item))]
    if len(a.cue) != len(a.item) or any(x >= y for x, y in zip(a.cue, a.cue[1:])):
        p.error("use one strictly increasing --cue frame per item")
    if any(c < 1 or c + 2 * a.ramp >= a.frames - 1 for c in a.cue):
        p.error("cue too early or late for reveal and exit")
    return a


def choose_font(a):
    chars = set(a.title + (a.subtitle or "") + "".join(a.item))
    if a.style == "chapters":
        chars.update("0123456789:")
    names = [a.font] if a.font else [
        "DejaVuSans.ttf", "Arial.ttf", "LiberationSans-Regular.ttf", "Verdana.ttf"]
    for name in names:
        try:
            face = ImageFont.truetype(name, 40)
        except OSError:
            continue
        missing = bytes(face.getmask(chr(0x10FFFF)))
        if all(c.isspace() or (face.getbbox(c) and bytes(face.getmask(c)) != missing)
               for c in chars):
            return name
    raise ValueError("supply --font with a readable font covering all text")


def painter(a):
    """Compose using a 1280 x 720 design area and a bottom-safe lower third."""
    if a.bookend:
        import skeleton
        return skeleton.painter(a, choose_font(a) if a.title or a.item else None)
    family = choose_font(a)
    scale = min(a.width / 1280, a.height / 720)
    left = (a.width - 1280 * scale) / 2
    top = (a.height - 720 * scale) / 2 if a.style != "lower" else a.height * .73 - 526 * scale

    def size(n):
        return max(1, round(n * scale))

    def xy(x, y):
        return round(left + x * scale), round(top + y * scale)

    @lru_cache(maxsize=128)
    def fit(value, points, limit):
        for pixels in range(size(points), size(points * .7) - 1, -1):
            face = ImageFont.truetype(family, pixels)
            x0, y0, x1, y1 = face.getbbox(value)
            if x1 - x0 <= size(limit) and y1 - y0 <= size(points * 1.2):
                return face, (x0, y0, x1, y1)
        raise ValueError("text too long, shorten the title or item")

    def draw(frame):
        im = Image.new("RGBA", (a.width, a.height))
        opacity = ease(min(frame, a.frames - 1 - frame) / a.ramp)
        if not opacity:
            return im
        pen = ImageDraw.Draw(im)

        def box(x, y, w, h, r, color, border=None):
            pen.rounded_rectangle([xy(x, y), xy(x + w, y + h)], radius=size(r),
                                  fill=color, outline=border, width=size(2))

        def text(value, x, y, points, limit, fg, bg, alpha=1., center=False):
            face, (x0, y0, x1, y1) = fit(value, points, limit)
            tx, ty = xy(x, y)
            tx -= (x0 + x1) // 2 if center else x0
            pen.text((tx, ty - (y0 + y1) // 2), value, fill=mix(bg, fg, alpha), font=face)

        def intro(start):
            return ease((frame - start) / a.ramp)

        if a.style == "chapters":
            # Render the strip in a full-frame alpha canvas, avoiding the
            # importer-dependent transform of a narrow standalone movie.
            bottom = a.height - size(60)
            for start, end, value in zip(a.cue, a.cue[1:]+[a.frames], a.item):
                l, r = (round(a.width * f / a.frames) for f in (start, end))
                if r-l < size(36):
                    raise ValueError("chapter too narrow; group it with the preceding label using --item -")
                bg = (92, 66, 200) if start <= frame < end else INK
                pen.rectangle((l, bottom, r-1, a.height-1), fill=bg)
                if l:
                    pen.line((l, bottom, l, a.height-1), LINE, width=size(1))
                seconds = int(start / a.fps)
                for txt, pos, height in [(value, 24, 20), (f"{seconds//60:02d}:{seconds%60:02d}", 46, 14)]:
                    face, (x0,y0,x1,y1) = fit(txt, height, (r-l)/scale-8)
                    pen.text(((l+r-x0-x1)//2, bottom+size(pos)-(y0+y1)//2), txt, font=face, fill=WHITE)
            pen.rectangle((0, bottom, round(a.width*(frame+1)/a.frames), bottom+size(3)), fill=MINT)
        elif a.style == "lower":
            x = 72 - 48 * (1 - opacity)
            box(x, 463, 570, 126, 17, PANEL, LINE)
            box(x, 477, 6, 98, 3, MINT)
            for i, value in enumerate((a.title, a.subtitle)):
                k = intro(i * .6 * a.ramp)
                text(value, x + 30 + (1 - k) * 17, 504 + i * 49, (39, 26)[i],
                     500, (WHITE, MINT)[i], PANEL, k)
        else:
            pen.rectangle((0, 0, a.width, a.height), fill=INK)
            k = intro(0)
            box(80, 105, 84 * k, 6, 2, MINT)
            text(a.title, 80, 187 + 26 * (1 - k), 61, 1110, WHITE, INK, k)
            count = len(a.item)
            spacing = 1120 / count
            for i, (value, cue) in enumerate(zip(a.item, a.cue)):
                k = intro(cue)
                if not k:
                    continue
                hi = k * (1 - intro(a.cue[i + 1]) if i + 1 < count else 1)
                panel = mix(INK, mix(PANEL, (17, 65, 77), hi), k)
                outline = mix(INK, mix(LINE, MINT, hi), k)
                rise = 24 * (1 - k)
                if a.style == "card":
                    y = 276 + 120 * i + rise
                    box(80, y, 1120, 98, 18, panel, outline)
                    text(f"{i+1:02d}", 122, y + 49, 34, 80, MINT, panel, k)
                    text(value, 220, y + 49, 38, 925, WHITE, panel, k)
                else:
                    x = 80 + i * spacing
                    mid = x + spacing * .5
                    y = 404 + rise
                    box(x + 35, y - 96, spacing - 70, 192, 26, panel, outline)
                    text(f"{i+1:02d}", mid, y - 40, 27, 75, MINT, panel, k, True)
                    text(value, mid, y + 25, 36, spacing - 108, WHITE, panel, k, True)
                    if i:
                        tip = x - 34 + 68 * k
                        pen.line([xy(x - 34, 404), xy(tip, 404)], MINT, width=size(3))
                        if k > .6:
                            pen.line([xy(tip - 10, 394), xy(tip, 404), xy(tip - 10, 414)],
                                     MINT, width=size(3))
        if opacity < 1:
            im.putalpha(im.getchannel("A").point(lambda v: round(v * opacity)))
        return im
    return draw


def verify(path, a):
    raw = subprocess.check_output([
        "ffprobe", "-v", "error", "-show_streams", "-of", "json", str(path)])
    streams = json.loads(raw)["streams"]
    v = streams[0]
    if (len(streams) != 1 or v["codec_type"] != "video" or
            (v["width"], v["height"]) != (a.width, a.height) or
            Fraction(v["avg_frame_rate"]) != a.fps or int(v.get("nb_frames", -1)) != a.frames):
        raise ValueError("unexpected streams, dimensions, rate or frame count")
    # Decode the actual output, including alpha. Check the whole temporal span.
    mask = subprocess.check_output([
        "ffmpeg", "-v", "error", "-xerror", "-nostdin", "-i", str(path), "-an",
        "-vf", "alphaextract,scale=64:36:flags=area,format=gray", "-f", "rawvideo", "-"])
    step = 64 * 36
    if a.bookend and not a.transparent:
        if len(mask) != a.frames * step or min(mask) < 250:
            raise ValueError("expected an opaque full-frame animation")
    elif (len(mask) != a.frames * step or max(mask[:step]) > 3 or max(mask[-step:]) > 3
          or min(max(mask[n*step:(n+1)*step]) for n in range(a.ramp, a.frames-a.ramp)) < 200):
        raise ValueError("invalid alpha or frame count")
    return v["pix_fmt"]


def main():
    a = options()
    render = painter(a)
    codec = (["-c:v", "qtrle", "-pix_fmt", "argb"] if a.codec == "qtrle" else [
        "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuva444p10le",
        "-c:v", "prores_ks", "-profile:v", "4", "-alpha_bits", "16",
        "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709"])
    with tempfile.TemporaryDirectory(dir=a.output.parent) as directory:
        movie = Path(directory) / "motion.mov"
        cmd = ["ffmpeg", "-nostdin", "-v", "error", "-n", "-f", "rawvideo",
               "-pixel_format", "rgba", "-video_size", f"{a.width}x{a.height}",
               "-framerate", str(a.fps), "-i", "-", "-an", *codec,
               "-video_track_timescale", str(a.fps.numerator), str(movie)]
        with subprocess.Popen(cmd, stdin=subprocess.PIPE) as proc:
            for index in range(a.frames):
                proc.stdin.write(render(index).tobytes())
        if proc.returncode:
            raise ValueError("encoder failed")
        fmt = verify(movie, a)
        with movie.open("rb") as src, a.output.open("xb") as dst:
            shutil.copyfileobj(src, dst)

    summary = {"output": str(a.output), "size": [a.width, a.height], "fps": str(a.fps),
               "frames": a.frames, "pixel_format": fmt, "alpha": "straight"}
    if a.bookend:
        summary.update(style=a.style, background="transparent" if a.transparent else "opaque",
                       events=a.events, review_frames=a.review)
    if a.public_summary:
        del summary["output"]
    elif a.start is not None:
        n, fps = a.frames, a.fps
        summary["append_clips"] = {"clips": [{
            "media": "video", "source": str(a.output), "track": a.track, "in_seconds": 0,
            "duration_seconds": float(n / fps), "record_seconds": float(a.start / fps)}]}
        if a.timeline is not None:
            summary["append_clips"]["timeline"] = a.timeline
        else:
            summary["warning"] = "Confirm the current timeline is the working copy before placement."
        marks = {0, a.ramp // 2, n // 2, n - 1 - a.ramp // 2, n - 1, n}
        if a.start > 0:
            marks.add(-1)
        summary["check_bounds"] = (
            "Adjacent frames are review points only. Drop positions at or beyond "
            "the timeline length before calling timeline_frames.")
        if a.bookend:
            marks.update(a.review)
        elif a.style == "chapters":
            marks.update(f for c in a.cue for f in (c-1, c, c+1) if 0 <= f < n)
        else:
            marks.update(c + a.ramp for c in a.cue)
        summary["timeline_frames"] = {"positions": [{"frame": a.start + i} for i in sorted(marks)],
                                      "width": 384, "layout": "grid"}
    print(json.dumps(summary, ensure_ascii=False))


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, argparse.ArgumentTypeError, subprocess.CalledProcessError) as exc:
        sys.exit(f"render failed: {exc}")
