import json
import tempfile
import unittest
from pathlib import Path

import dawn as d
import oneroom as o
from verify import verify


class Scheduler(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.stop = self.root/"STOP"
        self.db = d.connect(self.root/"test.db")
        self.addCleanup(self.db.close)
        self.t = 1798516900
        self.j = d.plan("research", self.t)
        self.q = d.mock("mock-a",self.t)

    def go(self, fault=None):
        return d.run(self.db,self.j,d.digest(self.j),self.q,self.t,self.stop,fault)

    def test_daytime(self):
        self.t += 43200
        self.j = d.plan("research", self.t)
        self.q = d.mock("mock-a",self.t)
        self.assertEqual(self.go(),"night or policy hold")

    def test_stale(self):
        self.q["observed"] -= 61
        self.assertEqual(self.go(),"stale")

    def test_conflict(self):
        for k,v in [("reset",self.t+800),("paid",True),("individual",False),
                    ("included",False),("unit","requests"),("provider","real")]:
            self.q = dict(d.mock("mock-a",self.t),**{k:v})
            self.assertEqual(self.go(),"reset or eligibility conflict")

    def test_unknown_quota(self):
        self.q["remaining"] = None
        self.assertEqual(self.go(),"unknown quota")

    def test_floor_and_reset(self):
        self.q["remaining"] = 30
        self.assertEqual(self.go(),"reserve floor")
        self.t = self.q["reset"]-15
        self.q = d.mock("mock-a",self.t)
        self.assertEqual(self.go(),"too late")
        self.t += 15
        self.assertEqual(self.go(),"reset or eligibility conflict")
        self.q = d.mock("mock-a",self.t)
        self.assertEqual(self.go(),"accepted")

    def test_overrun(self):
        self.assertEqual(self.go("overrun"),"overrun")
        self.assertEqual(self.go(),"reconcile first")
        self.assertEqual(self.db.execute("SELECT actual FROM attempts").fetchone()[0],31)

    def test_unknown_cost(self):
        self.assertEqual(self.go("unknown"),"unknown")
        d.resume(self.db)
        self.assertEqual(self.go(),"reconcile first")
        self.assertEqual(self.db.execute("SELECT balance FROM windows").fetchone()[0],70)
        self.assertIsNone(self.db.execute("SELECT actual FROM attempts").fetchone()[0])

    def test_interrupt_restart(self):
        self.assertEqual(self.go("interrupt"),"interrupted")
        with d.connect(self.root/"test.db") as other:
            self.assertEqual(d.run(other,self.j,d.digest(self.j),self.q,self.t,self.stop),"reconcile first")
            d.resume(other)
            d.resume(other)
        other.close()
        self.assertEqual(self.go(),"accepted")
        self.assertEqual(self.db.execute("SELECT balance FROM windows").fetchone()[0],88)

    def test_duplicate_docs(self):
        self.j = d.plan("docs",self.t)
        self.q = d.mock("mock-b",self.t)
        self.assertEqual(self.go(),"accepted")
        self.t += 7200
        self.j = d.plan("docs",self.t)
        self.q = d.mock("mock-b",self.t)
        self.assertEqual(self.go(),"duplicate")

    def test_maintainer(self):
        for key in d.RULES:
            self.j["rules"] = dict(d.RULES,**{key:False})
            self.assertEqual(self.go(),"scope denied")

    def test_approval(self):
        self.assertEqual(d.run(self.db,self.j,None,self.q,self.t,self.stop),"approval hold")
        self.j["prompt"] = "arbitrary"
        self.assertEqual(self.go(),"scope denied")

    def test_safe_stop(self):
        self.stop.touch()
        self.assertEqual(self.go(),"stopped")
        self.assertEqual(self.db.execute("SELECT count(*) FROM attempts").fetchone()[0],0)

    def test_retry_limit(self):
        self.assertEqual(self.go("retry"),"cancelled")
        self.assertEqual(self.go("retry"),"cancelled")
        self.assertEqual(self.go(),"retry cap")

    def test_independent_acceptance(self):
        self.go()
        self.j = d.plan("docs",self.t)
        self.q = d.mock("mock-b",self.t)
        self.go()
        d.export(self.db,self.root,[])
        rows = json.loads((self.root/"receipts.json").read_text())
        verify(rows)
        rows[0]["result"]["output"]="wrong"
        rows[0]["result"]["sha256"]=d.digest("wrong")
        self.assertRaises(ValueError,verify,rows)


class Discovery(unittest.TestCase):
    def setUp(self):
        self.c = dict(allow_discovery=True,fallback="OneRoom")
        self.r = dict(checked=1000,issue=o.ISSUE,scope="roomie/test_harness.py",
                      id="R9-A",open=True,listed=True,public=True,unclaimed=True,
                      no_overlap=True,undisputed=True,rules_current=True)

    def test_favorite(self):
        self.assertIsNone(o.suggest(dict(self.c,favorite="other"),self.r,1001))

    def test_opt_in(self):
        result = o.suggest(self.c,self.r,1001)
        self.assertEqual(result["candidate"],"R9-A")
        self.assertFalse(result["assigned"] or result["edit"] or result["submit"])

    def test_opt_out(self):
        for c in [{},dict(self.c,allow_discovery=False),dict(self.c,fallback=None)]:
            self.assertIsNone(o.suggest(c,self.r,1001))

    def test_unavailable_closed_duplicate_scope_stale(self):
        self.assertIsNone(o.suggest(self.c,None,1001))
        for k,v in dict(open=False,listed=False,no_overlap=False,scope="other",public=False,
                        rules_current=False,checked=600,unclaimed=False,id="unknown").items():
            self.assertIsNone(o.suggest(self.c,dict(self.r,**{k:v}),1001),k)

    def test_locales(self):
        for tag in ["es-MX","fr","pt","de","zh-Hans","ja","ar","hi","xx"]:
            self.assertEqual(o.invitation(tag)["policy"],o.invitation("en")["policy"])
        self.assertEqual(o.invitation("xx")["language"],"en")
