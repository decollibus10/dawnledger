"""Calendar, native unit accounting, and consent checks for the offline demo."""
from datetime import datetime
import unittest

from allowance import capacity, report
from oneroom import invitation, summary


def stamp(when):
    return int(datetime.fromisoformat(when).timestamp())


class Timing(unittest.TestCase):
    start = stamp("2028-02-25T23:00:00-05:00")

    def room(self, span=2700, ceiling=100, left=100):
        return capacity(self.start, self.start+span, ceiling, left)

    def test_fraction_rounds_up(self):
        self.assertEqual(self.room(ceiling=101, left=101),95)

    def test_small_request_pool(self):
        self.assertEqual(self.room(ceiling=5, left=5),4)

    def test_less_than_floor(self):
        self.assertEqual(self.room(left=3),0)

    def test_unknown_balance(self):
        self.assertEqual(self.room(left=None),0)

    def test_invalid_balance(self):
        self.assertEqual(self.room(left=101),0)

    def test_insufficient_runtime(self):
        self.assertEqual(self.room(179),0)

    def test_exact_fit(self):
        self.assertEqual(self.room(180),95)

    def test_short_future_slot(self):
        self.assertEqual(self.room(86400+179),95)

    def test_two_usable_slots(self):
        self.assertEqual(self.room(86400+180),47)

    def test_dst_spring(self):
        self.start = stamp("2028-03-11T23:00:00-05:00")
        self.assertEqual(self.room(23*3600+180),47)

    def test_dst_autumn(self):
        self.start = stamp("2028-11-04T23:00:00-04:00")
        self.assertEqual(self.room(24*3600+180),95)

    def test_close_boundary(self):
        self.start = stamp("2028-02-26T06:59:01-05:00")
        self.assertEqual(self.room(),0)


class Accounting(unittest.TestCase):
    item = dict(id=1,work="sample",provider="mock-b",unit="requests",start=0,
                reset=7200,reserved=1,actual=1,status="accepted")

    def test_adapter_minimal(self):
        self.assertEqual(summary(dict(self.item,output="ignored")),self.item)

    def test_repeat_once(self):
        self.assertEqual(report([self.item]*3)["windows"][0]["measured"],1)

    def test_inconsistent_retry(self):
        self.assertRaises(ValueError,report,[self.item,dict(self.item,actual=2)])

    def test_windows_separate(self):
        second = dict(self.item,id=2,start=7200,reset=14400)
        self.assertEqual(len(report([self.item,second])["windows"]),2)

    def test_unit_isolation(self):
        second = dict(self.item,id=2,unit="tokens",actual=9,reserved=10)
        self.assertEqual([w["measured"] for w in report([self.item,second])["windows"]],[1,9])

    def test_unsettled_usage(self):
        hold = dict(self.item,id=2,actual=None,status="unknown")
        result = report([self.item,hold])
        self.assertIsNone(result["events"][1]["actual"])
        self.assertEqual(result["windows"][0]["held"],1)

    def test_invalid_usage(self):
        self.assertRaises(ValueError,report,[dict(self.item,actual=-1)])


class Beacon(unittest.TestCase):
    def test_explicit_choice(self):
        flags = invitation("en")["policy"]
        self.assertTrue(flags["opt_in"] and flags["favorite_first"])
        self.assertFalse(flags["default_enabled"])

    def test_discovery_only(self):
        for tag in ("en","de","es","ar","hi","ja","zh-Hans","fr","pt"):
            result = invitation(tag)
            self.assertEqual(result["language"],tag)
            flags = result["policy"]
            self.assertTrue(flags["discovery_only"])
            self.assertFalse(any(flags[k] for k in ("assignment","edit","submit","paid")))

    def test_dual_review(self):
        flags = invitation("pt")["policy"]
        self.assertTrue(flags["human_approval_required"] and flags["maintainer_approval_required"])

    def test_language_fallback_preserves_links(self):
        self.assertEqual(invitation("es-MX"),invitation("es"))
        self.assertEqual(invitation("und")["links"],invitation("en")["links"])
