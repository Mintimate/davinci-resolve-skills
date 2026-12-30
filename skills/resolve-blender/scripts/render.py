"""Render a saved Blender shot locally and prepare a silent Resolve intermediate."""

import argparse
import json
import math
import os
import shutil
import subprocess
import sys
import tempfile
from fractions import Fraction
from pathlib import Path

from frame_store import exclusive, missing, publish, read_state, summary


def blender_binary(value):
    specified = value or os.environ.get("BLENDER_BIN")
    if specified:
        return str(Path(specified).expanduser()) if os.sep in specified else specified
    binary = shutil.which("blender")
    if not binary and sys.platform == "darwin":
        binary = "/Applications/Blender.app/Contents/MacOS/Blender"
    if not binary or not Path(binary).is_file():
        raise ValueError("Set BLENDER_BIN or pass --blender with the Blender executable")
    return binary


def invoke(args):
    opts = vars(args).copy()
    project = Path(opts.pop("project")).expanduser().absolute()
    if project.suffix.lower() != ".blend":
        raise ValueError("Expected a .blend file")
    if args.command == "demo":
        if os.path.lexists(project):
            raise FileExistsError("Use a new demo filename")
        opts["project"] = str(project)
    elif not project.is_file():
        raise ValueError("Missing Blender project")
    if opts.get("folder"):
        opts["folder"] = str(Path(opts["folder"]).expanduser().absolute())
    cmd = [
        blender_binary(opts.pop("blender")),
        "--background",
        "--factory-startup",
        "--disable-autoexec",
        "--offline-mode",
    ]
    if args.command != "demo":
        cmd.append(str(project))
    cmd.extend(
        [
            "--threads",
            str(opts.pop("threads")),
            "--python-exit-code",
            "1",
            "--python",
            str(Path(__file__).resolve().with_name("blender_job.py")),
            "--",
        ]
    )
    with tempfile.TemporaryDirectory() as td:
        request, response = (Path(td) / f"{n}.json" for n in ("request", "result"))
        request.write_text(json.dumps(opts), encoding="utf-8")
        with Path(args.log).expanduser().open("xb") if args.log else tempfile.TemporaryFile() as log:
            p = subprocess.run(
                [*cmd, str(request), str(response)],
                stdin=subprocess.DEVNULL,
                stdout=log,
                stderr=subprocess.STDOUT,
                check=False,
            )
            if p.returncode or not response.is_file():
                reason = "No result. See the requested Blender log."
                if not args.log:
                    reason = "No result. Use --log with a new file for Blender diagnostics."
                    log.seek(max(0, log.tell() - 8192))
                    lines = log.read().decode(errors="replace").splitlines()
                    reason = next(
                        (
                            s[:320]
                            for s in reversed(lines)
                            if "Error:" in s and not s.startswith("Error: script")
                        ),
                        reason,
                    )
                raise ValueError(f"Blender exited with {p.returncode}. {reason}")
        return json.loads(response.read_text(encoding="utf-8"))


def validate_movie(path, job):
    meta = json.loads(
        subprocess.check_output(["ffprobe", "-v", "error", "-show_streams", "-of", "json", str(path)])
    )
    streams = meta["streams"]
    count = job["last"] - job["first"] + 1
    v = streams[0]
    if (
        len(streams) != 1
        or v.get("codec_name") != "prores"
        or v.get("profile") != ("4444" if job["alpha"] else "HQ")
        or [v["width"], v["height"]] != job["size"]
        or Fraction(v["avg_frame_rate"]) != Fraction(job["fps"])
        or int(v.get("nb_frames", -1)) != count
    ):
        raise ValueError("Unexpected stream layout, ProRes profile, raster, rate or frame count")
    cmd = ["ffmpeg", "-nostdin", "-v", "error", "-xerror", "-i", str(path), "-map", "0:v:0"]
    result = {"profile": v["profile"], "pixel_format": v["pix_fmt"]}
    if job["alpha"]:
        mask = subprocess.check_output(
            cmd
            + [
                "-vf",
                "alphaextract,scale=64:36:flags=area,format=gray",
                "-fps_mode",
                "passthrough",
                "-f",
                "rawvideo",
                "-",
            ]
        )
        if len(mask) != count * 64 * 36 or min(mask) == 255 or max(mask) == 0:
            raise ValueError("Expected visible content and transparency in the decoded alpha channel")
        result["alpha_range"] = [min(mask), max(mask)]
    else:
        subprocess.run(cmd + ["-f", "null", "-"], check=True)
    return result


