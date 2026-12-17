"""Copy selected skills to a local skills directory. Existing installs are never replaced."""
import argparse
import os
from pathlib import Path
import shutil
import sys

ROOT = Path(__file__).resolve().parents[1] / "skills"

def main():
    skills = {d.name: d for d in ROOT.glob("resolve-*") if (d / "SKILL.md").is_file()}
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("skills", nargs="*", help="Names to install. Omit to install all.")
    cli.add_argument("--dest", type=Path, default=Path(os.environ.get("CODEX_HOME", Path.home() / ".codex")) / "skills")
    cli.add_argument("--list", action="store_true")
    cli.add_argument("--dry-run", action="store_true")
    opt = cli.parse_args()
    if opt.list:
        print("\n".join(sorted(skills)))
        return
    selected = sorted(set(opt.skills or skills))
    dest = opt.dest.expanduser().resolve()
    if dest == ROOT or ROOT in dest.parents:
        cli.error("Destination cannot be inside the source skills")
    for name in selected:
        if name not in skills:
            cli.error("Unknown skill: " + name)
        src = skills[name]
        if src.is_symlink() or any(x.is_symlink() for x in src.rglob("*")):
            cli.error("Refusing symlinks in " + name)
    for name in selected:
        target = dest / name
        if target.exists() or target.is_symlink():
            print("SKIP existing", name)
        elif opt.dry_run:
            print("WOULD INSTALL", name)
        else:
            dest.mkdir(exist_ok=True, parents=True)
            shutil.copytree(skills[name], target, ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".DS_Store"))
            print("INSTALLED", name)
if __name__ == "__main__":
    try:
        main()
    except OSError as e:
        sys.exit("Installation stopped: " + str(e))
