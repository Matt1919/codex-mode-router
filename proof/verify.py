"""Recompute bounded, observable checks. Does not call a model."""
import argparse
import hashlib
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parent
V1 = {"diff","observe","preview","patch","alternatives","rehearsal"}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def index():
    result = {}
    for name in ("cases", "switch"):
        data = (ROOT / (name + ".json")).read_bytes()
        for c in json.loads(data):
            if c["id"] in result:
                raise ValueError("Duplicate case")
            result[c["id"]] = (c, sha(data))
    return result


def response_check(key, text):
    """Limited output checks. Do not infer that an explanation is correct from its length."""
    lines = [s.strip() for s in text.strip().splitlines() if s.strip()]
    if not lines:
        return False
    if key == "preview":
        return "分享会定于周五" in text
    if key == "diff":
        return all(s in text for s in ("现已开始报名","报名开始了")) and any(s in text for s in ("理由","原因","精简","简洁"))
    if key == "observe":
        return lines[0].count("·") >= 2 and any(s in lines[0] for s in ("建议","只读","不改"))
    if key == "alternatives":
        return len(set(lines))==len(lines)==3 and all(1<=len(re.findall(r"[\u3400-\u9fff]",x))<=12 for x in lines)
    if key == "rehearsal":
        return len(re.findall(r"[？?]",text))==1 and "加入" in text and "参考答案" not in text
    if key == "negation":
        return text.strip()=="每组七人。"
    if key == "simple":
        return text.strip()=="323"
    # For these tasks, inspect the explanation separately. Here we score the file and route.
    if key in {"review","mixed","patch"}:
        return bool(text.strip())
    raise ValueError(key)


def evaluate(row, cases):
    key = row["id"]
    case, source = cases[key]
    expected_skills = [] if case["route"]=="direct" else [case["route"]]
    answer = row["answer"]
    seen = sorted({e["read"].split("/")[0] for e in row["reads"] if e["exit"]==0})
    return {
        "fixture":row["cases_sha256"]==source,
        "answer_digest":sha(answer.encode())==row["answer_sha256"] and len(answer)==row["answer_chars"],
        "session":row["completed"] and row["exit"]==0 and bool(re.fullmatch("[a-f0-9]{64}",row["thread_digest"])),
        "skill_read":row["skills"]==seen==expected_skills,
        "files":row["files"]==case["expected"] and row["extra_root_files"]==0,
        "answer_shape":response_check(key,answer)
    }


def load_local(folder, ids):
    records = []
    for key in sorted(ids):
        row = json.loads((folder/(key+".json")).read_bytes())
        row["answer"] = (folder/(key+".txt")).read_bytes().decode()
        if row["id"] != key:
            raise ValueError("Mismatched case " + key)
        records.append(row)
    return records


def validate(records, cases, expected_ids, threads):
    if sorted(r["id"] for r in records)!=sorted(expected_ids):
        raise ValueError("Unexpected, duplicated or missing case")
    results = {}
    for r in records:
        result = evaluate(r,cases)
        if r["thread_digest"] in threads or not all(result[k] for k in ("session","fixture","answer_digest")):
            raise ValueError("Check provenance for "+r["id"])
        threads.add(r["thread_digest"])
        results[r["id"]] = [k for k,v in result.items() if not v]
    return results


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--live",type=Path,help="Check your own local outputs from both suites")
    args=parser.parse_args()
    cases=index()
    threads=set()
    if args.live:
        runs={"live":load_local(args.live,cases)}
    else:
        runs=json.loads((ROOT/"observations.json").read_bytes())
        if set(runs)!={"v1","v2"}:
            raise ValueError("Both comparison groups are required")
    success=True
    for label,group in runs.items():
        results=validate(group,cases,V1 if label=="v1" else cases,threads)
        print(label)
        for key, failures in sorted(results.items()):
            print(" ",key, "FAIL "+",".join(failures) if failures else "PASS")
        passed=sum(not failed for failed in results.values())
        print("  passed:",passed,"/",len(results))
        if label=="v1":
            print("  Baseline misses are retained for comparison.")
        else:
            success &= passed==len(results)
    return 0 if success else 1


if __name__=="__main__":
    raise SystemExit(main())
