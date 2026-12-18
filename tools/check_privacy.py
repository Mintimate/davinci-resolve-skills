"""Scan staged text, or every reachable Git tree and its commit metadata.

Heuristic only. Never print a matched secret or its value.
"""
import argparse
import hashlib
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
TEXT = {".md", ".py", ".lua", ".json", ".yaml", ".yml", ".gitignore", ".txt", ".toml", ".sh"}
RULES = {
    "home": r"(?i)(/(?:users|home)/[^/\s]+/|[a-z]:[\\/]+users[\\/]+[^\\/\s]+[\\/]|/private/(?:tmp|var)/|/var/(?:folders)/|(?:file)://[^\s]+)",
    "email": r"[\w.+-]+@[\w.-]+\.[a-zA-Z]{2,}",
    "link-parameters": r"(?i)https?://\S*[?&](?:token|key|access_token|signature|auth|code|sig|ticket|x-amz-signature)=",
    "credential": r"(?i)(?:gh[pousr]_[\w]{20,}|github_pat_\w{12,}|sk-[\w-]{22,}|AKIA[A-Z0-9]{16}|-----BEGIN [A-Z ]*PRIVATE KEY|bearer\s+[\w.-]{16,})",
    "app-session": r"(?i)(?:(?:plugin|sediment)://|[a-f0-9]{8}-(?:[a-f0-9]{4}-){3}[a-f0-9]{12})",
    "assignment": r"(?i)\b(?:password|passwd|access_token|api_key|secret|authorization)\s*[:=]\s*['\"]?[\w+/.=-]{12,}",
}

def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT)

# Reviewed logo only. Do not exempt the assets directory or arbitrary images.
LOGO_SHA256 = "e04f9330b7d8d2d59ea95065da31a65e21f2e038bb3a07dece04bb6fcc6793d4"


def errors(name, data):
    if name == "assets/logo.png" and hashlib.sha256(data).hexdigest() == LOGO_SHA256:
        return
    if not (Path(name).suffix.lower() in TEXT or name in {"LICENSE", ".gitignore"}):
        yield "unapproved file type"
    if b"\0" in data or len(data) > 256 * 1024:
        yield "binary or oversized"
        return
    try:
        text = name + "\n" + data.decode("utf-8")
    except UnicodeDecodeError:
        yield "invalid UTF-8"
        return
    for code, pattern in RULES.items():
        if re.search(pattern, text):
            yield code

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
    parser.add_argument("--history", action="store_true")
    parser.add_argument("--author", help="Expected author AND committer for history review")
    args = parser.parse_args()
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
            for issue in errors("message.txt", msg.encode()):
                print(rev[:8], "commit message", issue)
                bad += 1
        for mode, oid, name in files(rev):
            if (mode, oid, name) in seen:
                continue
            seen.add((mode, oid, name))
            issues = ["non-file"] if mode not in (b"100644", b"100755") else errors(name, git("cat-file", "blob", oid))
            for issue in issues:
                bad += 1
                print((rev or "index")[:8], oid[:10], issue, file=sys.stderr)
    print(f"trees={len(refs)} file_versions={len(seen)} findings={bad}")
    return int(bad > 0 or not seen)

if __name__ == "__main__":
    sys.exit(main())
