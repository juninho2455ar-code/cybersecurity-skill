import unittest
from copy import deepcopy
from scripts.source_review_gate import assess,DOMAINS
H="a"*64
I={"version_ref":"revision-demo","scope_ref":"scope-demo","files":[{"path":"a.py","sha256":H,"status":"parsed","source_kind":"application_source"}]}
R={"domains":{k:{"status":"reviewed","evidence_ref":"demo"} for k in DOMAINS},"version_ref":"revision-demo","scope_ref":"scope-demo","files":[{"path":"a.py","sha256":H,"status":"reviewed","reviewer":"reviewer-demo","evidence_ref":"record-demo"}]}
class SourceGateTests(unittest.TestCase):
    def test_complete_declared_record(self):self.assertEqual(assess(I,R)["status"],"source_review_record_complete")
    def test_no_files_not_complete(self):self.assertEqual(assess({"files":[]},{"files":[]})["status"],"inconclusive")
    def test_only_config_not_complete(self):
        self.assertEqual(assess(I,{"version_ref":"demo","scope_ref":"demo","files":[]})["status"],"inconclusive")
    def test_hash_mismatch(self):
        r=deepcopy(R);r["files"][0]["sha256"]="b"*64;self.assertEqual(assess(I,r)["status"],"inconclusive")
    def test_missing_reviewer(self):
        r=deepcopy(R);r["files"][0]["reviewer"]=None;self.assertEqual(assess(I,r)["status"],"inconclusive")
    def test_partial_blocks_completeness(self):
        r=deepcopy(R);r["files"][0].update(status="partial",reason="unreadable function")
        self.assertEqual(assess(I,r)["status"],"inconclusive")
    def test_exclusion_without_approval(self):
        r=deepcopy(R);r["files"][0].update(status="excluded",reason="not in scope")
        self.assertEqual(assess(I,r)["status"],"inconclusive")
    def test_parse_failure_not_reviewed(self):
        i=deepcopy(I);i["files"][0]["status"]="unparsed";self.assertEqual(assess(i,R)["status"],"inconclusive")
    def test_manual_inventory_allowed(self):
        i=deepcopy(I);i["files"][0]["status"]="manual_inventory";self.assertEqual(assess(i,R)["status"],"source_review_record_complete")
    def test_duplicate_review_not_complete(self):
        r=deepcopy(R);r["files"]*=2;self.assertEqual(assess(I,r)["status"],"inconclusive")
    def test_unknown_extra_path(self):
        r=deepcopy(R);r["files"].append(dict(r["files"][0],path="b.py"));self.assertEqual(assess(I,r)["status"],"inconclusive")
    def test_no_scope(self):
        r=deepcopy(R);r["scope_ref"]=None;self.assertEqual(assess(I,r)["status"],"inconclusive")
    def test_configuration_only_cannot_pass(self):
        i=deepcopy(I);r=deepcopy(R)
        i["files"][0].update(path="Dockerfile",status="manual_inventory")
        r["files"][0]["path"]="Dockerfile"
        self.assertEqual(assess(i,r)["status"],"inconclusive")
    def test_inventory_version_mismatch(self):
        i=deepcopy(I);i["version_ref"]="old"
        self.assertEqual(assess(i,R)["status"],"inconclusive")
    def test_inventory_scope_mismatch(self):
        i=deepcopy(I);i["scope_ref"]="other"
        self.assertEqual(assess(i,R)["status"],"inconclusive")
    def test_noncanonical_path_refused(self):
        for path in ("../app.py","/app.py","a/./app.py"):
            i=deepcopy(I);r=deepcopy(R);i["files"][0]["path"]=path;r["files"][0]["path"]=path
            self.assertEqual(assess(i,r)["status"],"inconclusive")
    def test_missing_domain_cannot_complete(self):
        r=deepcopy(R);del r["domains"]["bootstrap_provisioning"]
        self.assertEqual(assess(I,r)["status"],"inconclusive")
    def test_partial_domain_blocks(self):
        r=deepcopy(R);r["domains"]["public_artifacts"]={"status":"partial"}
        self.assertEqual(assess(I,r)["status"],"inconclusive")
    def test_domain_not_applicable_requires_approval(self):
        r=deepcopy(R);r["domains"]["business_integrity"]={"status":"not_applicable","reason":"no financial operation"}
        self.assertEqual(assess(I,r)["status"],"inconclusive")
    def test_documented_domain_exclusion(self):
        r=deepcopy(R);r["domains"]["business_integrity"]={"status":"not_applicable","reason":"no financial operation","approval_ref":"scope-demo"}
        self.assertEqual(assess(I,r)["status"],"source_review_record_complete")
    def test_all_domains_excluded_not_complete(self):
        r=deepcopy(R);r["domains"]={k:{"status":"not_applicable","reason":"demo","approval_ref":"demo"} for k in DOMAINS}
        self.assertEqual(assess(I,r)["status"],"inconclusive")
