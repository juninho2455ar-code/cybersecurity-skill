import copy,json,unittest
from pathlib import Path
from scripts.verify_review_plan import verify
R=Path(__file__).resolve().parents[1]/"templates"
P=json.loads((R/"review-plan-sample.json").read_text())
V=json.loads((R/"review-sample.json").read_text())
class ReviewPlanTests(unittest.TestCase):
    def test_matching_demo(self):self.assertEqual(verify(P,V)["status"],"approved_in_scope")
    def test_omitted_control_not_approved(self):
        p=copy.deepcopy(P);p["controls"].append({"id":"DEMO-2","applicable":True})
        self.assertEqual(verify(p,V)["status"],"indeterminate")
    def test_extra_review_control(self):
        p=copy.deepcopy(P);p["controls"]=[]
        self.assertEqual(verify(p,V)["status"],"indeterminate")
    def test_version_mismatch(self):
        p=copy.deepcopy(P);p["version"]="old"
        self.assertEqual(verify(p,V)["status"],"indeterminate")
    def test_applicability_conflict(self):
        p=copy.deepcopy(P);p["controls"][0]["applicable"]=False
        self.assertEqual(verify(p,V)["status"],"indeterminate")
    def test_duplicate_plan_id(self):
        p=copy.deepcopy(P);p["controls"].append(p["controls"][0])
        self.assertEqual(verify(p,V)["status"],"indeterminate")
    def test_gate_stays_blocked(self):
        r=copy.deepcopy(V);r["tests"][0]["status"]="failed"
        self.assertEqual(verify(P,r)["status"],"blocked")
