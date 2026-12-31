import unittest
from scripts.score_app_review import convert
K={"schema":1,"projects":[{"project":"demo","records":[{"path":"domain.py","case_id":"B","expected":"gap"}]}]}
def p(label="gap",evidence="line 5",reason="contract not met"):
 return {"schema":1,"projects":[{"project":"demo","records":[{"case_id":"B","path":"domain.py","predicted":label,"evidence":evidence,"rationale":reason}]}]}
class ScoreAppTests(unittest.TestCase):
    def test_label_score(self):self.assertEqual(convert(K,p())["true_positive"],1)
    def test_wrong_clear_label_missed(self):self.assertEqual(convert(K,p("pass"))["false_negative"],1)
    def test_unsupported_evidence_rejected(self):
        with self.assertRaises(ValueError):convert(K,p(evidence=""))
    def test_unsupported_rationale_rejected(self):
        with self.assertRaises(ValueError):convert(K,p(reason=""))
    def test_missing_case_counts_as_missed(self):
        r=convert(K,{"schema":1,"projects":[]})
        self.assertEqual(r["missing_predictions"],1)
        self.assertEqual(r["recall_gap_including_abstentions"],0)
