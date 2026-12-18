"""Generate guarded Resolve Pilot run_lua arguments for a single upper-track placement."""
import json
from pathlib import Path
import sys

BASE = {"project", "timeline", "original", "source", "track", "start"}
IDS = {"project_id", "timeline_id", "source_id", "source_clip", "pool_id", "duration", "origin", "fps", "name"}


def unique(pairs):
    if len(pairs) != len(dict(pairs)):
        raise ValueError("duplicate field")
    return dict(pairs)


def build(data):
    if not isinstance(data, dict) or set(data) not in (
            BASE, BASE | IDS, BASE | IDS | {"apply", "nested_id"}):
        raise ValueError("use the six placement fields, or the exact returned request")
    fields = []
    for key, v in data.items():
        if key in ("track", "start", "duration", "origin"):
            if type(v) is not int or not {"track": 2, "duration": 1}.get(key, 0) <= v < 2**53:
                raise ValueError("use integer relative frames and a track above V1")
        elif key == "apply":
            if v is not True:
                raise ValueError("use the exact request")
        elif not isinstance(v, str) or not v.strip() or not v.isprintable():
            raise ValueError("expected a nonempty string")
        fields.append(key + "=" + json.dumps(v, ensure_ascii=False))
    if len({data["timeline"], data["source"], data["original"]}) != 3:
        raise ValueError("source, work copy and original must be distinct")
    body = Path(__file__).with_name("native.lua").read_text(encoding="utf-8")
    return {"code": "local q={" + ",".join(fields) + "}\n" + body}


if __name__ == "__main__":
    try:
        print(json.dumps(build(json.load(sys.stdin, object_pairs_hook=unique))))
    except (ValueError, TypeError) as exc:
        sys.exit(str(exc))
