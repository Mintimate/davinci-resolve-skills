"""Copy one simple, trusted title setting with a different literal. No Lua or installation."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path

from catalog import candidates, read_setting
from setting import literal_span, mask, published


def variant(source, before, after, keep_scripts=False):
    controls = published(source, mask(source))
    if controls["route"] != "probe_caption":
        raise ValueError("need one published caption, one output and no main image inputs")
    if controls["script_markers"] and not keep_scripts:
        raise ValueError("script markers found, prefer the installed instance or review before copying")
    if not after.strip() or after == before or not after.isprintable():
        raise ValueError("use distinct, single-line printable text")
    pin = controls["captions"][0]
    start, end = literal_span(source, pin)
    if source[start:end] != before:
        raise ValueError("old text mismatch")
    literal = after.replace("\\", "\\\\").replace('"', '\\"')
    return source[:start] + literal + source[end:], pin["candidate_id"]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True, action="append")
    parser.add_argument("--id", required=True)
    parser.add_argument("--sha256", required=True)
    parser.add_argument("--expected", required=True)
    parser.add_argument("--caption", required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--keep-reviewed-scripts", action="store_true")
    args = parser.parse_args()
    roots = [r.expanduser().absolute() for r in args.root]
    hits = [e for e in candidates(roots, Counter()) if e.view()["id"] == args.id]
    if len(hits) != 1 or hits[0].view()["kind"] not in ("title", "unknown", "macro", "fusion"):
        parser.error("select one title setting using the same roots as catalog.py")
    source = read_setting(hits[0])
    if not source or sha256(source.encode("utf-8")).hexdigest() != args.sha256:
        parser.error("unavailable or changed setting, inspect again")
    if args.out.suffix.lower() != ".setting":
        parser.error("choose a new .setting in a private working directory")
    try:
        changed, pin = variant(source, args.expected, args.caption, args.keep_reviewed_scripts)
        data = changed.encode("utf-8")
        with args.out.open("xb") as f:
            f.write(data)
    except (ValueError, OSError) as exc:
        parser.error(str(exc))
    print(json.dumps({"status": "COPY_ONLY", "pin": pin, "sha256": sha256(data).hexdigest()}))


if __name__ == "__main__":
    main()
