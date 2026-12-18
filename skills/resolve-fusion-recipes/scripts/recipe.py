#!/usr/bin/env python3
"""Plan one Fusion input in local frames. No file, network or Resolve writes."""
from fractions import Fraction
import json
import math
import sys


def require(ok, message):
    if not ok:
        raise ValueError(message)


def unique(fields):
    result = {}
    for key, value in fields:
        require(key not in result, f"duplicate field: {key}")
        result[key] = value
    return result


def number(value):
    require(type(value) in (int, float) and math.isfinite(value), "expected a finite number")
    return value


def pair(value):
    require(isinstance(value, list) and len(value) == 2, "expected a pair")
    return [number(item) for item in value]


def plan(q):
    require(isinstance(q, dict), "expected a JSON object")
    specific = {"pop": {"reg", "size"}, "write_on": {"reg", "write_start"}, "slide": {"from", "to"},
                "scalar": {"from", "to", "limits"}}
    name = q.get("recipe")
    require(isinstance(name, str) and name in specific, "unknown recipe")
    shared = {"recipe", "kind", "track", "index", "start", "duration", "fps", "timeline_frames",
              "tool", "input", "type", "driver", "existing_keys", "comps", "enter", "exit", "easing"}
    require(set(q) <= shared | specific[name], "unexpected field")
    require(q.get("kind") in ("title", "composition"), "unsupported clip kind")
    require(q.get("driver") == "static" and type(q.get("existing_keys")) is int
            and q["existing_keys"] == 0, "confirm a static, unkeyed input")
    require(type(q.get("comps")) is int and q["comps"] == 1, "confirm a single composition")
    for field in ("tool", "input"):
        text = q.get(field)
        require(isinstance(text, str) and text.strip() and text.isprintable(), f"invalid {field}")
    rate = Fraction(str(q.get("fps")))
    require(rate > 0, "expected positive fps")
    if name == "pop":
        q = {"enter": max(3, round(rate / 2)), "exit": max(2, round(rate / 3)), **q}
    for field in ("track", "index", "start", "duration", "timeline_frames", "enter", "exit"):
        v = q.get(field, 0 if field == "exit" else None)
        minimum = 0 if field in ("index", "start", "exit") else 1
        require(type(v) is int and v >= minimum, f"invalid {field}")
    start, last = q["start"], q["duration"] - 1
    enter, leave = q["enter"], q.get("exit", 0)
    require(start + last < q["timeline_frames"], "clip exceeds timeline")
    require(enter <= last and (not leave or enter + leave < last), "not enough frames")
    ease = q.get("easing", "linear" if name == "write_on" else "ease_in_out")
    require(ease in ("linear", "ease_in_out"), "invalid easing")
    if name == "pop":
        require(q.get("reg") == "TextPlus" and q["input"] == "Size" and q.get("type") == "Number",
                "pop requires TextPlus.Size (Number)")
        lo, hi = 0, number(q.get("size"))
        require(0 < hi <= 1 and enter >= 3, "check original Size and allow time to settle")
    elif name == "write_on":
        require(q.get("reg") == "TextPlus" and q["input"] == "End" and q.get("type") == "Number",
                "write_on requires TextPlus.End (Number)")
        require(number(q.get("write_start")) == 0, "confirm Write On Start = 0")
        lo, hi = 0, 1
    elif name == "slide":
        require(q.get("type") == "Point", "slide requires a Point input")
        lo, hi = pair(q.get("from")), pair(q.get("to"))
        require(all(0 <= n <= 1 for n in lo + hi), "normalized points must be in [0, 1]")
    else:
        require(q.get("type") == "Number", "scalar requires a Number input")
        a, b = pair(q.get("limits"))
        lo, hi = number(q.get("from")), number(q.get("to"))
        require(a < b and a <= lo <= b and a <= hi <= b, "out of range for this input")
    require(lo != hi, "identical endpoints")
    local = [(0, lo), (enter, hi)]
    if name == "pop":
        local.insert(1, (round(enter * 2 / 3), hi * 1.1))
    if leave:
        local.extend([(last-leave, hi), (last, lo)])
    key = "point" if name == "slide" else "value"
    keys = [{"seconds": float(frame / rate), key: value} for frame, value in local]
    frames = {0, enter // 2, enter, (enter + last - leave) // 2, last}
    if leave:
        frames.update({last-leave, last-leave//2})
    frames.update(frame for frame, _ in local)
    samples = {start + frame for frame in frames}
    samples.update({start-1, start+last+1})
    positions = [{"frame": f} for f in sorted(samples) if 0 <= f < q["timeline_frames"]]
    return {
        "check": {"range": [start, start+last+1], "local_key_frames": [f for f, _ in local]},
        "keyframe_fusion": {"track": q["track"], "index": q["index"], "fusion_tool": q["tool"],
                            "input": q["input"], "easing": ease, "keys": keys},
        "timeline_frames": {"layout": "grid", "positions": positions, "width": 480},
    }


if __name__ == "__main__":
    try:
        data = json.loads(sys.stdin.buffer.read().decode("utf-8"), object_pairs_hook=unique)
        print(json.dumps(plan(data), allow_nan=False))
    except (ValueError, TypeError, OverflowError, ZeroDivisionError) as e:
        sys.exit(f"Cannot prepare recipe: {e}")
