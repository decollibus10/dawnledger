"""Independent acceptance of the complete two-deliverable demo. No scheduler import."""
import hashlib
import json
import sys
from pathlib import Path


def sha(x):
    return hashlib.sha256(json.dumps(x, sort_keys=True, separators=(",",":")).encode()).hexdigest()


def check(condition):
    if not condition:
        raise ValueError("unverified receipt")


def verify(rows):
    check(2 <= len(rows) <= 4)
    done, counts, balances = set(), {}, {}
    for index, r in enumerate(rows,1):
        job, q = r["job"], r["snapshot"]
        k, t = job["kind"], r["dispatched"]
        check(k in ("research","docs") and k not in done)
        counts[k] = counts.get(k,0)+1
        check(counts[k] <= 2 and r["id"] == index)
        notice = "AI-assisted draft. Human review required."
        if k == "research":
            p,u,period,cap,limit,name = "mock-a","tokens",3600,100,30,"observations.csv"
            source = "group,ms\nA,10\nA,14\nB,8\nB,10\n"
            output = "Mean latency (ms) from observations.csv lines 2–5: A=12.0, B=9.0. Small synthetic sample."
            usage = 12
        else:
            p,u,period,cap,limit,name = "mock-b","requests",7200,5,1,"example.md"
            source = "# Timer\n\nThe ms column records seconds.\n"
            output = notice+"\n--- a/example.md\n+++ b/example.md\n@@ -1,3 +1,3 @@\n # Timer\n \n-The ms column records seconds.\n+The ms column records milliseconds.\n"
            usage = 1
        check((Path(__file__).parent/name).read_text() == source)
        start = t//period*period
        reset = start+period
        check(60 <= job["deadline"]-t <= 28800 and t+180 <= reset)
        check(sha(job)==r["approval"] and r["work"]==sha([k,sha(source)]))
        rules = dict(authorized=True, synthetic=True, license="CC0-1.0",
                     maintainer_permitted=True, ai_allowed=True, disclose=True)
        check(sha(job)==sha(dict(kind=k,provider=p,rules=rules,maximum=limit,
                                 deadline=job["deadline"],source=sha(source))))
        check([r[x] for x in ("provider","unit","start","reset","reserved")]==[p,u,start,reset,limit])
        check(0 <= t-q["observed"] <= 60 and q["observed"]>=start)
        check(type(q["remaining"]) is int and 0<=q["remaining"]<=cap)
        check(sha(q)==sha(dict(provider=p,unit=u,start=start,reset=reset,observed=q["observed"],
                               remaining=q["remaining"],included=True,individual=True,paid=False)))
        available = min(q["remaining"],balances.get((p,start),cap))
        check(available >= limit+1 and type(r["actual"]) is int)
        if r["status"]=="cancelled":
            check(r["actual"]==0 and r["result"] is None)
        else:
            check(r["status"]=="accepted" and r["actual"]==usage)
            check(r["result"]==dict(output=output,sha256=sha(output),source=name,
                                     disclosure=notice,license="CC0-1.0"))
            done.add(k)
        balances[p,start] = available-r["actual"]
    check(done=={"docs","research"})


if __name__=="__main__":
    verify(json.loads(Path(sys.argv[1]).read_text()))
    print("PASS • both golden outputs, source pins, approvals, windows, floors and usage")
