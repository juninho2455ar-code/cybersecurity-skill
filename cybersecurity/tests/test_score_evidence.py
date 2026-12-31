import copy,unittest
from scripts.score_evidence import score
E={"expected":[{"id":"fictional","classification":"unknown","acceptable_control_ids":["RISK-01"]}]}
A={"cases":[{"id":"fictional","classification":"unknown","controls":["RISK-01"],"reason":"insufficient","recommendation":"request evidence","synthetic_regression_criterion":"fixture only"}]}
class ScoreTests(unittest.TestCase):
    def test_exact(self):
        r=score(E,A);self.assertEqual(r["classification_matches"],1);self.assertEqual(r["control_matches"],1)
    def test_wrong_classification(self):
        a=copy.deepcopy(A);a["cases"][0]["classification"]="confirmed_discrepancy"
        self.assertEqual(score(E,a)["classification_matches"],0)
    def test_unrelated_control(self):
        a=copy.deepcopy(A);a["cases"][0]["controls"]=["other"]
        self.assertEqual(score(E,a)["control_matches"],0)
    def test_empty_explanation(self):
        a=copy.deepcopy(A);a["cases"][0]["reason"]=" "
        self.assertEqual(score(E,a)["complete_fields"],0)
    def test_duplicate(self):
        a=copy.deepcopy(A);a["cases"].append(a["cases"][0])
        with self.assertRaises(ValueError):score(E,a)
    def test_missing(self):
        with self.assertRaises(ValueError):score(E,{"cases":[]})
    def test_extra(self):
        a=copy.deepcopy(A);n=dict(a["cases"][0],id="extra");a["cases"].append(n)
        with self.assertRaises(ValueError):score(E,a)
    def test_no_echo_case_identifier_or_content(self):
        e=copy.deepcopy(E);a=copy.deepcopy(A);e["expected"][0]["id"]="SYNTHETIC_MARKER";a["cases"][0]["id"]="SYNTHETIC_MARKER"
        self.assertNotIn("SYNTHETIC_MARKER",str(score(e,a)))
