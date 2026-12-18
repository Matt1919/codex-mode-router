"""Private, scoped decision defaults. Standard library only. No network or transcript scraping."""
import argparse
from contextlib import closing
import hashlib
import json
from pathlib import Path
import re
import sqlite3
import sys
import time
import unicodedata

DAY = 86400
WRITE = {"remember", "observe", "forget"}


def local_store():
    home = Path(__file__).resolve().parents[3]
    if (home / "install.py").is_file() or (home / ".git").exists():
        raise ValueError("Run the installed script, not a repository copy.")
    folder = home / "mode-router-data"
    db = folder / "preferences.sqlite3"
    if folder.is_symlink() or db.is_symlink() or not db.resolve().is_relative_to(home):
        raise ValueError("Unexpected profile location")
    return db


def normal(s, *, label=False):
    s = unicodedata.normalize("NFKC", s).strip()
    if not s or len(s) > (48 if label else 180) or any(not c.isprintable() for c in s):
        raise ValueError("Use a short, single-line label or preference.")
    if label:
        s = " ".join(s.casefold().split())
        if not re.fullmatch(r"[\w .-]+",s) or not re.search(r"\w",s):
            raise ValueError("Use plain words for labels.")
    return s


def arguments(argv):
    parser = argparse.ArgumentParser(description=__doc__)
    subs = parser.add_subparsers(dest="action",required=True)
    for action in ("scopes","show","recall","remember","observe","forget"):
        sub = subs.add_parser(action)
        if action=="show":
            sub.add_argument("scope",nargs="?")
        elif action!="scopes":
            sub.add_argument("scope")
        if action in WRITE:
            sub.add_argument("key")
        if action in {"remember","observe"}:
            sub.add_argument("value")
        if action in {"remember","forget"}:
            sub.add_argument("--explicit",action="store_true",required=True)
        if action=="observe":
            sub.add_argument("--event",required=True)
        if action=="remember":
            sub.add_argument("--days",type=int)
    args=parser.parse_args(argv)
    for name in ("scope","key","value","event"):
        if getattr(args,name,None) is not None:
            setattr(args,name,normal(getattr(args,name),label=name in ("scope","key")))
    if getattr(args,"days",None) is not None and not 1 <= args.days <= 3650:
        raise ValueError("Use 1..3650 days or omit --days.")
    return args


def write(conn, a, now):
    conn.execute("PRAGMA secure_delete=ON")
    conn.execute("BEGIN IMMEDIATE")
    conn.execute("""CREATE TABLE IF NOT EXISTS defaults(
        scope TEXT, k TEXT, v TEXT, updated INTEGER, expires INTEGER,
        PRIMARY KEY(scope,k))""")
    conn.execute("""CREATE TABLE IF NOT EXISTS signals(
        scope TEXT, k TEXT, v TEXT, event_hash TEXT, expires INTEGER,
        PRIMARY KEY(scope,k,event_hash))""")
    for table in ("defaults","signals"):
        conn.execute(f"DELETE FROM {table} WHERE expires<=?", (now,))
    pair=(a.scope,a.key)
    if a.action=="observe":
        event_hash=hashlib.sha256(a.event.encode()).hexdigest()
        conn.execute("INSERT OR IGNORE INTO signals VALUES(?,?,?,?,?)",
                     (*pair,a.value,event_hash,now+30*DAY))
        count=conn.execute("SELECT count(*) FROM signals WHERE scope=? AND k=? AND v=?",
                           (*pair,a.value)).fetchone()[0]
        return {"status":"candidate","observations":count,"can_ask":count>=2}
    removed=conn.execute("DELETE FROM signals WHERE scope=? AND k=?",pair).rowcount
    if a.action=="forget":
        removed+=conn.execute("DELETE FROM defaults WHERE scope=? AND k=?",pair).rowcount
        return {"status":"forgotten" if removed else "absent"}
    until=now+a.days*DAY if a.days else None
    conn.execute("INSERT OR REPLACE INTO defaults VALUES(?,?,?,?,?)",(*pair,a.value,now,until))
    return {"status":"remembered","scope":a.scope,"key":a.key,"expires_unix":until}


def query(conn,a,now):
    if a.action=="scopes":
        rows=conn.execute("SELECT DISTINCT scope FROM defaults WHERE expires IS NULL OR expires>? ORDER BY scope",(now,))
        return {"scopes":[r[0] for r in rows]}
    where=" WHERE (expires IS NULL OR expires>?)"
    values=[now]
    if a.action=="recall":
        where+=" AND scope IN ('global',?)"
        values.append(a.scope)
    elif a.scope is not None:
        where+=" AND scope=?"
        values.append(a.scope)
    rows=conn.execute("SELECT scope,k AS key,v AS value,updated,expires AS expires_unix FROM defaults"
                      +where+" ORDER BY (scope='global') DESC,scope,k",values)
    confirmed=[dict(r) for r in rows]
    if a.action=="recall":
        return {"confirmed":list({r["key"]:r for r in confirmed}.values())}
    signals=conn.execute("SELECT scope,k AS key,v AS value,COUNT(*) AS observations FROM signals"
                         +where+" GROUP BY scope,k,v ORDER BY scope,k,v",values)
    return {"confirmed":confirmed,"candidates":[dict(r) for r in signals]}


def run(argv, db=None, now=None):
    a=arguments(argv)
    db=local_store() if db is None else Path(db)
    now=int(time.time()) if now is None else now
    if not db.exists() and a.action not in {"remember","observe"}:
        return {"scopes":{"scopes":[]},"recall":{"confirmed":[]},
                "show":{"confirmed":[],"candidates":[]},"forget":{"status":"absent"}}[a.action]
    if a.action in WRITE:
        db.parent.mkdir(parents=True,exist_ok=True,mode=0o700)
        if not db.exists():
            db.touch(mode=0o600,exist_ok=True)
        with closing(sqlite3.connect(db,timeout=5)) as conn, conn:
            result=write(conn,a,now)
        return result
    with closing(sqlite3.connect(db.resolve().as_uri()+"?mode=ro",uri=True,timeout=5)) as conn:
        conn.row_factory=sqlite3.Row
        return query(conn,a,now)


if __name__=="__main__":
    try:
        print(json.dumps(run(sys.argv[1:]),ensure_ascii=False))
    except (OSError,ValueError,sqlite3.Error) as err:
        print(json.dumps({"status":"not_completed","reason":str(err)}),file=sys.stderr)
        sys.exit(1)
