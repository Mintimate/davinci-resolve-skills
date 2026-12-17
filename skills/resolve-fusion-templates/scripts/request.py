"""Encode the first line of fusion.lua safely. Reads JSON on stdin. No MCP or file writes."""
import json
from pathlib import Path
import sys

FIELDS = {"project", "timeline", "track", "start", "comp", "tool", "input", "filter", "skip",
          "apply", "original", "project_id", "timeline_id", "clip_id", "reg", "duration",
          "expected", "value", "published_text"}
COUNTS = {"start", "track", "comp", "skip", "duration"}
BOOL = {"apply", "published_text"}


def build(data):
    if not isinstance(data, dict) or set(data) - FIELDS:
        raise ValueError("unknown field in request")
    required = {"project", "timeline", "track", "start"}
    if "input" in data or "filter" in data:
        required.add("tool")
    if data.get("apply") is True:
        required.update({"original", "project_id", "timeline_id", "clip_id", "reg",
                         "duration", "tool", "input", "expected", "value"})
        if data.get("timeline") == data.get("original"):
            raise ValueError("choose a distinct work copy")
    if not required <= data.keys():
        raise ValueError("missing: " + ", ".join(sorted(required - data.keys())))
    params = []
    for k, v in data.items():
        if k in COUNTS:
            if type(v) is not int or v < (0 if k in {"skip", "start"} else 1):
                raise ValueError("invalid frame, count or index")
        elif k in BOOL:
            if type(v) is not bool:
                raise ValueError("expected a JSON boolean")
        elif (not isinstance(v, str) or (not v and k not in {"expected", "value"})
              or any(ord(c) < 32 and c not in "\n\t\r" for c in v)):
            raise ValueError("invalid text parameter")
        params.append(k + "=" + json.dumps(v, ensure_ascii=False))
    code = Path(__file__).with_name("fusion.lua").read_text(encoding="utf-8").split("\n", 1)[1]
    return {"code": "local q = {" + ",".join(params) + "}\n" + code}


if __name__ == "__main__":
    try:
        request = build(json.loads(sys.stdin.buffer.read().decode("utf-8")))
        print(json.dumps(request, ensure_ascii=True))
    except (ValueError, TypeError) as exc:
        raise SystemExit(str(exc)) from None
