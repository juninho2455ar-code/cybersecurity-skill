import copy,json,unittest
from pathlib import Path
from scripts.verify_application_review import check
from scripts.source_review_gate import DOMAINS
T=Path(__file__).resolve().parents[1]/"templates"
P=json.loads((T/"review-plan-sample.json").read_text())
R=json.loads((T/"review-sample.json").read_text())
H="a"*64
I={"version_ref":R["version"],"scope_ref":R["scope_ref"],"files":[{"path":"demo.py","sha256":H,"status":"parsed","source_kind":"application_source"}]}
S={"domains":{k:{"status":"reviewed","evidence_ref":"demo"} for k in DOMAINS},"scope_ref":R["scope_ref"],"version_ref":R["version"],"files":[{"path":"demo.py","sha256":H,"status":"reviewed","reviewer":"reviewer-demo","evidence_ref":"demo-evidence"}]}
class ApplicationGateTests(unittest.TestCase):
    def test_both_complete_under_same_scope(self):self.assertEqual(check(I,S,P,R)["status"],"declared_review_complete")
    def test_controls_alone_cannot_pass(self):self.assertEqual(check(I,{"files":[]},P,R)["status"],"indeterminate")
    def test_stale_source_version_rejected(self):
        s=copy.deepcopy(S);s["version_ref"]="old";self.assertEqual(check(I,s,P,R)["status"],"indeterminate")
    def test_other_scope_rejected(self):
        s=copy.deepcopy(S);s["scope_ref"]="other";self.assertEqual(check(I,s,P,R)["status"],"indeterminate")
    def test_control_blocker_not_overridden(self):
        r=copy.deepcopy(R);r["tests"][0]["status"]="failed";self.assertEqual(check(I,S,P,r)["status"],"blocked")
    def test_wrong_file_hash(self):
        s=copy.deepcopy(S);s["files"][0]["sha256"]="b"*64;self.assertEqual(check(I,s,P,R)["status"],"indeterminate")
    def test_domain_gap_blocks_combined_gate(self):
        s=copy.deepcopy(S);s["domains"]["frontend_response_policy"]={"status":"partial"}
        self.assertEqual(check(I,s,P,R)["status"],"indeterminate")
