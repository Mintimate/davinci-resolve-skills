#!/usr/bin/env python3
"""Generate run_lua parameters. Read-only by default. Never contacts Resolve."""
import argparse
import json
import math
from pathlib import Path


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("kind", choices=("title", "generator", "transition", "effect"))
    cli.add_argument("--project", required=True)
    cli.add_argument("--timeline", required=True)
    cli.add_argument("--track", type=int, default=1)
    cli.add_argument("--frame", type=int, help="Relative start of item, or cut position")
    cli.add_argument("--frames", type=int, help="Center-aligned transition length")
    cli.add_argument("--name", help="Exact name checked in the local Effects Library")
    cli.add_argument("--insert-into-empty", action="store_true")
    cli.add_argument("--timeline-id", help="From the previous probe")
    cli.add_argument("--project-id", help="From the previous probe")
    cli.add_argument("--fps", type=float, help="Actual scratch rate as a decimal")
    args = cli.parse_args()
    if args.kind in ("transition", "effect") and (args.frame is None or args.frame < 0):
        cli.error("specify the observed nonnegative relative --frame")
    if args.kind == "transition" and (not args.frames or args.frames < 2):
        cli.error("specify --frames for a centered transition")
    if args.track < 1 or (args.fps is not None and (not math.isfinite(args.fps) or args.fps <= 0)):
        cli.error("invalid track or rate")
    if args.kind in ("transition", "effect") and args.name is not None:
        cli.error("this probe is read-only and cannot select or apply a named transition or effect")
    if args.insert_into_empty:
        if args.kind not in ("title", "generator") or not all(
                (args.name, args.project_id, args.timeline_id, args.fps)):
            cli.error("insertion requires a title or generator, name, project ID, timeline ID and rate")
        if args.track != 1 or args.frame is not None or args.frames is not None:
            cli.error("only the beginning of empty V1 is supported")
    params = []
    for key, value in vars(args).items():
        if value is None:
            continue
        if isinstance(value, str) and (not value.strip() or any(ord(c)<32 for c in value)):
            cli.error("invalid text")
        params.append(key+"="+json.dumps(value, ensure_ascii=False))
    script = Path(__file__).with_name("probe.lua").read_text(encoding="utf-8")
    print(json.dumps({"code": "local q={" + ",".join(params) + "}\n" + script}))

if __name__ == "__main__":
    main()