def pack(args):
    folder = Path(args.folder).expanduser().absolute()
    output = Path(args.movie).expanduser().absolute()
    if output.suffix.lower() != ".mov" or os.path.lexists(output):
        raise ValueError("Choose a new .mov file")
    with exclusive(folder):
        state = read_state(folder)
        job = state["job"]
        if job["preview"]:
            raise ValueError("Preview frames cannot be packed as a complete shot")
        bad = missing(folder, state, deep=True)
        if bad:
            raise ValueError(f"Resume before packing. Missing or damaged scene frames: {bad[:6]}")
        count = job["last"] - job["first"] + 1
        rate = Fraction(job["fps"])
        alpha = job["alpha"]
        fmt = "yuva444p10le" if alpha else "yuv422p10le"
        with tempfile.TemporaryDirectory(dir=output.parent) as td:
            temp = Path(td) / "shot.mov"
            pattern = str(folder).replace("%", "%%") + os.sep + "frame_%06d.png"
            cmd = [
                "ffmpeg",
                "-v",
                "error",
                "-nostdin",
                "-n",
                "-xerror",
                "-framerate",
                str(rate),
                "-start_number",
                "0",
                "-i",
                pattern,
                "-frames:v",
                str(count),
                "-map",
                "0:v:0",
                "-an",
                "-map_metadata",
                "-1",
                "-vf",
                f"scale=out_color_matrix=bt709:out_range=tv,format={fmt}",
                "-c:v",
                "prores_ks",
                "-profile:v",
                "4" if alpha else "3",
                "-pix_fmt",
                fmt,
                "-colorspace",
                "bt709",
                "-video_track_timescale",
                str(rate.numerator),
            ]
            if alpha:
                cmd += ["-alpha_bits", "16"]
            if job["display"] == "sRGB":
                cmd += ["-color_primaries", "bt709", "-color_trc", "iec61966-2-1"]
            subprocess.run(cmd + [str(temp)], check=True)
            result = validate_movie(temp, job)
            publish(temp, output)
    result.update(state="verified", frames=count, size=job["size"], fps=str(rate), alpha=alpha)
    if args.at is not None:
        result.update(
            clip={
                "source": str(output),
                "track": f"V{args.track}",
                "start_frame": args.at,
                "duration_frames": count,
                "source_in_frame": 0,
            },
            end_exclusive=args.at + count,
        )
        result["marker_count"] = job.get("marker_count", 0)
        result["markers"] = [
            {
                "name": item["name"],
                "scene_frame": item["frame"],
                "timeline_frame": args.at + item["frame"] - job["first"],
            }
            for item in job.get("markers", [])
        ]
    return result


def positive(value):
    v = int(value)
    if v < 1:
        raise argparse.ArgumentTypeError("Expected a positive integer")
    return v


def options():
    p = argparse.ArgumentParser(description=__doc__)
    commands = p.add_subparsers(dest="command", required=True)
    for name in ("demo", "inspect", "preview", "render"):
        cmd = commands.add_parser(name)
        cmd.add_argument("project")
        cmd.add_argument("--blender", help="Blender executable, defaults to BLENDER_BIN or PATH")
        cmd.add_argument("--threads", type=positive, default=4)
        cmd.add_argument("--log", help="Optional new local Blender log")
        if name == "demo":
            cmd.add_argument("--frames", type=positive, default=48)
            cmd.add_argument("--fps", default="24")
            cmd.add_argument("--size", default="640x360")
            continue
        cmd.add_argument("--scene")
        cmd.add_argument("--start", type=int, help="First Blender scene frame")
        cmd.add_argument("--end", type=int, help="Last Blender scene frame, inclusive")
        cmd.add_argument("--engine", help="Defaults to the saved renderer. Examples: cycles, eevee")
        cmd.add_argument("--device", type=str.lower, default="auto", help="Cycles backend, auto or cpu")
        cmd.add_argument("--samples", type=positive)
        cmd.add_argument("--scale", type=positive, help="Percentage of the base resolution")
        cmd.add_argument("--expect-fps", help="Check scene timing, e.g. 30000/1001")
        alpha = cmd.add_mutually_exclusive_group()
        alpha.add_argument("--transparent", dest="alpha", action="store_true", default=None)
        alpha.add_argument("--opaque", dest="alpha", action="store_false")
        if name == "inspect":
            continue
        cmd.add_argument("folder")
        cmd.add_argument("--resume", action="store_true")
        cmd.add_argument("--reserve-gb", type=float, default=0)
        cmd.set_defaults(limit=None, frames=None)
        if name == "preview":
            cmd.add_argument("--frames", nargs="+", type=int)
        else:
            cmd.add_argument("--limit", type=positive, help="Maximum new frames in this batch")
    status = commands.add_parser("status")
    status.add_argument("folder")
    status.add_argument("--deep", action="store_true", help="Also compare frame hashes")
    movie = commands.add_parser("pack")
    movie.add_argument("folder")
    movie.add_argument("movie")
    movie.add_argument("--at", type=int, help="Also show a local build_timeline clip at this frame")
    movie.add_argument("--track", type=positive, default=2)
    a = p.parse_args()
    if getattr(a, "scale", 0) and a.scale > 100:
        p.error("--scale must be 1..100")
    if getattr(a, "at", None) is not None and a.at < 0:
        p.error("--at must be nonnegative")
    if getattr(a, "track", 1) > 256:
        p.error("build_timeline accepts video tracks V1 through V256")
    if hasattr(a, "reserve_gb"):
        if not 0 <= a.reserve_gb < math.inf:
            p.error("--reserve-gb must be finite and nonnegative")
        a.reserve = round(a.reserve_gb * 1_000_000_000)
    return a


def main():
    args = options()
    if args.command == "status":
        folder = Path(args.folder).expanduser()
        state = read_state(folder)
        result = summary(state["job"], missing(folder, state, args.deep))
    elif args.command == "pack":
        result = pack(args)
    else:
        result = invoke(args)
    print(json.dumps(result, ensure_ascii=False, allow_nan=False))
    return 1 if args.command == "status" and result["remaining"] else 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (
        OSError,
        ValueError,
        KeyError,
        IndexError,
        TypeError,
        ZeroDivisionError,
        subprocess.CalledProcessError,
    ) as exc:
        sys.exit(str(exc))
