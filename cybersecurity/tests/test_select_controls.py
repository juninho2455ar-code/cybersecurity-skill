import unittest
from scripts.select_controls import select
ITEMS=[{"control_id":x,"reference":"fixture.md:1","rule_summary":"fixture"} for x in ["FIN-01","IAM-01","AUTHZ-01","AP-01","ARQ-01","INF-01","RISK-01"]]
class SelectControlsTests(unittest.TestCase):
    def as_dict(self,profile,features=()):
        return {x["control_id"]:x for x in select(ITEMS,profile,features)}
    def test_finance_prioritized(self):
        r=self.as_dict("finance")
        self.assertEqual(r["FIN-01"]["priority"],"review_first")
    def test_web_no_silent_skip(self):
        r=self.as_dict("web")
        self.assertEqual(len(r),len(ITEMS))
        self.assertEqual(r["FIN-01"]["priority"],"assess_applicability")
    def test_upload_feature(self):
        r=self.as_dict("web",["uploads"])
        self.assertEqual(r["ARQ-01"]["priority"],"review_first")
    def test_no_auto_approval(self):
        for p in ("web","finance","saas","sensitive"):
            self.assertTrue(all(x["applicability"]=="to_assess" and x["status"]=="not_tested" for x in self.as_dict(p).values()))
    def test_unknown_feature(self):
        with self.assertRaises(ValueError):self.as_dict("web",["unknown"])
    def test_invalid_profile(self):
        with self.assertRaises(ValueError):self.as_dict("unknown")

    def test_risk_priority_for_admin_feature(self):
        r=self.as_dict("web",["admin"])
        self.assertEqual(r["RISK-01"]["priority"],"review_first")
    def test_risk_priority_for_finance(self):
        r=self.as_dict("finance")
        self.assertEqual(r["RISK-01"]["priority"],"review_first")
