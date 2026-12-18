"""Build run_lua arguments from JSON on stdin. No connection to Resolve."""
import json
import math
from pathlib import Path
import sys

FONT = {"font", "style", "style_id"}
NUMERIC = {"write_type", "confirm_numeric", "min", "max"}
FIELDS = {"project", "timeline", "track", "start", "comp", "tool", "input", "filter", "skip",
          "apply", "original", "project_id", "timeline_id", "clip_id", "reg", "duration",
          "expected", "value", "published_text", "caption", "caption_id"} | NUMERIC | FONT | {"expected_style"}
COUNTS = {"start", "track", "comp", "skip", "duration"}
BOOL = {"apply", "published_text", "confirm_numeric"}


def components(v, kind):
    values = [v] if kind == "Number" else v
    if type(values) is not list or len(values) != (1 if kind == "Number" else 2):
        raise ValueError("expected one Number or an [x,y] Point")
    if any(type(x) not in {int, float} or abs(x) > 2**53 - 1 or not math.isfinite(x)
           for x in values):
        raise ValueError("expected finite, exactly representable numeric parameters")
    return values


def unique(pairs):
    if len(pairs) != len(dict(pairs)):
        raise ValueError("duplicate field")
    return dict(pairs)


def build(data):
    if not isinstance(data, dict) or set(data) - FIELDS:
        raise ValueError("unknown field in request")
    required = {"project", "timeline", "track", "start"}
    font = bool(data.keys() & (FONT | {"expected_style"}))
    if font:
        required.update(FONT | {"tool", "input", "original"})
        if data.get("apply") is True:
            required.add("expected_style")
        if (data.keys() & (NUMERIC | {"value", "published_text", "caption", "filter", "comp"})
                or data.get("timeline") == data.get("original")
                or data.get("input") == data.get("style_id")):
            raise ValueError("select a public font and style pair on a distinct work copy")
    if "caption_id" in data and "caption" not in data:
        raise ValueError("caption_id only selects a caption during the read-only probe")
    if "caption" in data:
        if (set(data) - {"caption_id"} != required | {"caption", "original"}
                or data["original"] == data["timeline"]):
            raise ValueError("caption is a read-only probe on a distinct copy, supply original")
        if not isinstance(data["caption"], str) or not data["caption"].strip():
            raise ValueError("supply nonempty caption text")
    if "input" in data or "filter" in data:
        required.add("tool")
    numeric = bool(data.keys() & NUMERIC)
    if numeric:
        required.update(NUMERIC | {"expected", "value", "input", "tool"})
        if (data.get("write_type") not in ("Number", "Point") or
                data.get("confirm_numeric") is not True or "published_text" in data):
            raise ValueError("confirm a Number or Point control explicitly")
    if data.get("apply") is True:
        required.update({"original", "project_id", "timeline_id", "clip_id", "reg",
                         "duration", "tool", "input", "expected"})
        if not font:
            required.add("value")
        if data.get("timeline") == data.get("original"):
            raise ValueError("choose a distinct work copy")
    if not required <= data.keys():
        raise ValueError("missing: " + ", ".join(sorted(required - data.keys())))
    if numeric:
        for lo, hi, new in zip(*(components(data[key], data["write_type"])
                                  for key in ("min", "max", "value"))):
            if not lo <= new <= hi:
                raise ValueError("requested value exceeds the confirmed range")
    params = []
    for k, v in data.items():
        if k in COUNTS:
            if type(v) is not int or v < (0 if k in {"skip", "start"} else 1):
                raise ValueError("invalid frame, count or index")
        elif k in BOOL:
            if type(v) is not bool:
                raise ValueError("expected a JSON boolean")
        elif numeric and k in {"expected", "value", "min", "max"}:
            comps = components(v, data["write_type"])
            literal = ",".join(json.dumps(x, allow_nan=False) for x in comps)
            params.append(k + "=" + ("{" + literal + "}" if len(comps) == 2 else literal))
            continue
        elif (not isinstance(v, str) or (not v and k not in {"expected", "value"})
              or any(ord(c) < 32 and c not in "\n\t\r" for c in v)):
            raise ValueError("invalid text parameter")
        params.append(k + "=" + json.dumps(v, ensure_ascii=False))
    code = Path(__file__).with_name("fusion.lua").read_text(encoding="utf-8").split("\n", 1)[1]
    return {"code": "local q = {" + ",".join(params) + "}\n" + code}


if __name__ == "__main__":
    try:
        request = build(json.loads(sys.stdin.buffer.read().decode("utf-8"), object_pairs_hook=unique))
        print(json.dumps(request, ensure_ascii=True))
    except (ValueError, TypeError) as exc:
        raise SystemExit(str(exc)) from None
