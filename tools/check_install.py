"""Run a preinstalled Skills CLI against this checkout, with disposable agent homes."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "skills"
NAMES = sorted(item.parent.name for item in SOURCE.glob("*/SKILL.md"))


def check(target, names):
    actual = sorted(p.parent.name for p in target.glob("*/SKILL.md"))
    if sorted(names) != actual:
        raise RuntimeError(f"Unexpected installed names: {actual}")
    for name in names:
        for path in (SOURCE / name).rglob("*"):
            if not path.is_file() or "__pycache__" in path.parts or path.name == ".DS_Store":
                continue
            result = target / path.relative_to(SOURCE)
            if result.read_bytes() != path.read_bytes():
                raise RuntimeError(f"Installed content changed: {path.relative_to(SOURCE)}")


def smoke(cli, root):
    home = root / "home"
    single, full, multi = root / "single", root / "full", root / "multi"
    blender = root / "blender"
    for project in (single, full, multi, blender):
        project.mkdir()
    (home / ".codex").mkdir(parents=True)
    # Avoid reading the developer's agent registries, Git configuration, or auth.
    env = {k: os.environ[k] for k in ("PATH", "SystemRoot", "PATHEXT", "LANG") if k in os.environ}
    env.update(HOME=str(home), USERPROFILE=str(home), CODEX_HOME=str(home/".codex"),
               CLAUDE_CONFIG_DIR=str(home/".claude"), XDG_CONFIG_HOME=str(home/".config"),
               XDG_CACHE_HOME=str(home/".cache"), APPDATA=str(home/"appdata"),
               LOCALAPPDATA=str(home/"local"), DISABLE_TELEMETRY="1", DO_NOT_TRACK="1",
               GIT_TERMINAL_PROMPT="0", GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1")
    def add(project, *args):
        return subprocess.check_output([cli, "add", str(ROOT), *args], cwd=project,
                                       env=env, timeout=90, text=True, encoding="utf-8")

    listing = add(single, "--list")
    if not NAMES or not all(n in listing for n in NAMES):
        raise RuntimeError("Incomplete skill discovery")
    add(single, "--skill", "resolve-fusion-templates", "--agent", "codex", "-y")
    check(single / ".agents/skills", ["resolve-fusion-templates"])
    add(blender, "--skill", "resolve-blender", "--agent", "codex", "-y")
    check(blender / ".agents/skills", ["resolve-blender"])
    add(full, "--agent", "codex", "-y")
    check(full / ".agents/skills", NAMES)
    group = sorted(["resolve-template-library","resolve-fusion-templates","resolve-fusion-recipes"])
    flags = [word for name in group for word in ("--skill",name)]
    add(multi, "--agent", "codebuddy", "--agent", "claude-code", *flags, "-y")
    for directory in (".codebuddy", ".claude"):
        check(multi / directory / "skills", group)
    if any(home.rglob("SKILL.md")):
        raise RuntimeError("Unexpected user-level skill installation")
    print("PASS: discovery, project-only Codex (one and all), CodeBuddy + Claude Code, user home isolation, contents")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cli", default="skills", help="Path or name of a trusted Skills CLI")
    args = parser.parse_args()
    binary = shutil.which(args.cli)
    if not binary:
        parser.error("Skills CLI missing. See DEVELOPMENT.md for npm exec usage.")
    with tempfile.TemporaryDirectory() as tmp:
        smoke(str(Path(binary).absolute()), Path(tmp))
