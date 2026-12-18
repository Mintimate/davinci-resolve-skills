#!/usr/bin/env python3
"""Read names of Resolve assets locally. No indexing service, extraction, or evaluation."""
import argparse
from collections import Counter
from dataclasses import dataclass
from hashlib import sha256
import json
import os
from pathlib import Path, PurePosixPath
import re
import stat
import sys
import unicodedata
from zipfile import BadZipFile, ZipFile
import zlib

from setting import mask, published

KINDS = {
    "titles": "title", "generators": "generator", "effects": "effect",
    "transitions": "transition", "macros": "macro",
}
OTHER = {".comp": "composition", ".drt": "timeline", ".drb": "bin", ".drp": "project",
         ".drx": "grade", ".cube": "lut", ".fuse": "fuse"}
OPERATIONS = {
    "title": "verify_title_in_effects_library",
    "generator": "verify_generator_in_effects_library",
    "transition": "inspect_edit_point_and_handles",
    "effect": "inspect_clip_effects",
    "macro": "inspect_fusion_macro",
    "fusion": "inspect_fusion_template",
    "composition": "inspect_composition",
    "unknown": "confirm_category_in_resolve",
}
BUNDLES = {".drfx", ".zip"}
MAX_PACKAGE = 512 * 1024**2
MAX_SETTING = 2 * 1024**2
MAX_ENTRIES = 50000


def roots():
    """Common locations only. Explicit --root replaces this list."""
    home = Path.home()
    company = Path("Blackmagic Design")
    if sys.platform == "darwin":
        bases = [home / "Library/Application Support", Path("/Library/Application Support"),
                 home / "Library/Containers/com.blackmagic-design.DaVinciResolveLite/Data/Library/Application Support"]
        fusion = [base / company / "DaVinci Resolve/Fusion" for base in bases]
        fusion.append(Path("/Applications/DaVinci Resolve.app/Contents/Resources/Fusion"))
    elif os.name == "nt":
        fusion = [Path(os.environ[k]) / company / "DaVinci Resolve/Fusion"
                  for k in ("APPDATA", "PROGRAMDATA", "ProgramFiles") if os.environ.get(k)]
    else:
        data = Path(os.getenv("XDG_DATA_HOME", home / ".local/share"))
        fusion = [data / "DaVinciResolve/Fusion", Path("/opt/resolve/Fusion")]
    return [base / name for base in fusion for name in ("Templates", "Macros")]


def norm(x):
    return unicodedata.normalize("NFKC", x).casefold()


def safe_parts(name):
    name = unicodedata.normalize("NFC", name.replace("\\", "/"))
    if name.startswith("/") or ":" in name or any(unicodedata.category(c) in ("Cc", "Cf") for c in name):
        return ()
    parts = PurePosixPath(name).parts
    if any(p == ".." or p.startswith(".") or p == "__MACOSX" for p in parts):
        return ()
    return parts


def classify(parts):
    ext = Path(parts[-1]).suffix.lower()
    if ext in OTHER:
        return OTHER[ext], parts[:-1]
    path = [norm(piece) for piece in parts[:-1]]
    for i in range(len(path)-1):
        if path[i] in ("edit", "cut") and path[i+1] in KINDS:
            return KINDS[path[i+1]], parts[i+2:-1]
    if "macros" in path:
        return "macro", parts[path.index("macros")+1:-1]
    if "fusion" in path:
        return "fusion", parts[path.index("fusion")+1:-1]
    if path and path[0] in KINDS:
        return KINDS[path[0]], parts[1:-1]
    return "unknown", parts[:-1]


