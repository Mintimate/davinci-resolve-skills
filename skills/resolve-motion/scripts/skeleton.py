"""Procedural skeleton player. Draw by local frame, independent of playback order."""
from functools import lru_cache
from math import cos, pi, sin
import re

from PIL import Image, ImageDraw, ImageFont

PAPER = (246, 245, 235)
BASE = (16, 17, 23)
SURFACE = (30, 32, 42)
RAIL = (62, 66, 80)
MUTED = (150, 156, 175)


def smooth(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def blend(a, b, k):
    return tuple(round(x + (y - x) * k) for x, y in zip(a, b))


def configure(a):
    if a.item and (a.style != "outro" or len(a.item) != 3):
        raise ValueError("only outro takes three --item labels in like, coin, save order")
    if a.subtitle is not None and not a.title:
        raise ValueError("--subtitle needs --title")
    a.item = a.item or []
    for text in (a.title, a.subtitle, *a.item):
        if text is not None and (not text.strip() or not text.isprintable()):
            raise ValueError("use short, nonempty single-line text")
    a.title = a.title or ""
    if a.accent is None:
        a.accent = "FF9056"
    if not re.fullmatch(r"#?[a-fA-F0-9]{6}", a.accent):
        raise ValueError("--accent expects six hex digits")
    a.accent = tuple(bytes.fromhex(a.accent.lstrip("#")))
    if a.frames < 2 * a.fps:
        raise ValueError("allow at least two seconds for three beats")
    if a.cue is None:
        a.cue = [round(a.frames * x) for x in (0.38, 0.55, 0.72)]
    if (
        len(a.cue) != 3
        or a.cue[0] < 0.30 * a.frames
        or a.cue[-1] > 0.78 * a.frames
        or min(y - x for x, y in zip(a.cue, a.cue[1:])) < 0.10 * a.frames
    ):
        raise ValueError("use three impact frames at 30-78% of the clip, spaced by at least 10%")
    names = ("base", "middle", "cap") if a.style == "intro" else ("like", "coin", "save")
    a.events = dict(zip(names, a.cue))
    lead = max(1, round(0.05 * a.frames))
    a.review = sorted(
        {
            0,
            a.frames - 1,
            round(0.18 * a.frames),
            round(0.86 * a.frames),
            *(c + d for c in a.cue for d in (-lead, -1, 0, lead)),
        }
    )


def painter(a, family):
    intro = a.style == "intro"
    color = a.accent
    # Supersample small drafts. Bound the working canvas for UHD.
    aa = 2 if max(a.width, a.height) <= 1920 else 1
    width, height = a.width * aa, a.height * aa
    unit = min(width / 1280, height / 720)
    ox, oy = (width - 1280 * unit) / 2, (height - 720 * unit) / 2

    mark = None
    if a.logo:
        with Image.open(a.logo, formats=("PNG",)) as src:
            if getattr(src, "is_animated", False):
                raise ValueError("use a single-frame PNG")
            mark = src.convert("RGBA")
        if mark.getbbox() is None:
            raise ValueError("empty PNG mark")

    @lru_cache(maxsize=96)
    def label(value, pixels, limit):
        for n in range(pixels, round(0.68 * pixels) - 1, -1):
            face = ImageFont.truetype(family, max(1, n))
            bounds = face.getbbox(value)
            if bounds[2] - bounds[0] <= limit and bounds[3] - bounds[1] <= pixels * 1.22:
                return face, bounds
        raise ValueError("shorten --title or --subtitle to fit the player")

    beats = tuple(f / (a.frames - 1) for f in a.cue)
    xs = (129, 393, 657)

    def draw(frame):
        t = frame / (a.frames - 1)

        def step(start, end):
            return smooth((t - start) / (end - start))

        c3 = beats[-1]
        im = Image.new("RGBA", (width, height), (0, 0, 0, 0) if a.transparent else BASE)
        pen = ImageDraw.Draw(im)

        def xy(x, y):
            return (round(ox + unit * x), round(oy + unit * y))

        def px(r):
            return max(1, round(r * unit))

        def box(x, y, w, h, r, fill):
            if min(w, h) > 0:
                pen.rounded_rectangle((xy(x, y), xy(x + w, y + h)), px(r), fill)

        def dot(x, y, r, fill, ry=None):
            if r > 0:
                ry = r if ry is None else ry
                pen.ellipse((xy(x - r, y - ry), xy(x + r, y + ry)), fill)

        def stroke(points, ink, weight=2):
            pen.line([xy(*p) for p in points], ink, px(weight), joint="curve")

        def shape(points, ink):
            pen.polygon([xy(*p) for p in points], ink)

        def bar(x, y, w, h, base=RAIL):
            # A restrained travelling highlight sweeps through the placeholders.
            k = max(0.0, 1 - abs((x + w * 0.5 + 0.4 * y) - (2200 * t - 100)) / 380)
            box(x, y, w, h, h / 2, blend(base, MUTED, k * 0.43))

        def burst(x, y, progress, radius):
            if 0 < progress < 1:
                for i in range(9):
                    angle = i * 2 * pi / 9
                    r = radius * (1 + progress * (0.41 if i % 2 else 0.29))
                    end = r + radius * 0.24 * (1 - progress)
                    stroke(
                        [(x + q * cos(angle), y + q * sin(angle)) for q in (r, end)],
                        PAPER if i % 3 else color,
                        3.5 * (1 - progress),
                    )

        def lettering(value, pos, points, limit, ink):
            face, (left, top, _, bottom) = label(value, px(points), px(limit))
            tx, ty = xy(*pos)
            pen.text((tx - left, ty - (top + bottom) // 2), value, font=face, fill=ink)

        # Everything except supplied artwork and copy is a placeholder.
        zoom = step(0.055, 0.31) if intro else 1 - step(0.01, 0.26)
        if a.transparent:
            zoom *= 0.83
        sx = 80
        sy = 104
        slide = 56 * (1 - step(0.0, 0.22)) if intro else 56 * (1 - step(0.04, 0.26))
        dot(sx, 59, 17, color)
        shape([(sx - 5, 51), (sx + 8, 59), (sx - 5, 67)], BASE)
        bar(111, 52, 226, 13)
        for j in range(3):
            dot(1151 + j * 20, 60, 4, MUTED)
        for i in range(4):
            y = sy + i * 117
            x = 912 + slide * (1 + i * 0.14)
            box(x, y, 130, 92, 12, SURFACE)
            bar(x + 12, y + 69, 68, 7)
            bar(x + 146, y + 11, 131, 12)
            bar(x + 146, y + 34, (86, 112, 73, 99)[i], 10)
            dot(x + 154, y + 69, 8, RAIL)
            bar(x + 171, y + 65, 68, 8)
        bar(912, 581, 193, 12)
        bar(912, 608, 123, 9)
        box(74, 662, 1120, 2, 1, SURFACE)

        y = 607 + 18 * slide / 56
        for i, (x, b) in enumerate(zip(xs, beats)):
            phase = step(b, b + 0.095) if not intro else 0
            k = 1.19 + 0.28 * sin(pi * phase)
            ink = color if t >= b and not intro else MUTED
            box(x - 49, y - 39, 218, 78, 26, blend(SURFACE, color, 0.16 if t >= b and not intro else 0))
            if i == 0:
                box(x - 23 * k, y - 3 * k, 8 * k, 23 * k, 2 * k, ink)
                shape(
                    [
                        (x + u * k, y + v * k)
                        for u, v in [
                            (-11, -4),
                            (-3, -14),
                            (0, -23),
                            (6, -22),
                            (8, -16),
                            (5, -6),
                            (19, -6),
                            (22, -2),
                            (17, 17),
                            (13, 20),
                            (-11, 20),
                        ]
                    ],
                    ink,
                )
            elif i == 1:
                dot(x, y, 21 * k, ink)
                dot(x, y, 17 * k, BASE)
                stroke([(x, y - 11 * k), (x, y + 11 * k)], ink, 4 * k)
                for dy in (-8, 0):
                    stroke([(x - 9 * k, y + dy * k), (x + 9 * k, y + dy * k)], ink, 3 * k)
            else:
                shape(
                    [
                        (x + r * k * sin(j * pi / 5), y - r * k * cos(j * pi / 5))
                        for j, r in enumerate((24, 12) * 5)
                    ],
                    ink,
                )
            burst(x, y, phase, 32)
            if a.item:
                lettering(a.item[i], (x + 47, y), 28, 104, ink)
            else:
                bar(x + 47, y - 8, 82, 16)

        row_y = y
        # Draw the preview over the controls during the push in.
        w = 800 + 480 * zoom
        h = w * 9 / 16
        x, y, z = sx * (1 - zoom), sy * (1 - zoom), w / 800

        def pt(u, v):
            return (x + z * u, y + z * v)

        def path(coords, ink, weight=1):
            stroke([pt(u, v) for u, v in coords], ink, z * weight)

        def plate(coords, ink):
            shape([pt(u, v) for u, v in coords], ink)

        box(x, y, w, h, 19 * (1 - zoom), (25, 28, 39))
        # Etched guides and registration marks inside the player.
        for i in range(12):
            u = 416 + 28 * i
            path([(u - 60, 390), (u + 16, 60)], (36, 40, 53))
        for i in range(9):
            path([(405, 78 + i * 36), (750, 78 + i * 36)], (36, 40, 53))
        for u in (48, 752):
            for v in (48, 402):
                path(
                    [(u + (14 if u < 400 else -14), v), (u, v), (u, v + (14 if v < 200 else -14))],
                    RAIL,
                    1.5,
                )

        reveal = step(0.15, 0.38) if intro else 1
        for value, baseline, points, length, ink in [
            (a.title, 206, 53, 361, PAPER),
            (a.subtitle, 264, 22, 342, MUTED),
        ]:
            u = 58 - 10 * (1 - reveal)
            if value:
                lettering(
                    value,
                    pt(u, baseline + 12 * (1 - reveal)),
                    points * z,
                    length * z,
                    blend((25, 28, 39), ink, reveal),
                )
            else:
                bar(
                    *pt(u, baseline - points * 0.24),
                    z * length * (0.45 + 0.4 * reveal),
                    z * points * 0.48,
                    blend(RAIL, ink, 0.44 * reveal),
                )
        for i in range(14):
            length = 4 + (7 + 7 * sin(i * 1.7 + t * 18)) * (1 - i / 18)
            box(*pt(58 + 7 * i, 143 - length * 0.5), 4 * z, length * z, 2 * z, color)
        path([(58, 307), (385, 307)], RAIL)
        path([(58, 307), (58 + 327 * step(0.12, 0.8), 307)], color, 2)

        # Three bevelled slabs descend independently. A brief counter-rotation
        # on the last impact settles into a readable lockup.
        cx = 590
        settle = step(c3, c3 + 0.14)
        spin = sin(2 * pi * settle) * (1 - settle) if intro else 0
        for i, beat in enumerate(beats):
            k = step(beat - 0.19, beat) if intro else 1
            if k == 0:
                continue
            bounce = sin(pi * step(beat, beat + 0.078)) if intro else 0
            cy = 278 - 39 * i - 108 * (1 - k) + 6 * bounce
            angle = -0.34 * (1 - k) + 0.26 * spin
            side = 111 * (0.83 + 0.17 * k)

            def iso(u, v):
                ax = (u * cos(angle) - v * sin(angle)) * side
                ay = (u * sin(angle) + v * cos(angle)) * side
                return cx + ax, cy + ay * 0.50

            top = [iso(u, v) for u, v in ((-1.24, 0), (0, -1.4), (1.24, 0), (0, 1.4))]
            rim = [(u, v + 15) for u, v in top]
            face = (color, (102, 111, 140), PAPER)[i]

            def shade(f):
                return blend((25, 28, 39), blend(BASE, face, f), k)

            for j in (3, 0):
                plate([top[j - 1], top[j], rim[j], rim[j - 1]], shade(0.54 if j == 3 else 0.81))
            plate(top, shade(1))
            path(top + [top[0]], shade(0.88), 1.3)
            for j in range(4):
                u, v = iso(-0.24 - j * 0.079, 1.4 * (1 - (0.24 + j * 0.079) / 1.24))
                path([(u, v + 5), (u, v + 11)], shade(0.36), 3)
            if i == 2:
                if mark is None:
                    # Aperture cutout and a triangular play symbol.
                    plate(
                        [iso(u, v) for u, v in ((-0.75, 0), (0, -0.85), (0.75, 0), (0, 0.85))], shade(0.12)
                    )
                    plate(
                        [iso(u, v) for u, v in ((-0.18, -0.36), (0.38, 0), (-0.18, 0.36))],
                        blend(shade(0.12), color, k),
                    )
                else:
                    ratio = min(90 * z * unit / mark.width, 67 * z * unit / mark.height)
                    logo = mark.resize(
                        tuple(max(1, round(s * ratio)) for s in mark.size), Image.Resampling.LANCZOS
                    )
                    if k < 1:
                        logo.putalpha(logo.getchannel("A").point(lambda p: round(k * p)))
                    mx, my = xy(*pt(cx, cy))
                    im.alpha_composite(logo, (mx - logo.width // 2, my - logo.height // 2))
        if intro:
            burst(*pt(cx, 206), step(c3, c3 + 0.12), z * 122)

        if zoom < 1:
            progress = (0.12 + 0.72 * step(0, 0.35)) if intro else 0.72 + 0.28 * step(0, 0.88)
            fade = smooth((1 - zoom) * 3)
            for pos, rw, ink in [(26, 748, RAIL), (26, 748 * progress, color)]:
                box(*pt(pos, 429), rw * z, 4 * z, 2 * z, blend((25, 28, 39), ink, fade))
            dot(*pt(26 + 748 * progress, 431), 5 * z, blend((25, 28, 39), PAPER, fade))
        if not intro:
            gestures(row_y, xs, beats, step, dot, stroke, shape)
        if a.transparent:
            opacity = smooth(min(frame, a.frames - 1 - frame) / a.ramp)
            if opacity < 1:
                im.putalpha(im.getchannel("A").point(lambda v: round(v * opacity)))
        if aa > 1:
            im = im.resize((a.width, a.height), Image.Resampling.LANCZOS)
        return im

    return draw


def gestures(y, xs, beats, step, dot, stroke, shape):
    """The coin flips in front of the player and the pointer follows the three beats."""
    fall = step(max(beats[0], beats[1] - 0.14), beats[1])
    if 0 < fall < 1:
        r = 28 * min(1, fall * 6)
        u = xs[1] - 68 * (1 - fall)
        v = y - 123 * (1 - fall * fall)
        radius = r * (0.1 + 0.9 * abs(cos(3 * pi * fall)))
        dot(u + 4, v, radius, (189, 106, 33), r)
        dot(u, v, radius, (255, 199, 77), r)
        dot(u, v, 0.72 * radius, (237, 154, 47), 0.72 * r)
        stroke([(u, v - r * 0.43), (u, v + r * 0.43)], PAPER, 4)
    # Point, press, release, then glide off the controls.
    travel = [step(b - 0.095, b) for b in beats]
    px = xs[0] - 76 * (1 - travel[0]) + sum((v - u) * k for u, v, k in zip(xs, xs[1:], travel[1:]))
    py = y + 8 + 30 * (1 - travel[0]) - 22 * sum(sin(pi * k) for k in travel)
    px += 65 * step(beats[-1] + 0.04, beats[-1] + 0.14)
    scale = step(0.21, 0.29) * (1 - step(beats[-1] + 0.08, beats[-1] + 0.16))
    scale *= 1 - 0.22 * sum(sin(pi * step(b - 0.025, b + 0.025)) for b in beats)
    if scale > 0:
        for s, ink in ((1.2, BASE), (1, PAPER)):
            shape(
                [
                    (px + u * s * scale, py + v * s * scale)
                    for u, v in [(0, 0), (5, 32), (12, 23), (19, 34), (24, 31), (17, 20), (29, 19)]
                ],
                ink,
            )
