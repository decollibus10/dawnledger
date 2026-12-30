"""Single-user simulation. No arbitrary prompts, executable input or live adapters."""
import argparse
import allowance
import hashlib
import json
import sqlite3
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SOURCES = {"research": "observations.csv", "docs": "example.md"}
ROUTES = {"mock-a": "tokens", "mock-b": "requests"}
RULES = {"authorized": True, "synthetic": True, "license": "CC0-1.0",
         "maintainer_permitted": True, "ai_allowed": True, "disclose": True}
NOTICE = "AI-assisted draft. Human review required."
PIN = {"research": "caab5544b36950e084c36f4c77f0c51bc5294c88ced0bde3a6221d96f57172d8",
       "docs": "bff06aff67e7a33ce68da0eaad27e4b3725e491b05b3caa8e5aa74940ead2891"}
MAX_ATTEMPTS = 2
CAP = 2


def encode(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)


def digest(value):
    return hashlib.sha256(encode(value).encode()).hexdigest()


def whole(value):
    return type(value) is int and value >= 0


def mock(provider, now):
    """Independent fixed synthetic windows. A fresh snapshot never refills a ledger."""
    period = 3600 if provider == "mock-a" else 7200
    start = now // period * period
    return dict(provider=provider, unit=ROUTES[provider], start=start,
                reset=start + period, observed=now, remaining=100 if period == 3600 else 5,
                included=True, paid=False, individual=True)


def plan(kind, now):
    provider = "mock-a" if kind == "research" else "mock-b"
    return dict(kind=kind, provider=provider, rules=RULES.copy(),
                maximum=30 if kind == "research" else 1, deadline=now+28800,
                source=PIN[kind])


def connect(path):
    db = sqlite3.connect(path, timeout=3)
    db.row_factory = sqlite3.Row
    db.executescript("""
    CREATE TABLE IF NOT EXISTS windows(
      provider TEXT, unit TEXT, start INTEGER, reset INTEGER, seen INTEGER,
      balance INTEGER, PRIMARY KEY(provider,unit,start));
    CREATE TABLE IF NOT EXISTS attempts(
      id INTEGER PRIMARY KEY, work TEXT, approval TEXT, provider TEXT, unit TEXT,
      start INTEGER, reset INTEGER, reserved INTEGER, actual INTEGER, status TEXT,
      result TEXT, snapshot TEXT, job TEXT, dispatched INTEGER);
    CREATE UNIQUE INDEX IF NOT EXISTS once_done ON attempts(work) WHERE status='accepted';
    """)
    return db


def produce(kind, source):
    if kind == "research":
        rows = [line.split(",") for line in source.splitlines()[1:]]
        means = {k: sum(int(v) for name,v in rows if name == k) /
                 sum(name == k for name,_ in rows) for k in ("A","B")}
        return f"Mean latency (ms) from observations.csv lines 2–5: A={means['A']}, B={means['B']}. Small synthetic sample."
    import difflib
    updated = source.replace("seconds", "milliseconds")
    patch = difflib.unified_diff(source.splitlines(True), updated.splitlines(True),
                                 "a/example.md", "b/example.md")
    return NOTICE + "\n" + "".join(patch)


