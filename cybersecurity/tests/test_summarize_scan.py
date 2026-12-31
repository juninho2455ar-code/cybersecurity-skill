import unittest
from scripts.summarize_scan import summarize

def sarif(results,invocations=None):
    return {"version":"2.1.0","runs":[{"results":results,"invocations":invocations or []}]}

def npm(**updates):
    counts={"info":0,"low":0,"moderate":0,"high":0,"critical":0,"total":0}
    counts.update(updates)
    return {"auditReportVersion":2,"metadata":{"vulnerabilities":counts}}

class ScannerReportTests(unittest.TestCase):
    def test_sarif_counts(self):
        r=summarize("sarif",sarif([{"level":"error"},{"level":"warning"},{"level":"note"},{}],[{"executionSuccessful":True}]))
        self.assertEqual(r["counts"],{"error":1,"warning":1,"note":1,"none":0,"unknown":1})
        self.assertEqual(r["runs_without_explicit_success"],0)
    def test_sarif_empty_not_approval(self):
        r=summarize("sarif",sarif([]))
        self.assertEqual(r["status"],"review_required");self.assertEqual(r["runs_without_explicit_success"],1)
    def test_sarif_failed_invocation(self):
        r=summarize("sarif",sarif([],[{"executionSuccessful":False}]))
        self.assertEqual(r["runs_without_explicit_success"],1)
    def test_sarif_no_sensitive_echo(self):
        r=summarize("sarif",sarif([{"level":"error","message":{"text":"SYNTHETIC_VALUE"},"ruleId":"SYNTHETIC_VALUE"}]))
        self.assertNotIn("SYNTHETIC_VALUE",str(r))
    def test_sarif_malformed(self):
        for data in ({},{"version":"2.1.0","runs":[]},sarif([None])):
            with self.subTest(data=data),self.assertRaises(ValueError):summarize("sarif",data)
    def test_npm_valid(self):
        r=summarize("npm-audit",npm(high=2,total=2))
        self.assertEqual(r["counts"]["high"],2);self.assertEqual(r["status"],"review_required")
    def test_npm_empty_not_approval(self):
        self.assertEqual(summarize("npm-audit",npm())["status"],"review_required")
    def test_npm_error(self):
        d=npm();d["error"]={"message":"SYNTHETIC_ERROR"}
        with self.assertRaises(ValueError):summarize("npm-audit",d)
    def test_npm_bad_total(self):
        with self.assertRaises(ValueError):summarize("npm-audit",npm(high=1,total=0))
    def test_npm_boolean_not_int(self):
        with self.assertRaises(ValueError):summarize("npm-audit",npm(high=True,total=1))
    def test_no_npm_vulnerability_details_echo(self):
        d=npm();d["vulnerabilities"]={"SYNTHETIC_PACKAGE":{"title":"SYNTHETIC_VALUE"}}
        self.assertNotIn("SYNTHETIC_",str(summarize("npm-audit",d)))