@dataclass
class Entry:
    path: Path
    number: int
    parts: tuple
    member: int = -1
    protected: bool = False

    def view(self):
        kind, categories = classify(self.parts)
        identity = json.dumps([str(self.path), self.parts, self.member], ensure_ascii=False)
        ident = sha256(os.fsencode(identity)).hexdigest()[:16]
        package = self.path.stem if self.member >= 0 else None
        return dict(id=ident, name=Path(self.parts[-1]).stem, kind=kind,
                    category="/".join(categories), root=self.number, bundle=package,
                    protected=self.protected,
                    next=OPERATIONS.get(kind, "use_dedicated_workflow"))

    def data(self):
        # Only inspect a selected, bounded text setting, never load code or external assets.
        if self.protected or not self.parts[-1].lower().endswith(".setting"):
            return None
        if self.member < 0:
            if self.path.stat().st_size > MAX_SETTING:
                return None
            with self.path.open("rb") as stream:
                return stream.read(MAX_SETTING+1)
        with ZipFile(self.path) as archive:
            entry = archive.infolist()[self.member]
            if safe_parts(entry.filename) != self.parts or entry.file_size > MAX_SETTING:
                return None
            with archive.open(entry) as stream:
                return stream.read(MAX_SETTING+1)


def local_parts(f, root):
    """Preserve real category ancestry without echoing a home or container path."""
    parts = f.parts
    low = [norm(name) for name in parts]
    for i in range(len(parts)-3, -1, -1):
        if low[i] in ("edit","cut") and low[i+1] in KINDS:
            return safe_parts("/".join(parts[i:]))
        if low[i] == "templates" and low[i+1] == "fusion":
            return safe_parts("/".join(parts[i+1:]))
    if "macros" in low[:-1]:
        k = len(low)-1-low[::-1].index("macros")
        return safe_parts("/".join(parts[k:]))
    if root.is_file():
        return (f.name,)
    rel = f.relative_to(root)
    if norm(root.name) in set(KINDS) | {"edit","cut","fusion"}:
        rel = Path(root.name) / rel
    return safe_parts(rel.as_posix())


def candidates(folders, warnings):
    seen = set()
    for n, folder in enumerate(folders, 1):
        if folder.is_symlink():
            warnings["skipped_link"] += 1
            continue
        if folder.is_file():
            source = [(str(folder.parent), [], [folder.name])]
        else:
            if not folder.is_dir():
                warnings["unavailable_root"] += 1
                continue
            source = os.walk(folder, onerror=lambda _: warnings.update(["unreadable_directory"]))
        for directory, subdirs, files in source:
            base = Path(directory)
            subdirs[:] = sorted(d for d in subdirs if safe_parts(d) and not (base/d).is_symlink())
            for filename in sorted(files):
                f = base / filename
                ext = f.suffix.lower()
                if (ext not in BUNDLES and ext not in OTHER and ext != ".setting") or not safe_parts(filename):
                    continue
                if f.is_symlink() or not f.is_file() or f in seen:
                    continue
                seen.add(f)
                if ext not in BUNDLES:
                    parts = local_parts(f, folder)
                    if parts:
                        yield Entry(f, n, parts)
                    continue
                try:
                    if f.stat().st_size > MAX_PACKAGE:
                        warnings["oversized_package"] += 1
                        continue
                    with ZipFile(f) as z:
                        if len(z.infolist()) > MAX_ENTRIES:
                            warnings["too_many_entries"] += 1
                            continue
                        for i, item in enumerate(z.infolist()):
                            if item.is_dir() or not item.filename.lower().endswith(".setting"):
                                continue
                            parts = safe_parts(item.filename)
                            if not parts or stat.S_ISLNK(item.external_attr >> 16):
                                warnings["unsafe_entry"] += 1
                                continue
                            yield Entry(f, n, parts, i, bool(item.flag_bits & 1))
                except (BadZipFile, OSError, ValueError, NotImplementedError):
                    warnings["unreadable_package"] += 1


def read_setting(entry):
    try:
        raw = entry.data()
        if not raw or len(raw) > MAX_SETTING or b"\0" in raw:
            return None
        return raw.decode("utf-8")
    except (BadZipFile, OSError, ValueError, UnicodeError, RuntimeError, IndexError, EOFError, zlib.error):
        return None


