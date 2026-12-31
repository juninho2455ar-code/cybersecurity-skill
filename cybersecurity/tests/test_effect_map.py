import copy,json,unittest
from pathlib import Path
from scripts.check_effect_map import assess
BASE=json.loads((Path(__file__).resolve().parents[1]/"templates/effect-map-sample.json").read_text())
class EffectMapTests(unittest.TestCase):
    def fresh(self):return copy.deepcopy(BASE)
    def fail(self,r):self.assertEqual(assess(r)["status"],"incomplete")
    def test_complete_declared(self):self.assertEqual(assess(self.fresh())["status"],"declaration_complete")
    def test_missing_worker(self):
        r=self.fresh();r["effects"][0]["interfaces"].pop();self.fail(r)
    def test_different_policy(self):
        r=self.fresh();r["operations"][1]["decision_policy"]="other";self.fail(r)
    def test_worker_reauth_missing(self):
        r=self.fresh();r["operations"][1]["reauthorize_at_effect"]=False;self.fail(r)
    def test_worker_audit_missing(self):
        r=self.fresh();r["operations"][1].pop("audit_ref");self.fail(r)
    def test_bad_unknown_operation(self):
        r=self.fresh();r["effects"][0]["interfaces"].append("missing");self.fail(r)
    def test_duplicate_membership(self):
        r=self.fresh();r["effects"][0]["interfaces"].append("http-change");self.fail(r)
    def test_group_without_policy(self):
        r=self.fresh();r["effects"][0].pop("failure_policy");self.fail(r)
    def test_same_id_duplicate_operation(self):
        r=self.fresh();r["operations"].append(copy.deepcopy(r["operations"][0]));self.fail(r)
    def test_no_echo(self):
        r=self.fresh();r["operations"][1]["decision_policy"]="SYNTHETIC_PRIVATE";self.assertNotIn("SYNTHETIC_PRIVATE",str(assess(r)))

    def test_split_identical_effect_contract_rejected(self):
        r=self.fresh()
        e=r["effects"][0];e["interfaces"]=["http-change"]
        other=copy.deepcopy(e);other["id"]="alternate";other["interfaces"]=["worker-change"];other["decision_policy"]="different"
        r["operations"][1]["decision_policy"]="different";r["effects"].append(other)
        self.fail(r)
    def test_whitespace_id_alias_rejected(self):
        r=self.fresh()
        r["operations"][1]["id"]=" worker-change "
        r["effects"][0]["interfaces"][1]=" worker-change "
        self.fail(r)