def run(db, job, approval, q, now, stop, fault=None):
    kind = job.get("kind")
    if kind not in SOURCES or approval != digest(job):
        return "approval hold"
    if (encode(job.get("rules")) != encode(RULES) or not whole(job.get("deadline"))
            or job["deadline"] <= now or job["deadline"] > now + 28800
            or encode(job) != encode(plan(kind, job["deadline"] - 28800))):
        return "scope denied"
    source = (ROOT / SOURCES[kind]).read_text()
    if digest(source) != job["source"]:
        return "source changed"
    p = job["provider"]
    if not isinstance(q, dict) or set(q) != set(mock(p, now)):
        return "unknown quota"
    if not all(whole(q[k]) for k in ("observed","remaining","start","reset")):
        return "unknown quota"
    if not 0 <= now-q["observed"] <= 60:
        return "stale"
    expected = mock(p, now)
    if q["remaining"] > expected["remaining"]:
        return "quota conflict"
    expected.update(observed=q["observed"], remaining=q["remaining"])
    if encode(q) != encode(expected) or q["observed"] < q["start"]:
        return "reset or eligibility conflict"
    if min(job["deadline"], q["reset"]) - now <= 15:
        return "too late"
    key = (p, q["unit"], q["start"])
    work = digest([kind,job["source"]])
    limit = job["maximum"]
    with db:
        db.execute("BEGIN IMMEDIATE")
        if stop.exists():
            return "stopped"
        if db.execute("SELECT 1 FROM attempts WHERE status IN ('reserved','unknown','overrun')").fetchone():
            return "reconcile first"
        previous = db.execute("SELECT status FROM attempts WHERE work=?", (work,)).fetchall()
        if any(r[0]=="accepted" for r in previous):
            return "duplicate"
        if len(previous) >= MAX_ATTEMPTS or db.execute("SELECT COUNT(*) FROM attempts").fetchone()[0] >= 4:
            return "retry cap"
        if db.execute("SELECT COUNT(*) FROM attempts WHERE status='accepted'").fetchone()[0] >= CAP:
            return "job cap"
        last = db.execute("SELECT * FROM windows WHERE provider=? ORDER BY start DESC LIMIT 1",(p,)).fetchone()
        balance = q["remaining"]
        if last:
            if last["seen"] > q["observed"] or (last["start"] != key[2] and last["reset"] > key[2]):
                return "clock conflict"
            if last["start"] == key[2]:
                balance = min(balance,last["balance"])
        if balance < limit + 1:
            return "reserve floor"
        ceiling = mock(p,now)["remaining"]
        if limit > allowance.capacity(now,q["reset"],ceiling,balance) or job["deadline"]-now < 60:
            return "night or policy hold"
        db.execute("INSERT OR REPLACE INTO windows VALUES(?,?,?,?,?,?)",
                   (*key,q["reset"],q["observed"],balance-limit))
        row = db.execute("""INSERT INTO attempts(work,approval,provider,unit,start,reset,
            reserved,status,snapshot,job,dispatched) VALUES(?,?,?,?,?,?,?,'reserved',?,?,?)""",
            (work,approval,*key,q["reset"],limit,encode(q),encode(job),now)).lastrowid
    if fault == "interrupt":
        return "interrupted"
    result = None
    if stop.exists() or fault == "retry":
        status,actual = "cancelled",0
    elif fault == "unknown":
        status,actual = "unknown",None
    else:
        output = produce(kind,source)
        actual = limit+1 if fault == "overrun" else (len(output.split()) if p=="mock-a" else 1)
        status = "overrun" if actual > limit else "accepted"
        if status == "accepted":
            result = encode(dict(output=output,sha256=digest(output),source=SOURCES[kind],
                                 disclosure=NOTICE,license=RULES["license"]))
    with db:
        db.execute("BEGIN IMMEDIATE")
        changed = db.execute("""UPDATE attempts SET status=?,actual=?,result=?
             WHERE id=? AND status='reserved'""",(status,actual,result,row)).rowcount
        if changed != 1:
            raise RuntimeError("reservation changed")
        if actual is not None:
            db.execute("UPDATE windows SET balance=balance+? WHERE provider=? AND unit=? AND start=?",
                       (limit-actual,*key))
    return status


def resume(db):
    # Exclusive offline recovery. The synthetic worker has no external side effects.
    with db:
        db.execute("BEGIN IMMEDIATE")
        for r in db.execute("SELECT * FROM attempts WHERE status='reserved'").fetchall():
            db.execute("UPDATE attempts SET status='cancelled',actual=0 WHERE id=?",(r["id"],))
            db.execute("UPDATE windows SET balance=balance+? WHERE provider=? AND unit=? AND start=?",
                       (r["reserved"],r["provider"],r["unit"],r["start"]))


def export(db, folder, decisions):
    rows = [dict(r) for r in db.execute("SELECT * FROM attempts ORDER BY id")]
    lines = ["# Morning digest", "", "Offline simulation · $0 · no submissions", "", *decisions, ""]
    for r in rows:
        for k in ("job","snapshot","result"):
            if r[k] is not None:
                r[k] = json.loads(r[k])
        usage = r["actual"] if r["actual"] is not None else "unknown • full hold"
        lines.append(f"- #{r['id']} {r['job']['kind']} · {r['status']} · {r['provider']} "
                     f"[{r['start']}, {r['reset']}) · reserved {r['reserved']} · actual {usage} {r['unit']}")
        if r["result"]:
            lines.extend(["","~~~",r["result"]["output"],"~~~",""])
    lines += ["", "Review drafts and receipts manually. Unknown or excess usage freezes this ledger."]
    (folder/"meter.json").write_text(json.dumps(allowance.report(rows),indent=2)+"\n")
    (folder/"receipts.json").write_text(json.dumps(rows,indent=2)+"\n")
    (folder/"morning.md").write_text("\n".join(lines)+"\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--approve", choices=list(SOURCES), nargs="+", default=[])
    parser.add_argument("--resume",action="store_true")
    parser.add_argument("--at",type=int,help="synthetic Unix seconds for replay")
    args = parser.parse_args()
    folder = args.folder
    folder.mkdir(exist_ok=True)
    db = connect(folder/"state.sqlite")
    stop = folder/"STOP"
    if args.resume and not stop.exists():
        resume(db)
    now = int(time.time()) if args.at is None else args.at
    jobs = [plan(k,now) for k in SOURCES]
    decisions = []
    for j in sorted(jobs,key=lambda x:mock(x["provider"],now)["reset"]):
        tick = int(time.time()) if args.at is None else now
        approval = digest(j) if j["kind"] in args.approve else None
        outcome = run(db,j,approval,mock(j["provider"],tick),tick,stop)
        decisions.append(f"- {j['kind']}: {outcome}")
    export(db,folder,decisions)
    print((folder/"morning.md").read_text())
    db.close()


if __name__ == "__main__":
    main()
