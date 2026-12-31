import unittest
from scripts.score_correction_runs import compare
def run(v,states,h="a"*64):return {"version":v,"scope_ref":"demo","synthetic_only":True,"suite_sha256":h,"tests":[{"id":f"T{i}","status":s} for i,s in enumerate(states)]}
class CorrectionScoreTests(unittest.TestCase):
 def test_fixed_and_no_regression(self):
  r=compare(run("v1",["fail","pass"]),run("v2",["pass","pass"]));self.assertEqual(r["fixed"],["T0"]);self.assertEqual(r["regressions"],[])
 def test_regression_flagged(self):
  r=compare(run("v1",["fail","pass"]),run("v2",["pass","fail"]));self.assertEqual(r["regressions"],["T1"]);self.assertEqual(r["status"],"review_required")
 def test_persistent_failure(self):
  self.assertEqual(compare(run("v1",["fail"]),run("v2",["fail"]))["persistent_failures"],["T0"])
 def test_skip_not_fixed(self):
  r=compare(run("v1",["fail"]),run("v2",["skip"]));self.assertEqual(r["fixed"],[]);self.assertEqual(r["uncertain"],["T0"])
 def test_changed_suite_rejected(self):
  with self.assertRaises(ValueError):compare(run("v1",["fail"]),run("v2",["pass"],"b"*64))
 def test_missing_test_rejected(self):
  with self.assertRaises(ValueError):compare(run("v1",["fail","pass"]),run("v2",["pass"]))
 def test_same_version_rejected(self):
  with self.assertRaises(ValueError):compare(run("v1",["fail"]),run("v1",["pass"]))
 def test_duplicate_test_rejected(self):
  a=run("v1",["fail"]);a["tests"]*=2
  with self.assertRaises(ValueError):compare(a,run("v2",["pass"]))
 def test_whitespace_version_rejected(self):
  with self.assertRaises(ValueError):compare(run("v1",["fail"]),run("v1 ",["pass"]))
 def test_whitespace_id_alias_rejected(self):
  a=run("v1",["fail"]);b=run("v2",["pass"]);a["tests"][0]["id"]="T0 ";b["tests"][0]["id"]="T0 "
  with self.assertRaises(ValueError):compare(a,b)
 def test_previously_passing_error_recorded(self):
  r=compare(run("v1",["pass"]),run("v2",["error"]));self.assertEqual(r["lost_passes"],["T0"])
