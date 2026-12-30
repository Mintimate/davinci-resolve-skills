"""Scan the Git index (default), working tree, or reachable Git history.

Heuristic only. Report issue types and locations without printing names or values.
"""
import argparse
from bisect import bisect_left
import hashlib
from pathlib import Path
import re
import stat
import subprocess
import sys
import unicodedata
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parents[1]
MAX_BYTES = 256 * 1024
TEXT = {".md", ".py", ".lua", ".json", ".yaml", ".yml", ".gitignore", ".txt", ".toml", ".sh"}
RULES = {
    "home": r"(?i)(/(?:users|home)/[^/\s]+/|[a-z]:[\\/]+users[\\/]+[^\\/\s]+[\\/]|/private/(?:tmp|var)/|/var/(?:folders)/|(?:file)://[^\s]+)",
    "media-path": (r"(?i)/(?:volumes|mnt|media)/|[\\/](?:[^\\/\s'\"]+|[\w-]+(?: [\w-]+)*)\."
                   r"(?:blend[0-9]*|exr|mov|mp4|m4v|mkv|mxf|avi|webm|braw|wav|aac|m4a|flac|mp3|drp|dra|drt|srt|vtt|fcpxml)(?![a-z0-9])"),
    "video-id": (r"(?i)(?:BV[a-z0-9]{10}(?![a-z0-9])|(?<![a-z0-9])av[0-9]{5,}|"
                 r"(?:b23\.tv|youtu\.be)/[\w-]+|(?:bilibili|douyin|tiktok)\.com/[^\s]*video/|"
                 r"youtube\.com/(?:watch\?[^\s]*v=|shorts/|embed/|live/))"),
    "email": r"(?<![\w.+-])[\w.+-]+@[\w.-]+\.[a-zA-Z]{2,}",
    "link-parameters": r"(?i)https?://\S*[?&](?:token|key|access_token|signature|auth|code|sig|ticket|x-amz-signature)=",
    "credential": r"(?i)(?:gh[pousr]_[\w]{20,}|github_pat_\w{12,}|sk-[\w-]{22,}|AKIA[A-Z0-9]{16}|-----BEGIN [A-Z ]*PRIVATE KEY|bearer\s+[\w.-]{16,})",
    "app-session": r"(?i)(?:(?:plugin|sediment)://|[a-f0-9]{8}-(?:[a-f0-9]{4}-){3}[a-f0-9]{12})",
    "assignment": r"(?i)\b(?:password|passwd|access_token|api_key|secret|authorization)\s*[:=]\s*['\"]?[\w+/.=-]{12,}",
}

# Reviewed logo only. Do not exempt the assets directory or arbitrary images.
LOGO_SHA256 = "e04f9330b7d8d2d59ea95065da31a65e21f2e038bb3a07dece04bb6fcc6793d4"


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT, stderr=subprocess.DEVNULL)


def normalize(text):
    return unicodedata.normalize("NFKC", text).casefold()


def load_terms(path):
    path = path.expanduser().resolve(strict=True)
    if path.is_relative_to(ROOT) or not path.is_file():
        raise ValueError
    terms = {normalize(s.strip()) for s in path.read_text(encoding="utf-8-sig").splitlines() if s.strip()}
    if not terms:
        raise ValueError
    return terms


def check_text(text, terms, filename=False):
    # Decode pasted URLs without shifting source line numbers for encoded newlines.
    variants = {text}
    if "%" in text:
        variants.add("\n".join(unquote(line).replace("\n", " ") for line in text.split("\n")))
    hits = set()
    for source in variants:
        # Match across line breaks, e.g. a credential on the line after its key.
        breaks = [m.start() for m in re.finditer("\n", source)]
        for code, pattern in RULES.items():
            for match in re.finditer(pattern, source):
                hits.add((bisect_left(breaks, match.start()) + 1, code))
        if terms:
            for number, line in enumerate(source.split("\n"), 1):
                folded = normalize(line)
                if any(term in folded for term in terms):
                    hits.add((number, "private-term"))
    for number, code in sorted(hits):
        yield f"{code} filename" if filename else f"{code} line={number}"


def errors(name, data, terms=()):
    if name == "assets/logo.png" and hashlib.sha256(data).hexdigest() == LOGO_SHA256:
        return
    if name is not None:
        yield from check_text(name, terms, filename=True)
        if not (Path(name).suffix.lower() in TEXT or name in {"LICENSE", ".gitignore"}):
            yield "unapproved file type"
    if b"\0" in data or len(data) > MAX_BYTES:
        yield "binary or oversized"
        return
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError:
        yield "invalid UTF-8"
        return
    yield from check_text(text, terms)


def worktree_errors(name, terms):
    path = ROOT / name
    try:
        mode = path.lstat().st_mode
    except FileNotFoundError:  # Tracked file deleted in the working tree.
        return
    if not stat.S_ISREG(mode) or path.parent.resolve() != path.parent:
        yield "non-file"
        return
    with path.open("rb") as source:
        yield from errors(name, source.read(MAX_BYTES + 1), terms)


def files(rev):
    raw = git("ls-tree", "-rz", rev) if rev else git("ls-files", "-sz")
    for row in raw.split(b"\0"):
        if row:
            meta, path = row.split(b"\t", 1)
            mode = meta.split()[0]
            oid = meta.split()[2 if rev else 1]
            yield mode, oid.decode(), path.decode()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--history", action="store_true", help="Scan all reachable commits")
    mode.add_argument("--worktree", action="store_true", help="Scan tracked and non-ignored untracked files on disk")
    parser.add_argument("--author", help="Expected author AND committer for history review")
    parser.add_argument("--terms-file", type=Path, help="External UTF-8 file, one literal private term per line")
    args = parser.parse_args()
    try:
        terms = load_terms(args.terms_file) if args.terms_file else ()
    except (OSError, ValueError, RuntimeError):
        parser.error("expected a readable nonempty UTF-8 terms file outside the repository")

    if args.worktree:
        names = git("ls-files", "-z", "--cached", "--others", "--exclude-standard").decode().split("\0")
        bad, count = 0, 0
        for name in filter(None, names):
            count += 1
            for issue in worktree_errors(name, terms):
                print("worktree", f"file={count}", issue, file=sys.stderr)
                bad += 1
        print(f"trees=1 file_versions={count} findings={bad}")
        return int(bad > 0 or not count)

    refs = git("rev-list", "--all").decode().split() if args.history else [None]
    bad, seen = 0, set()
    for rev in refs:
        if rev:
            meta = git("show", "-s", "--format=%an%x00%ae%x00%cn%x00%ce%x00%B", rev).decode().split("\0", 4)
            an, ae, cn, ce, msg = meta
            if args.author and (an != args.author or cn != an or ae != ce or
                                ae != args.author + "@users.noreply.github.com"):
                print(rev[:8], "unexpected identity")
                bad += 1
            for issue in errors(None, msg.encode(), terms):
                print(rev[:8], "commit message", issue)
                bad += 1
        for mode, oid, name in files(rev):
            if (mode, oid, name) in seen:
                continue
            seen.add((mode, oid, name))
            issues = (errors(name, git("cat-file", "blob", oid), terms)
                      if mode in (b"100644", b"100755") else ["non-file"])
            for issue in issues:
                bad += 1
                print((rev or "index")[:8], oid[:10], issue, file=sys.stderr)
    print(f"trees={len(refs)} file_versions={len(seen)} findings={bad}")
    return int(bad > 0 or not seen)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, ValueError, RuntimeError, subprocess.CalledProcessError):
        sys.exit("Privacy scan incomplete. Check Git and file access locally.")
