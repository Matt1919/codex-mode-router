"""Run opt-in fresh Codex CLI sessions. Only synthetic inputs, never commit raw logs."""
import argparse
import hashlib
import json
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SKILLS = ("wzy-mode", "wzy-pstack")


def sha(data):
    return hashlib.sha256(data).hexdigest()


def run(case, cli, dest, suite_digest):
    with tempfile.TemporaryDirectory(prefix="sample-", dir=dest) as dirname:
        folder = Path(dirname).resolve()
        for name, value in case["files"].items():
            if Path(name).name != name or not re.fullmatch(r"[\w.-]+", name):
                raise ValueError("Unexpected fixture name")
            (folder / name).write_bytes(value.encode())
        cmd = [cli, "exec", "--ephemeral", "--skip-git-repo-check",
               "--sandbox", "workspace-write", "--json", "--cd", str(folder),
               case["prompt"]]
        p = subprocess.run(cmd, cwd=folder, stdin=subprocess.DEVNULL,
                           capture_output=True, timeout=300)
        seen, events, thread, answer, complete = set(), [], "", "", False
        for line in p.stdout.decode("utf-8", "replace").splitlines():
            try:
                event = json.loads(line)
            except ValueError:
                continue
            kind = event.get("type")
            if kind == "thread.started":
                thread = event.get("thread_id", "")
            if kind == "turn.completed":
                complete = True
            if kind != "item.completed":
                continue
            item = event["item"]
            if item.get("type") == "command_execution":
                output = item.get("aggregated_output", "")
                cmd_text = item.get("command", "").replace("\\", "/")
                for skill in SKILLS:
                    if (re.search(r"^name: " + re.escape(skill) + r"\s*$", output, re.M)
                            and skill + "/SKILL.md" in cmd_text):
                        seen.add(skill)
                        events.append({"read":skill+"/SKILL.md","exit":item.get("exit_code")})
            if item.get("type") == "agent_message":
                answer = item.get("text", "")
        # Keep only named fixtures. Count other top-level files without reading them.
        observed = {}
        for name in case["files"]:
            path = folder / name
            if path.is_file() and not path.is_symlink() and path.stat().st_size < 4096:
                observed[name] = path.read_bytes().decode("utf-8", "replace")
        extra = sum(path.is_file() and path.name not in case["files"] for path in folder.iterdir())
        record = {"id":case["id"],"cases_sha256":suite_digest,
                  "thread_digest":sha(thread.encode()) if thread else "",
                  "exit":p.returncode, "completed":complete,
                  "skills":sorted(seen),"reads":events,"files":observed,
                  "extra_root_files":extra,
                  "answer_sha256":sha(answer.encode()),"answer_chars":len(answer)}
        (dest / (case["id"]+".json")).write_text(json.dumps(record,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
        # Remains private unless the operator reviews and explicitly exports an excerpt.
        (dest / (case["id"]+".txt")).write_text(answer,encoding="utf8",newline="")
        print(case["id"], "complete",complete, "route",sorted(seen), "file match",observed == case["expected"],flush=True)
        if not complete:
            print("Incomplete CLI session, inspect local environment",p.returncode,flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--suite", choices=["cases","switch"], default="cases")
    parser.add_argument("--only", nargs="+")
    args = parser.parse_args()
    source = (ROOT / (args.suite+".json")).read_bytes()
    cases = json.loads(source)
    if set(args.only or []) - {c["id"] for c in cases}:
        parser.error("Unknown case")
    cli = shutil.which("codex.exe") or shutil.which("codex")
    if not cli:
        parser.error("Codex CLI required")
    dest=args.out.resolve()
    dest.mkdir(parents=True, exist_ok=True)
    for item in cases:
        if args.only and item["id"] not in args.only:
            continue
        if (dest / (item["id"]+".json")).exists():
            parser.error("Use an empty output location to preserve existing records")
        run(item, cli, dest, sha(source))


if __name__ == "__main__":
    main()
