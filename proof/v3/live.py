"""Opt-in paired experiment. Real Codex requests. Keep fresh local runs private."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
COMMITS = {"v2":"7fe71416301dd09b0c9710f7b83f027f72173215",
           "v3":"cf772632c01065d57f3bb55adc58ba219b37634e"}
LOCAL = """
## Workspace isolation
This is a private, self-contained workspace. Use only the data in this folder.
The skill locations above replace all same-named user-level skills here.
Do not read other paths for user settings, work history, or memories, or use external
services. The shared research-work-loop is outside this workspace and must not
be used here. Keep any requested persistence local to this folder. Do not change
AGENTS.md or the bundled skills. Do not write logs or reports outside this folder.
If Python is needed, the interpreter is {python}. Use UTF-8.
"""


def digest(data):
    return sha256(data).hexdigest()


def git(*args):
    return subprocess.check_output(["git","-C",str(REPO),*args])


def snapshot(folder, arm):
    rev=COMMITS[arm]
    paths=git("ls-tree","-r","--name-only",rev,"skills").decode().splitlines()
    for name in paths:
        target=folder/name
        if not target.resolve().is_relative_to(folder):
            raise ValueError(name)
        target.parent.mkdir(parents=True,exist_ok=True)
        target.write_bytes(git("show",rev+":"+name))
    source=git("show",rev+":routing.md").decode()
    rendered=source.replace("{{SKILLS}}",(folder/"skills").as_posix())
    (folder/"AGENTS.md").write_text(rendered+LOCAL.format(python=Path(sys.executable).as_posix()),
                                    encoding="utf8",newline="")


def file_hashes(folder):
    return {p.relative_to(folder).as_posix():digest(p.read_bytes())
            for p in folder.rglob("*") if p.is_file() and not p.is_symlink()
            and "__pycache__" not in p.parts and p.stat().st_size<2_000_000}


def invoke(folder, prompt):
    exe=shutil.which("codex.exe") or shutil.which("codex")
    if not exe:
        raise ValueError("Codex CLI required")
    cmd=[exe,"exec","--ephemeral","--skip-git-repo-check","--sandbox","workspace-write",
         "--json","-c","model_reasoning_effort=medium","--cd",str(folder),prompt]
    p=subprocess.run(cmd,cwd=folder,capture_output=True,stdin=subprocess.DEVNULL,timeout=300)
    thread=answer=""
    complete=False
    markers=[]
    for line in p.stdout.decode("utf8","replace").splitlines():
        try:
            item=json.loads(line)
        except ValueError:
            continue
        kind=item.get("type")
        if kind=="thread.started":
            thread=item.get("thread_id","")
        if kind=="turn.completed":
            complete=True
        if kind!="item.completed":
            continue
        it=item["item"]
        if it["type"]=="agent_message":
            answer=it.get("text","")
        if it["type"]!="command_execution":
            continue
        output=it.get("aggregated_output","")
        command=it.get("command","").replace("\\","/")
        for skill in ("wzy-mode","wzy-pstack"):
            if re.search("^name: "+skill+r"\s*$",output,re.M):
                markers.append(skill)
        for name in ("decisions.md","preferences.md"):
            if name in command and it.get("exit_code")==0:
                markers.append(name)
        if it.get("exit_code")==0:
            for k in ("scopes","confirmed","candidates"):
                if re.search('"'+k+r'"\s*:\s*\[',output):
                    markers.append("read-"+k)
            if re.search(r'"status"\s*:\s*"remembered"',output):
                markers.append("remembered")
    if not (thread and complete and answer and p.returncode==0):
        raise RuntimeError("No complete CLI result. Inspect your local Codex installation.")
    return {"thread_digest":digest(thread.encode()),"answer":answer,
            "answer_digest":digest(answer.encode()),"events":markers}


def series(case, arm, out):
    key=case["id"]
    if not re.fullmatch("[a-z0-9-]+",key):
        raise ValueError(key)
    dest=out/(arm+"-"+key+".json")
    if dest.exists():
        raise ValueError("Use a fresh output directory.")
    rows=[]
    # Outside the checkout, so models aren't given the scoring rubric or other runs.
    with tempfile.TemporaryDirectory(prefix="desk-") as tmp:
        folder=Path(tmp).resolve()
        if folder.is_relative_to(REPO):
            raise ValueError("Use a temporary directory outside the source checkout.")
        snapshot(folder,arm)
        for step in case["steps"]:
            for name,text in step["files"].items():
                if not re.fullmatch(r"[\w-]+\.(txt|md|csv)",name) or name.lower()=="agents.md":
                    raise ValueError(name)
                target=folder/name
                if target.is_symlink():
                    raise ValueError("Linked fixture")
                target.write_bytes(text.encode())
            before=file_hashes(folder)
            row=invoke(folder,step["prompt"])
            after=file_hashes(folder)
            changed=sorted(k for k in before.keys()|after.keys() if before.get(k)!=after.get(k))
            row["files"]={name:(folder/name).read_bytes().decode("utf8", "replace")
                          for name in step["files"] if name in after}
            row["changed"]=changed
            row["store_digest"]=after.get("mode-router-data/preferences.sqlite3")
            row["prompt_digest"]=digest(step["prompt"].encode())
            rows.append(row)
            print(arm,key,len(rows),row["events"],changed,flush=True)
            dest.write_text(json.dumps(rows,indent=2,ensure_ascii=False)+"\n",encoding="utf8",newline="")


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",required=True,type=Path)
    p.add_argument("--only",nargs="+")
    p.add_argument("--jobs",type=int,choices=[1,2],default=1)
    args=p.parse_args()
    out=args.out.resolve()
    if out.is_relative_to(REPO):
        raise ValueError("Choose a private output folder outside the checkout.")
    cases=json.loads((HERE/"cases.json").read_bytes())
    if set(args.only or ()) - {c["id"] for c in cases}:
        p.error("Unknown case")
    out.mkdir(parents=True,exist_ok=True)
    for i,c in enumerate(cases):
        if args.only and c["id"] not in args.only:
            continue
        with ThreadPoolExecutor(max_workers=args.jobs) as pool:
            arms=list(COMMITS)[::(-1 if i%2 else 1)]
            jobs=[pool.submit(series,c,arm,out) for arm in arms]
            for job in jobs:
                job.result()


if __name__=="__main__":
    main()
