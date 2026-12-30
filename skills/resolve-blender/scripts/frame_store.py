"""Small, local checkpoints shared by Blender and the command-line client."""

import hashlib
import json
import os
import shutil
import struct
import tempfile
from contextlib import contextmanager
from fractions import Fraction
from pathlib import Path


def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def frame_rate(fps, base):
    # Blender stores fps_base as a float, including 1.0010000467 for NTSC rates.
    return Fraction(fps) / Fraction(base).limit_denominator(10000)


def frame_path(folder, index):
    return folder / f"frame_{index:06}.png"


def header_matches(path, job):
    with path.open("rb") as f:
        header = f.read(26)
        if not header.startswith(b"\x89PNG\r\n\x1a\n\0\0\0\rIHDR") or len(header) != 26:
            return False
        if struct.unpack(">IIBB", header[16:]) != (*job["size"], job["depth"], 6 if job["alpha"] else 2):
            return False
        f.seek(-12, 2)
        return f.read() == b"\0\0\0\0IEND\xaeB\x60\x82"


def new_state(job):
    return {"schema": 1, "job": job, "frames": {}}


def write_state(folder, state):
    with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=folder, delete=False) as f:
        json.dump(state, f, ensure_ascii=False, separators=(",", ":"))
    os.replace(f.name, folder / "blender-job.json")


def read_state(folder):
    path = folder / "blender-job.json"
    if path.is_symlink():
        raise ValueError("Expected a local blender-job.json")
    state = json.loads(path.read_text(encoding="utf-8"))
    if state["schema"] != 1:
        raise ValueError("Unknown job format")
    return state


def missing(folder, state, deep):
    job = state["job"]
    wanted = job["preview"] or range(job["first"], job["last"] + 1)
    bad = []
    for number in wanted:
        i = number - job["first"]
        path = frame_path(folder, i)
        row = state["frames"].get(str(i))
        if (
            not row
            or path.is_symlink()
            or not path.is_file()
            or path.stat().st_size != row["bytes"]
            or not header_matches(path, job)
            or (deep and digest(path) != row["sha256"])
        ):
            bad.append(number)
    return bad


def summary(job, bad):
    count = len(job["preview"]) or job["last"] - job["first"] + 1
    return {
        "state": "partial" if bad else "preview" if job["preview"] else "complete",
        "size": job["size"],
        "fps": job["fps"],
        "alpha": job["alpha"],
        "depth": job["depth"],
        "engine": job["engine"],
        "device": job["device"],
        "samples": job["samples"],
        "first": job["first"],
        "last": job["last"],
        "expected": count,
        "ready": count - len(bad),
        "remaining": len(bad),
        "next_frames": bad[:6],
    }


@contextmanager
def exclusive(folder):
    """Use an OS lock, released automatically even if the renderer is killed."""
    flag = folder / ".render.lock"
    if flag.is_symlink():
        raise ValueError("Invalid job lock")
    with flag.open("a+b") as f:
        try:
            if os.name == "nt":
                import msvcrt

                f.seek(0)
                msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl

                fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as exc:
            raise ValueError("Render directory already in use or locking unavailable") from exc
        yield


def free_space(folder, reserve):
    if shutil.disk_usage(folder).free < reserve:
        raise ValueError("Free space below the requested reserve. Free space and resume this job.")


def render_frames(folder, job, draw, *, resume=False, limit=None, reserve=0):
    """The callback renders to a fresh path. Publish only a finished PNG, then checkpoint."""
    if resume:
        if not (folder / "blender-job.json").is_file():
            raise ValueError("No job to resume")
    else:
        folder.mkdir()
    with exclusive(folder):
        if resume:
            state = read_state(folder)
            if state["job"] != job:
                raise ValueError(
                    "Scene, assets or settings differ. Use the original configuration or a new folder."
                )
        else:
            state = new_state(job)
            write_state(folder, state)
        todo = missing(folder, state, deep=True)
        for number in todo:
            i = number - job["first"]
            target = frame_path(folder, i)
            if os.path.lexists(target) and (
                str(i) not in state["frames"] or target.is_symlink() or not target.is_file()
            ):
                raise ValueError(f"Untracked output at scene frame {number}. Preserve it before resuming.")
        done = 0
        with tempfile.TemporaryDirectory(dir=folder) as staging:
            for number in todo[:limit]:
                free_space(folder, reserve)
                index = number - job["first"]
                path = frame_path(Path(staging), index)
                draw(number, path)
                if not header_matches(path, job):
                    raise ValueError(f"Unexpected PNG at scene frame {number}")
                record = {"bytes": path.stat().st_size, "sha256": digest(path)}
                target = frame_path(folder, index)
                if str(index) in state["frames"]:
                    os.replace(path, target)
                    state["frames"][str(index)] = record
                    write_state(folder, state)
                else:
                    # A crash between checkpoint and publication leaves a missing frame,
                    # not an unowned PNG. A concurrently created file must survive.
                    state["frames"][str(index)] = record
                    write_state(folder, state)
                    try:
                        publish(path, target)
                    except FileExistsError:
                        del state["frames"][str(index)]
                        write_state(folder, state)
                        raise
                    path.unlink()
                done += 1
        return dict(summary(job, todo[done:]), rendered=done)


def publish(temp, target):
    # Both files are on the same volume. Never replace a file that appeared during encode.
    try:
        os.link(temp, target)
    except FileExistsError:
        raise
    except OSError:
        with temp.open("rb") as src, target.open("xb") as dst:
            shutil.copyfileobj(src, dst, 1024 * 1024)
