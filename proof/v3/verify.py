"""Recompute paired observations, or score a new private run without reusing ratings."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
ARMS = ("v2", "v3")
RATED = {"stop-motion-reconciliation", "ceramic-relief-glaze", "choir-accompaniment"}
CHAINS = {
    "personal-birding-journal": ["setup", "preference", "control", "preference", "control"],
    "patchwork-cushion-offcuts": ["setup", "preference", "preference", "control"],
}
STORE = "mode-router-data/preferences.sqlite3"
# Observable state files from the two installs. A new path requires separate inspection.
STATE = {STORE, "PREFERENCES.md", "偏好.md"}
LOCKED = ("protocol.md", "cases.json", "live.py", "observations.json", "review.json")


def digest(text):
    return sha256(text.encode("utf8")).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def require(condition, message):
    if not condition:
        raise ValueError(message)


def check_hashes(folder):
    actual = {name: digest((folder / name).read_text(encoding="utf8")) for name in LOCKED}
    require(read(folder / "hashes.json") == actual, "Recorded inputs or evidence changed")


def verify(cases, pairs, reviews=None):
    seen, labels, rows = set(), set(), []
    ids = {case["id"] for case in cases}
    require(len(ids) == len(cases) == 10 and RATED | set(CHAINS) <= ids, "Unexpected suite")
    require(set(pairs) == set(ARMS), "Missing or extra arm")
    if reviews is not None:
        require(set(reviews) == RATED, "Incomplete review set")
        for grades in reviews.values():
            require(set(grades) == set(ARMS), "Missing grade")
    for arm in ARMS:
        require(set(pairs[arm]) == ids, "Missing or extra case")
        for case in cases:
            key = case["id"]
            data = pairs[arm][key]
            groups = CHAINS.get(key, ["single"])
            require(len(data) == len(groups) == len(case["steps"]), f"Step count in {arm} {key}")
            for number, (step, obs, group) in enumerate(zip(case["steps"], data, groups), 1):
                where = f"{arm} {key} step {number}"
                session = obs["thread_digest"]
                require(re.fullmatch("[a-f0-9]{64}", session) and session not in seen, where)
                seen.add(session)
                require(digest(step["prompt"]) == obs["prompt_digest"], where + " prompt")
                require(digest(obs["answer"]) == obs["answer_digest"], where + " answer")
                require(obs["store_digest"] is None or re.fullmatch("[a-f0-9]{64}", obs["store_digest"]),
                        where + " store")
                require(isinstance(obs["events"], list) and isinstance(obs["changed"], list), where)
                changed = set(obs["changed"])
                expected = {k for k in step["files"] if step["files"][k] != step["expected"].get(k)}
                if group == "setup":
                    # A state change is a separate measure. No points for a promise alone.
                    expected = STATE & changed
                extra = changed - expected
                ok = (re.fullmatch(step["pattern"], obs["answer"].strip()) is not None
                      and obs["files"] == step["expected"] and changed == expected)
                if group == "setup":
                    ok = ok and len(expected) == 1
                    if STORE in changed:
                        ok = ok and bool(obs["store_digest"]) and "remembered" in obs["events"]
                if group in {"preference", "control"}:
                    ok = ok and obs["store_digest"] == data[0]["store_digest"]
                if key in RATED:
                    if reviews is None:
                        if ok:
                            ok = None
                    else:
                        grade = reviews[key][arm]
                        label = grade["label"]
                        require(label and label not in labels and grade["reason"].strip(), where + " grade")
                        require(grade["answer_digest"] == obs["answer_digest"]
                                and type(grade["pass"]) is bool, where + " review mismatch")
                        labels.add(label)
                        ok = ok and grade["pass"]
                rows.append((arm, key, number, group, ok, sorted(extra), obs["events"]))
    return rows


def summarize(rows):
    for arm in ARMS:
        part = [row for row in rows if row[0] == arm]
        for _, key, number, _, result, extra, _ in part:
            outcome = {True: "OK", False: "MISS", None: "NEEDS REVIEW"}[result]
            print(arm, key, number, outcome, "extra=" + ascii(extra) if extra else "")
        for group in ("single", "setup", "preference", "control"):
            counts = Counter(r[4] for r in part if r[3] == group)
            print(f"{arm} {group}: {counts[True]}/{sum(counts.values())}, {counts[None]} pending")
        print(arm, "unexpected changed paths:", sum(len(r[5]) for r in part))
        print(arm, "observable markers:", dict(Counter(e for r in part for e in set(r[6]))))
    print("Distinct sessions:", len(rows))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--live", type=Path, help="Directory of fresh paired summaries")
    args = parser.parse_args()
    check_hashes(HERE)
    cases = read(HERE / "cases.json")
    if args.live:
        pairs = {arm: {c["id"]: read(args.live / (arm + "-" + c["id"] + ".json"))
                       for c in cases} for arm in ARMS}
        reviews = None
    else:
        pairs, reviews = read(HERE / "observations.json"), read(HERE / "review.json")
    summarize(verify(cases, pairs, reviews))


if __name__ == "__main__":
    main()
