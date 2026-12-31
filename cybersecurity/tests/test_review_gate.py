import copy
import datetime as dt
import json
import os
import tempfile
import unittest
from pathlib import Path
from scripts.review_gate import evaluate, load_record

BASE = json.loads((Path(__file__).resolve().parents[1] / "templates/review-sample.json").read_text())
TODAY = dt.date(2026, 12, 24)

class ReviewGateTests(unittest.TestCase):
    def assert_status(self, record, expected):
        self.assertEqual(evaluate(record, TODAY)["status"], expected)

    def fresh(self):
        return copy.deepcopy(BASE)

    def test_valid_fixture(self):
        self.assert_status(self.fresh(), "approved_in_scope")

    def test_missing_scope(self):
        r = self.fresh(); r.pop("scope_ref")
        self.assert_status(r, "indeterminate")

    def test_production(self):
        r = self.fresh(); r["environment"] = "production"
        self.assert_status(r, "blocked")

    def test_real_data(self):
        r = self.fresh(); r["synthetic_only"] = False
        self.assert_status(r, "blocked")

    def test_unauthorized(self):
        r = self.fresh(); r["scope_authorized"] = False
        self.assert_status(r, "blocked")

    def test_same_reviewer(self):
        r = self.fresh(); r["reviewer"]["identity"] = " Autor-exemplo "
        self.assert_status(r, "indeterminate")

    def test_reviewer_veto(self):
        r = self.fresh(); r["reviewer"]["decision"] = "blocked"
        self.assert_status(r, "blocked")

    def test_older_review(self):
        r = self.fresh(); r["reviewer"]["version"] = "old"
        self.assert_status(r, "indeterminate")

    def test_missing_rollback(self):
        r = self.fresh(); r.pop("rollback_ref")
        self.assert_status(r, "blocked")

    def test_secret(self):
        r = self.fresh(); r["secrets_in_artifacts"] = True
        self.assert_status(r, "blocked")

    def test_missing_test(self):
        r = self.fresh(); r["tests"].pop()
        self.assert_status(r, "indeterminate")

    def test_failed_test(self):
        r = self.fresh(); r["tests"][0]["status"] = "failed"
        self.assert_status(r, "blocked")

    def test_duplicate_id(self):
        r = self.fresh(); r["tests"].append(copy.deepcopy(r["tests"][0]))
        self.assert_status(r, "blocked")

    def test_old_evidence(self):
        r = self.fresh(); r["tests"][0]["version"] = "old"
        self.assert_status(r, "indeterminate")

    def test_not_applicable_no_reason(self):
        r = self.fresh(); r["controls"][0]["applicable"] = False
        self.assert_status(r, "indeterminate")

    def test_findings_states(self):
        for s in ("confirmado", "corrigido", "pendente", "hipotese"):
            with self.subTest(status=s):
                r = self.fresh()
                r["findings"] = [{"id":"F1", "severity":"alta", "status":s, "control_id":"DEMO-1",
                    "severity_justification":"test fixture", "residual_risk":"test fixture"}]
                self.assert_status(r, "blocked")

    def test_unverified_fixed_high(self):
        r = self.fresh()
        r["findings"] = [{"id":"F1","severity":"alta","status":"verificado","control_id":"DEMO-1",
                         "severity_justification":"test","residual_risk":"test","version":"old"}]
        self.assert_status(r, "blocked")

    def test_expired_exception(self):
        r = self.fresh()
        r["findings"] = [{"id":"F1","severity":"media","status":"pendente","control_id":"DEMO-1","non_waivable":False,
                         "severity_justification":"test","residual_risk":"test",
                         "exception":{"owner":"test","reason":"test","compensating_control":"test","expires":"2026-12-23","authorization_ref":"demo-approved","reassessment":"demo-review"}}]
        self.assert_status(r, "indeterminate")
        r["findings"][0]["exception"]["expires"] = "2026-12-25"
        self.assert_status(r, "approved_in_scope")

    def test_malformed_record(self):
        r = self.fresh(); r["controls"] = [None]
        self.assert_status(r, "indeterminate")

    def test_invalid_json_duplicate(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "record.json"; p.write_text('{"a":1,"a":2}')
            with self.assertRaises(ValueError): load_record(p)

    def test_oversized_metadata(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "record.json"; p.write_bytes(b"x" * (512 * 1024 + 1))
            with self.assertRaises(ValueError): load_record(p)

    def test_failed_control_not_applicable(self):
        r = self.fresh(); r["controls"][0].update(applicable=False, reason="demo", status="failed")
        self.assert_status(r, "blocked")

    def test_orphaned_required_tests(self):
        r = self.fresh(); r["controls"][0]["test_ids"] = ["T1"]
        self.assert_status(r, "indeterminate")

    def test_optional_unknown_status(self):
        r = self.fresh()
        r["tests"].append({"id":"T4", "required":False})
        self.assert_status(r, "indeterminate")

    def test_verified_finding_without_link(self):
        r = self.fresh()
        f = {"id":"F1","severity":"alta","status":"verificado","control_id":"DEMO-1",
             "severity_justification":"demo","residual_risk":"demo","version":"demo-v1","evidence_ref":"DEMO-proof"}
        r["findings"] = [f]
        self.assert_status(r, "blocked")
        f["test_ids"] = ["T1"]
        self.assert_status(r, "approved_in_scope")

    def test_exception_missing_authorization(self):
        r = self.fresh()
        r["findings"] = [{"id":"F1","severity":"media","status":"pendente","control_id":"DEMO-1","non_waivable":False,
                         "severity_justification":"test","residual_risk":"test",
                         "exception":{"owner":"test","reason":"test","compensating_control":"test","expires":"2026-12-25"}}]
        self.assert_status(r, "indeterminate")

    def test_non_waivable_low(self):
        r = self.fresh()
        r["findings"] = [{"id":"F1","severity":"baixa","status":"pendente","control_id":"DEMO-1","non_waivable":True,
                         "severity_justification":"test","residual_risk":"test"}]
        self.assert_status(r, "blocked")

    def test_malformed_severity(self):
        r = self.fresh()
        r["findings"] = [{"id":"F1","severity":[],"status":"confirmado","control_id":"DEMO-1"}]
        self.assert_status(r, "indeterminate")

    def test_symlink_record_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"data.json";p.write_text("{}")
            alias=Path(tmp)/"alias.json";alias.symlink_to(p)
            with self.assertRaises(ValueError):load_record(alias)

    def test_fifo_rejected_without_read(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"fifo";os.mkfifo(p)
            with self.assertRaises(ValueError):load_record(p)

    def test_finding_template_evidence_name_matches_gate(self):
        p=Path(__file__).resolve().parents[1]/"templates/finding.json"
        f=json.loads(p.read_text())
        self.assertIn("evidence_ref",f)
        self.assertNotIn("evidence_reference",f)
