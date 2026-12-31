import unittest
from scripts.tenant_isolation_evidence import assess,SURFACES
def demo():
 return {"version":"v1","scope_ref":"synthetic","reviewer_ref":"review","environment":"local","authorized":True,"synthetic_only":True,
         "surfaces":{s:{"applicable":True,"cases":{c:{"result":"passed","version":"v1","scope_ref":"synthetic","environment":"local","evidence_ref":"fixture"} for c in cs}} for s,cs in SURFACES.items()}}
class IsolationGateTests(unittest.TestCase):
 def test_complete(self):self.assertEqual(assess(demo())["checked_cases"],18)
 def test_missing_cache(self):
  x=demo();del x["surfaces"]["cache"];self.assertEqual(assess(x)["status"],"inconclusive")
 def test_cross_tenant_failure(self):
  x=demo();x["surfaces"]["api"]["cases"]["foreign_object_denied"]["result"]="failed";self.assertEqual(assess(x)["status"],"inconclusive")
 def test_stale_queue_evidence(self):
  x=demo();x["surfaces"]["queue"]["cases"]["delayed_revoked_job_denied"]["version"]="old";self.assertEqual(assess(x)["status"],"inconclusive")
 def test_unknown_export_not_pass(self):
  x=demo();x["surfaces"]["exports"]["cases"]["foreign_export_denied"]["result"]="unknown";self.assertEqual(assess(x)["status"],"inconclusive")
 def test_required_database_cannot_exclude(self):
  x=demo();x["surfaces"]["database"]={"applicable":False,"reason":"demo","approval_ref":"scope"};self.assertEqual(assess(x)["status"],"inconclusive")
 def test_exclusion_requires_approval(self):
  x=demo();x["surfaces"]["cache"]={"applicable":False,"reason":"no cache"};self.assertEqual(assess(x)["status"],"inconclusive")
 def test_documented_not_applicable(self):
  x=demo();x["surfaces"]["cache"]={"applicable":False,"reason":"no cache","approval_ref":"scope","version":"v1","scope_ref":"synthetic","environment":"local"};self.assertEqual(assess(x)["status"],"declared_isolation_record_complete")
 def test_no_synthetic_authorization(self):
  x=demo();x["authorized"]=False;self.assertEqual(assess(x)["status"],"inconclusive")
 def test_missing_evidence_ref(self):
  x=demo();x["surfaces"]["files"]["cases"]["scope_at_delivery"]["evidence_ref"]=None;self.assertEqual(assess(x)["status"],"inconclusive")
 def test_exclusion_with_contradictory_cases_rejected(self):
  x=demo();x["surfaces"]["cache"].update(applicable=False,reason="demo",approval_ref="scope",version="v1",scope_ref="synthetic")
  self.assertEqual(assess(x)["status"],"inconclusive")
 def test_foreign_scope_evidence_rejected(self):
  x=demo();x["surfaces"]["api"]["cases"]["foreign_object_denied"]["scope_ref"]="other"
  self.assertEqual(assess(x)["status"],"inconclusive")
 def test_stale_exclusion_rejected(self):
  x=demo();x["surfaces"]["cache"]={"applicable":False,"reason":"no cache","approval_ref":"scope","version":"old","scope_ref":"synthetic"}
  self.assertEqual(assess(x)["status"],"inconclusive")
 def test_exclusion_environment_mismatch(self):
  x=demo();x["surfaces"]["cache"]={"applicable":False,"reason":"no cache","approval_ref":"scope","version":"v1","scope_ref":"synthetic","environment":"staging"}
  self.assertEqual(assess(x)["status"],"inconclusive")
 def test_evidence_environment_mismatch(self):
  x=demo();x["surfaces"]["api"]["cases"]["authorized_read_write"]["environment"]="staging"
  self.assertEqual(assess(x)["status"],"inconclusive")
