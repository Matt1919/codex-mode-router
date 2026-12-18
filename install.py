"""Install only the marked routing block and the two bundled skills. Dry run by default."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import sys
import tempfile
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parent
VERSION = "3.0.0"
BLOCK = re.compile(rb"(?ms)^<!-- wzy-routing:begin v[123] -->\r?\n.*?^<!-- wzy-routing:end -->(?=\r?$)")
MARKER = b"<!-- wzy-routing:"
NAMES = ("wzy-mode", "wzy-pstack")
FILES = ("AGENTS.md", "skills/wzy-mode/SKILL.md", "skills/wzy-mode/agents/openai.yaml",
         "skills/wzy-mode/scripts/check_docx.py", "skills/wzy-mode/references/deliberate.md",
         "skills/wzy-pstack/SKILL.md", "skills/wzy-pstack/agents/openai.yaml",
         "skills/wzy-pstack/references/engineering.md", "skills/wzy-pstack/references/research.md",
         "skills/wzy-pstack/references/verification.md",
         "skills/wzy-mode/references/decisions.md",
         "skills/wzy-mode/references/preferences.md",
         "skills/wzy-mode/scripts/preferences.py")


def digest(data):
    return None if data is None else hashlib.sha256(data).hexdigest()


def saved_name(name):
    # Short, flat paths work even inside long Windows sandbox TEMP directories.
    return name if name == "AGENTS.md" else digest(name.encode())[:12] + ".bak"


def read(root, name):
    path = root / name
    if not path.resolve().is_relative_to(root) or path.is_symlink():
        raise ValueError("Refusing linked or out-of-tree target: " + name)
    return path.read_bytes() if path.exists() else None


def block_for(home):
    folder = (home / "skills").as_posix()
    if any(c in folder for c in "\r\n" + chr(96)):
        raise ValueError("Unsupported home path")
    source = (ROOT / "routing.md").read_text(encoding="utf-8").strip()
    if source.count("{{SKILLS}}") != 2 or not BLOCK.fullmatch(source.encode()):
        raise ValueError("Broken routing template")
    return source.replace("{{SKILLS}}", folder).encode()


def plan(home, upgrade=False):
    if (home / "AGENTS.override.md").exists():
        raise ValueError("AGENTS.override.md exists. Reconcile global guidance before installing.")
    old = {name:read(home, name) for name in FILES}
    original = old["AGENTS.md"] or b""
    original.decode("utf-8")
    matches = list(BLOCK.finditer(original))
    if len(matches) > 1 or original.count(MARKER) != 2 * len(matches):
        raise ValueError("Unknown, duplicate or incomplete routing block")
    new = {name:(ROOT / name).read_bytes() for name in FILES[1:]}
    block = block_for(home)
    if matches:
        m = matches[0]
        new["AGENTS.md"] = original[:m.start()] + block + original[m.end():]
    else:
        if any(p.is_file() or p.is_symlink() for name in NAMES
               for p in (home / "skills" / name).rglob("*")):
            raise ValueError("Existing skills without a managed block; please inspect manually.")
        sep = b"" if not original else b"\n" if original.endswith(b"\n") else b"\n\n"
        new["AGENTS.md"] = original + sep + block + b"\n"
    if len(new["AGENTS.md"]) > 32768:
        print("Warning: check your project instruction byte limit.")
    if matches and old != new and not upgrade:
        raise ValueError("Managed files differ. Review them, then use --upgrade.")
    return old, new


def replace(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
        tmp = Path(f.name)
        f.write(data)
    try:
        os.replace(tmp, path)
    finally:
        if tmp.exists():
            tmp.unlink()


def apply(home, old, new):
    changes = [n for n in (*FILES[1:], FILES[0]) if old[n] != new[n]]
    if not changes:
        return None
    backups = home / "mode-router-backups"
    if backups.is_symlink() or not backups.resolve().is_relative_to(home):
        raise ValueError("Unexpected backup location")
    backups.mkdir(parents=True,exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ-")
    backup = Path(tempfile.mkdtemp(prefix=stamp,dir=backups))
    info = {}
    for n in changes:
        info[n] = {"before":digest(old[n]),"after":digest(new[n])}
        if old[n] is not None:
            replace(backup/saved_name(n), old[n])
    replace(backup/"manifest.json",json.dumps(info,indent=2).encode())
    written = []
    try:
        for n in changes:
            if read(home,n) != old[n]:
                raise ValueError("Concurrent change: " + n)
            if new[n] is None:
                (home/n).unlink()
            else:
                replace(home/n,new[n])
            written.append(n)
        if any(read(home,n)!=new[n] for n in FILES):
            raise ValueError("Verification failed")
    except Exception:
        for n in reversed(written):
            if read(home,n)==new[n]:
                if old[n] is None:
                    (home/n).unlink()
                else:
                    replace(home/n,old[n])
        raise
    return backup


def restore_plan(home, backup):
    if backup.parent != home / "mode-router-backups":
        raise ValueError("Choose a backup created inside this Codex home.")
    info = json.loads((backup / "manifest.json").read_text(encoding="utf-8"))
    if not info or set(info) - set(FILES):
        raise ValueError("Unknown backup contents")
    old = {n:read(home,n) for n in FILES}
    new = old.copy()
    for n,h in info.items():
        new[n] = read(backup,saved_name(n))
        if digest(old[n]) != h["after"] or digest(new[n]) != h["before"]:
            raise ValueError("Modified since installation or invalid backup: " + n)
    return old,new


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--version", action="version", version="Codex Mode Router Default " + VERSION)
    p.add_argument("--home", type=Path, default=Path(os.environ.get("CODEX_HOME") or Path.home()/".codex"))
    p.add_argument("--apply", action="store_true", help="Write listed files and create a backup")
    action=p.add_mutually_exclusive_group()
    action.add_argument("--check", action="store_true",
                        help="Check the installed block and skill files without writing")
    action.add_argument("--upgrade",action="store_true",help="Allow replacing an earlier managed version")
    action.add_argument("--restore", type=Path, help="Revert one install from the printed backup")
    args=p.parse_args()
    if args.check and args.apply:
        p.error("--check cannot be combined with --apply")
    home=args.home.expanduser().resolve()
    old,new=(restore_plan(home,args.restore.resolve()) if args.restore
             else plan(home,args.upgrade or args.check))
    changes=[n for n in FILES if old[n] != new[n]]
    if args.check:
        if changes:
            print("Missing or different:", *changes, sep="\n  ", file=sys.stderr)
            raise SystemExit(1)
        print("OK: Default", VERSION, "routing block and skill files match.")
        return
    if not changes:
        print("Already current.")
        return
    print("Changes under",home)
    for n in changes:
        print(n, digest(old[n]), "->",digest(new[n]))
    if args.apply:
        print("Backup:",apply(home,old,new))
    else:
        print("Preview only. Add --apply to write.")


if __name__=="__main__":
    try:
        main()
    except (ValueError, OSError) as exc:
        raise SystemExit("Installation stopped: " + str(exc)) from exc