def hints(entry):
    raw = read_setting(entry)
    if not raw:
        return {"status": "unavailable"}
    try:
        source = mask(raw)
    except ValueError:
        return {"status": "unavailable"}
    info = published(raw, source)
    # Plain node graphs often have no published pins. Report only known field
    # names and type names, never text contents, expressions, or file paths.
    nodes = ("TextPlus", "Transform", "Merge", "Background", "MediaIn", "MediaOut",
             "Dissolve", "RectangleMask", "EllipseMask", "BezierSpline", "AnimCurves",
             "StyledTextFollower", "KeyframeStretcher", "LUTLookup")
    fields = ("StyledText", "Size", "Font", "Style", "Start", "End", "Center",
              "Angle", "Blend", "Mix", "Pivot", "Opacity1", "Width", "Height")
    node_types = [n for n in nodes if re.search(r"=\s*" + n + r"\s*\{", source)]
    inputs = [n for n in fields if re.search(r"\b" + n + r"\s*=\s*Input\s*\{", source)]
    return {**info, "status":"hints_only", "sha256":sha256(raw.encode("utf-8")).hexdigest(),
            "node_types":node_types, "input_names":inputs,
            "macro_or_group":bool(re.search(r"\b(?:MacroOperator|GroupOperator)\s*\{", source)),
            "animation_hints":[n for n in node_types if n in
                ("BezierSpline", "AnimCurves", "StyledTextFollower", "KeyframeStretcher", "LUTLookup")]}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root", action="append", type=Path, help="Template folder or package. Repeatable.")
    p.add_argument("--kind", choices=sorted(set(OPERATIONS) | set(OTHER.values())))
    p.add_argument("--query", default="", help="Words in name, category or package (AND)")
    p.add_argument("--exact", help="Exact template stem, without its extension")
    p.add_argument("--id", help="Return one catalog record with control hints")
    p.add_argument("--limit", default=12, type=int)
    p.add_argument("--offset", default=0, type=int)
    p.add_argument("--summary", action="store_true")
    p.add_argument("--inspect", action="store_true", help="Compare hints for up to 12 results")
    a = p.parse_args()
    if not 1 <= a.limit <= 100 or a.offset < 0:
        p.error("use a limit of 1..100 and nonnegative offset")
    if a.inspect and (a.id or a.summary or a.limit > 12):
        p.error("use --inspect with a page of up to 12 candidates")
    if a.id and (a.summary or a.offset or a.kind or a.query or a.exact):
        p.error("use --id alone with the same root list")
    locations = a.root if a.root else [r for r in roots() if r.exists()]
    warnings = Counter()
    rows = []
    words = norm(a.query).split()
    for entry in candidates([x.expanduser().absolute() for x in locations], warnings):
        r = entry.view()
        if a.id and r["id"] != a.id:
            continue
        if a.kind and r["kind"] != a.kind:
            continue
        if a.exact is not None and norm(r["name"]) != norm(a.exact):
            continue
        haystack = norm(" ".join([r["name"], r["category"], r["bundle"] or ""]))
        if all(w in haystack for w in words):
            rows.append((r, entry))
    rows.sort(key=lambda x: (x[0]["kind"], norm(x[0]["name"]), x[0]["id"]))
    counts = Counter(norm(r["name"]) for r, _ in rows)
    status = "empty" if not rows else "single" if len(rows)==1 else "choose"
    result = dict(status=status, total=len(rows), roots=len(locations),
                  kinds=Counter(r["kind"] for r, _ in rows), warnings=warnings)
    if not a.summary:
        result["items"] = [dict(r, name_matches=counts[norm(r["name"])])
                           for r, _ in rows[a.offset:a.offset+a.limit]]
    if a.inspect:
        for item, (_, entry) in zip(result["items"], rows[a.offset:]):
            info = hints(entry)
            item["controls"] = {k: info[k] for k in ("status", "route", "caption_count",
                                "captions", "font_pairs", "main_inputs", "animation_hints", "script_markers", "sha256")
                                if k in info}
    if a.id and len(rows)==1:
        result["controls"] = hints(rows[0][1])
    print(json.dumps(result, ensure_ascii=False, indent=2))

if __name__=="__main__":
    main()
