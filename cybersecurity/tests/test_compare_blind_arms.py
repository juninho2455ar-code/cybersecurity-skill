import unittest
from scripts.compare_blind_arms import compare
def K(labels,domains=None):return {"cases":[{"id":f"C{i}","expected":e,"domain":domains[i] if domains else "finance","category":"fixture"} for i,e in enumerate(labels)]}
def P(labels):return {"cases":[{"id":f"C{i}","predicted":e,"categories":[]} for i,e in enumerate(labels)]}
class ComparisonTests(unittest.TestCase):
 def test_paired_differences(self):
  r=compare([("p",K(["gap","pass","gap"]),P(["gap","pass","pass"]),P(["pass","pass","gap"]))])["total"]
  self.assertEqual(r["paired"],{"skill_only_correct":1,"both_correct":1,"baseline_only_correct":1})
 def test_missing_unknown_not_correct(self):
  r=compare([("p",K(["inconclusive"]),P([]),P(["inconclusive"]))])["total"]
  self.assertEqual(r["skill"]["exact_accuracy"],0);self.assertEqual(r["baseline"]["exact_accuracy"],1)
 def test_false_positive(self):
  r=compare([("p",K(["pass"]),P(["gap"]),P(["pass"]))])["total"];self.assertEqual(r["skill"]["fp"],1)
 def test_abstention_counts_in_recall(self):
  r=compare([("p",K(["gap","gap"]),P(["gap","inconclusive"]),P(["gap","gap"]))])["total"];self.assertEqual(r["skill"]["recall_including_abstention"],0.5)
 def test_unknown_overclaim_separate(self):
  r=compare([("p",K(["inconclusive"]),P(["gap"]),P(["pass"]))])["total"];self.assertEqual(r["skill"]["overclaims_on_unknown"],1)
 def test_domains_reported_separately(self):
  r=compare([("p",K(["gap","pass"],["auth","payments"]),P(["gap","pass"]),P(["pass","pass"]))])
  self.assertEqual(r["by_domain"]["auth"]["skill"]["recall_including_abstention"],1)
  self.assertEqual(r["by_domain"]["payments"]["skill"]["specificity_including_abstention"],1)
 def test_extra_prediction_rejected(self):
  with self.assertRaises(ValueError):compare([("p",K(["pass"]),P(["pass","gap"]),P(["pass"]))])
 def test_duplicate_rejected(self):
  s=P(["pass"]);s["cases"]*=2
  with self.assertRaises(ValueError):compare([("p",K(["pass"]),s,P(["pass"]))])
 def test_undefined_not_perfect(self):
  r=compare([("p",K(["pass"]),P(["pass"]),P(["pass"]))])["total"];self.assertIsNone(r["skill"]["recall_including_abstention"])
