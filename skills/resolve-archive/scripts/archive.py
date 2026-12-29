#!/usr/bin/env python3
"""Check recovery exports, copy file-backed sources, or review cleanup candidates. No deletion."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import sys

EXPORTS = ("project.drp", "timeline.drt", "dependencies.json", "restore.md")


def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def inventory(root, portable=False):
    checks = {}
    checksums = root/"SHA256SUMS"
    if checksums.is_symlink() or not checksums.is_file():
        raise ValueError("Missing or linked checksum list")
    for line in checksums.read_text(encoding="utf-8").splitlines():
        value, name = line.split("  ", 1)
        if name not in (*EXPORTS, "media.json") or name in checks:
            raise ValueError("Unexpected or duplicate recovery file")
        checks[name] = value
    if not set(EXPORTS).issubset(checks) or (portable and "media.json" not in checks):
        raise ValueError("Missing recovery checksum")
    for name, value in checks.items():
        f = root/name
        if f.is_symlink() or not f.is_file() or not f.stat().st_size or digest(f) != value:
            raise ValueError("Recovery file missing or changed: " + name)
    data = json.loads((root/"dependencies.json").read_text(encoding="utf-8"))
    if data["version"] != 1 or not isinstance(data["media"], list):
        raise ValueError("Unsupported dependency inventory")
    for row in data["media"]:
        if not row.get("unresolved") and not Path(row["path"]).is_absolute():
            raise ValueError("Expected an absolute dependency path")
    return data["media"]


def status(entry):
    p = Path(entry["path"])
    if entry.get("unresolved") or not p.is_file():
        return "unresolved"
    stat = p.stat()
    if stat.st_size != entry["bytes"] or stat.st_mtime_ns != entry["mtime_ns"]:
        return "changed"
    return "present"


def check(rows):
    result = {"present":0, "unresolved":0, "changed":0}
    for item in rows:
        result[status(item)] += 1
    return dict(ok=result["present"] == len(rows), media_files=len(rows), **result)


def verify(root):
    rows = inventory(root, portable=True)
    copied = json.loads((root/"media.json").read_text(encoding="utf-8"))
    if len(copied) != len(rows):
        raise ValueError("Incomplete media map")
    for index, (entry, item) in enumerate(zip(rows, copied)):
        name = Path(entry["path"]).name
        relative = Path("media") / f"{index:06d}" / name
        path = root / relative
        if (item["file"] != relative.as_posix() or path.resolve() != path
                or not path.is_file() or path.stat().st_size != entry["bytes"]
                or digest(path) != item["sha256"]):
            raise ValueError(f"Media copy missing or changed at index {index}")
    return dict(ok=True, copied=len(rows), bytes=sum(r["bytes"] for r in rows))


def pack(root, rows, target):
    result = check(rows)
    if not result["ok"]:
        return result
    required = sum(r["bytes"] for r in rows) + sum((root/name).stat().st_size for name in EXPORTS)
    if required > shutil.disk_usage(target.parent).free:
        raise ValueError("Insufficient space for source media and exports")
    target.mkdir()
    for name in EXPORTS:
        shutil.copyfile(root/name, target/name)
    copied = []
    for index, entry in enumerate(rows):
        src = Path(entry["path"])
        dst = target / "media" / f"{index:06d}" / src.name
        dst.parent.mkdir(parents=True)
        sha = digest(src)
        with src.open("rb") as a, dst.open("xb") as b:
            shutil.copyfileobj(a, b, 1024 * 1024)
        if status(entry) != "present" or digest(dst) != sha:
            raise ValueError(f"Source changed or copy failed at index {index}")
        copied.append(dict(file=dst.relative_to(target).as_posix(), sha256=sha))
    with (target/"media.json").open("x", encoding="utf-8") as f:
        json.dump(copied, f, ensure_ascii=False, indent=2)
    with (target/"SHA256SUMS").open("x", encoding="utf-8") as sums:
        for name in (*EXPORTS, "media.json"):
            sums.write(f"{digest(target/name)}  {name}\n")
    return verify(target)


def review(roots, rows, keep, candidates, report):
    # A missing source blocks clearance: it can be a sequence, moved file or unmounted disk.
    pending = any(status(r) != "present" for r in rows)
    sources = [Path(r["path"]) for r in rows if not r.get("unresolved")]
    protected = {p.resolve() for p in [*roots, *keep, *sources]}
    if any(not p.exists() for p in keep):
        pending = True

    def identity(path):
        stat = path.stat()
        return stat.st_dev, stat.st_ino

    # Resolve filesystem aliases even if case folding or Unicode normalization differs.
    direct = {identity(p) for p in protected if p.exists()}
    ancestors = {identity(k) for p in protected for k in p.parents if k.is_dir()}
    details = []
    for path in candidates:
        p = path.resolve()
        depends = (p in protected or (p.exists() and identity(p) in direct | ancestors)
                   or any(k.is_dir() and identity(k) in direct for k in p.parents)
                   or any(k.is_relative_to(p) for k in protected))
        if depends:
            state = "protected"
        elif pending or not p.is_file() or path.is_symlink() or p.stat().st_nlink > 1:
            state = "review"
        else:
            state = "unreferenced_in_input"
        details.append(dict(path=str(path.absolute()), state=state))
    if report:
        with report.open("x", encoding="utf-8") as f:
            json.dump(details, f, ensure_ascii=False, indent=2)
    counts = {key: sum(d["state"] == key for d in details)
              for key in ("protected","review","unreferenced_in_input")}
    return dict(ok=not pending, candidates=len(details), **counts)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    commands = cli.add_subparsers(dest="action", required=True)
    for name in ("check", "pack", "verify", "review"):
        group = commands.add_parser(name)
        group.add_argument("folder", type=Path)
        if name == "pack":
            group.add_argument("--out", required=True, type=Path)
        if name == "review":
            group.add_argument("--also", action="append", type=Path, default=[])
            group.add_argument("--keep", action="append", type=Path, default=[])
            group.add_argument("--candidate", action="append", type=Path, required=True)
            group.add_argument("--report", type=Path)
    args = cli.parse_args()
    root = args.folder.resolve()
    if args.action == "verify":
        result = verify(root)
    elif args.action == "review":
        roots = [root, *args.also]
        rows = [row for folder in roots for row in inventory(folder)]
        result = review(roots, rows, args.keep, args.candidate, args.report)
    elif args.action == "pack":
        result = pack(root, inventory(root), args.out.resolve())
    else:
        result = check(inventory(root))
    print(json.dumps(result))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (KeyError, OSError, TypeError, ValueError) as exc:
        sys.exit(str(exc))
