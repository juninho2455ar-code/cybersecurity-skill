import unittest
from scripts.score_config_benchmark import score

def key(labels):
    return {"schema":1,"projects":[{"project":"a","records":[{"path":"f","rule":f"R{i}","service":None,"expected":e} for i,e in enumerate(labels)]}]}
def predictions(labels):
    return {"schema":1,"predictions":[{"project":"a","path":"f","rule":f"R{i}","service":None,"predicted":o} for i,o in enumerate(labels)]}
class ScoreConfigTests(unittest.TestCase):
    def test_full_confusion_matrix(self):
        r=score(key(["gap","pass","gap","pass","inconclusive"]),predictions(["gap","gap","pass","pass","inconclusive"]))
        self.assertEqual([r[k] for k in ("true_positive","false_positive","false_negative","true_negative")],[1,1,1,1])
        self.assertEqual(r["precision_gap_on_determinate_key"],0.5)
        self.assertEqual(r["recall_gap_including_abstentions"],0.5)
    def test_abstention_counted_as_recall_miss(self):
        r=score(key(["gap","gap","pass"]),predictions(["gap","inconclusive","inconclusive"]))
        self.assertEqual(r["recall_gap_including_abstentions"],0.5)
        self.assertEqual(r["determinate_decision_coverage"],0.333333)
    def test_inconclusive_key_overclaim(self):
        r=score(key(["inconclusive","inconclusive"]),predictions(["gap","pass"]))
        self.assertEqual(r["overclaims_on_inconclusive"],2)
        self.assertEqual(r["exact_label_accuracy"],0.0)
    def test_missing_prediction_not_silent(self):
        r=score(key(["gap","pass"]),predictions(["gap"]))
        self.assertEqual(r["missing_predictions"],1)
        self.assertEqual(r["abstained_expected_pass"],1)
    def test_duplicate_prediction_rejected(self):
        p=predictions(["gap"]);p["predictions"]*=2
        with self.assertRaises(ValueError):score(key(["gap"]),p)
    def test_extraneous_prediction_rejected(self):
        with self.assertRaises(ValueError):score(key(["gap"]),predictions(["gap","pass"]))
    def test_undefined_precision_not_perfect(self):
        r=score(key(["pass"]),predictions(["pass"]))
        self.assertIsNone(r["precision_gap_on_determinate_key"])
        self.assertIsNone(r["recall_gap_including_abstentions"])
    def test_empty_key_rejected(self):
        with self.assertRaises(ValueError):score(key([]),predictions([]))
    def test_missing_inconclusive_not_exact_match(self):
        r=score(key(["inconclusive"]),predictions([]))
        self.assertEqual(r["missing_predictions"],1)
        self.assertEqual(r["exact_label_accuracy"],0)
    def test_invalid_nested_record_rejected(self):
        k=key(["gap"]);k["projects"][0]["records"]=[None]
        with self.assertRaises(ValueError):score(k,predictions(["gap"]))
