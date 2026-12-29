import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPT = Path(__file__).parents[1] / "skills/resolve-archive/scripts/archive.py"


def invoke(*args, code=0):
    p = subprocess.run([sys.executable,str(SCRIPT),*map(str,args)],capture_output=True,text=True)
    if p.returncode != code:
        raise AssertionError(p.stdout + p.stderr)
    return json.loads(p.stdout) if p.stdout else None


def inventory(folder, sources):
    folder.mkdir()
    for name in ("project.drp","timeline.drt","restore.md"):
        (folder/name).write_bytes(b"sample")
    media = [dict(path=str(p),bytes=p.stat().st_size,mtime_ns=p.stat().st_mtime_ns) for p in sources]
    (folder/"dependencies.json").write_text(json.dumps(dict(version=1,media=media)),encoding="utf-8")
    lines = [hashlib.sha256(f.read_bytes()).hexdigest()+"  "+f.name for f in folder.iterdir()]
    (folder/"SHA256SUMS").write_text("\n".join(lines)+"\n",encoding="utf-8")


class Archive(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.a, self.b = [self.root/f/"音频.wav" for f in ("one","two")]
        self.a.parent.mkdir()
        self.b.parent.mkdir()
        self.a.write_bytes(b"A")
        self.b.write_bytes(b"B")
        self.src = self.root/"exports"
        self.pkg = self.root/"bundle"
        inventory(self.src,[self.a, self.b])

    def test_independent_package_with_repeated_basenames(self):
        self.assertEqual(invoke("check",self.src)["present"], 2)
        self.assertEqual(invoke("pack",self.src,"--out",self.pkg)["copied"], 2)
        invoke("pack",self.src,"--out",self.pkg,code=1)
        files = sorted((self.pkg/"media").rglob("*.wav"))
        self.assertEqual([f.read_bytes() for f in files],[b"A",b"B"])
        self.a.unlink()
        self.b.unlink()
        self.assertEqual(invoke("check",self.src,code=1)["unresolved"], 2)
        self.assertTrue(invoke("verify",self.pkg)["ok"])
        files[0].write_bytes(b"C")
        invoke("verify",self.pkg,code=1)

    def test_cross_version_and_alias_protection(self):
        past = self.root/"old"
        extra = self.root/"other.wav"
        extra.write_bytes(b"past")
        inventory(past,[extra])
        alias = self.root/"alias.wav"
        os.link(self.a, alias)
        review = self.root/"review.json"
        free = self.root/"draft.mov"
        free.write_bytes(b"draft")
        summary = invoke("review", self.src, "--also", past, "--candidate", self.a.parent,
                         "--candidate", alias, "--candidate",extra, "--candidate",free, "--report",review)
        self.assertEqual(summary["protected"],3)
        self.assertEqual(summary["unreferenced_in_input"],1)
        self.assertEqual(len(json.loads(review.read_text(encoding="utf-8"))),4)
        self.a.write_bytes(b"changed")
        result = invoke("review", self.src, "--candidate", free, code=1)
        self.assertEqual(result["review"],1)
        self.assertTrue(free.exists())
        invoke("pack",self.src,"--out",self.pkg,code=1)
        self.assertFalse(self.pkg.exists())

    def test_portable_metadata_must_travel_with_the_media(self):
        invoke("pack",self.src,"--out",self.pkg)
        for name in ("SHA256SUMS","media.json"):
            inside = self.pkg/name
            outside = self.root/name
            inside.rename(outside)
            inside.symlink_to(outside)
            invoke("verify",self.pkg,code=1)
            inside.unlink()
            outside.rename(inside)
        self.assertTrue(invoke("verify",self.pkg)["ok"])
        with (self.pkg/"media.json").open("a") as f:
            f.write(" ")
        invoke("verify",self.pkg,code=1)

    def test_review_respects_directory_aliases_and_unlisted_hardlinks(self):
        keep = self.root/"retain"
        keep.mkdir()
        original = keep/"logo.png"
        original.write_bytes(b"keep")
        hard = self.root/"hard.png"
        os.link(original,hard)
        alias = self.root/"RETAIN"
        if not alias.exists():
            alias.symlink_to(keep, target_is_directory=True)
        report = invoke("review",self.src,"--keep",keep,"--candidate",alias/"logo.png",
                        "--candidate",hard)
        self.assertEqual(report["protected"],1)
        self.assertEqual(report["review"],1)

    def test_relative_offline_source_remains_unresolved(self):
        dep = self.src/"dependencies.json"
        data = json.loads(dep.read_text())
        data["media"].append(dict(path="offline.mov",unresolved=True))
        dep.write_text(json.dumps(data))
        sums = self.src/"SHA256SUMS"
        lines = [l for l in sums.read_text().splitlines() if not l.endswith(dep.name)]
        lines.append(hashlib.sha256(dep.read_bytes()).hexdigest()+"  "+dep.name)
        sums.write_text("\n".join(lines)+"\n")
        result = invoke("check",self.src,code=1)
        self.assertEqual(result["unresolved"],1)
        self.assertEqual(invoke("review",self.src,"--candidate",self.root/"free",code=1)["review"],1)

    def test_recovery_hashes_checked_before_copy(self):
        (self.src/"timeline.drt").write_bytes(b"changed")
        invoke("pack",self.src,"--out",self.pkg,code=1)
        self.assertFalse(self.pkg.exists())
