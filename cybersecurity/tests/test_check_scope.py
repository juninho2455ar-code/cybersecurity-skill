import copy
import unittest
from scripts.check_scope import assess

VALID = {
    "project": "sintetico", "owner": "responsavel-exemplo", "version": "v0",
    "authorization_reference": "demo-local", "environment": "local",
    "recovery_procedure": "descartar diretório temporário",
    "synthetic_data_only": True, "allowed_targets": ["fixture-local"],
    "excluded_targets": ["production","third-party"],
    "allowed_operations": ["unit tests"], "stop_conditions": ["external traffic"],
    "test_accounts": ["conta-ficticia"], "active_tests_authorized": True,
    "load_limits": {"requests": 5, "concurrency": 2}
}

class ScopeTests(unittest.TestCase):
    def record(self, **kwargs):
        return dict(copy.deepcopy(VALID), **kwargs)
    def test_local(self):
        self.assertEqual(assess(self.record())["status"], "declared_active_scope")
    def test_read_only(self):
        self.assertEqual(assess(self.record(active_tests_authorized=False))["status"], "read_only_scope")
    def test_production(self):
        self.assertEqual(assess(self.record(environment="production"))["status"], "incomplete")
    def test_real_data(self):
        self.assertEqual(assess(self.record(synthetic_data_only=False))["status"], "incomplete")
    def test_missing_allowlist(self):
        self.assertEqual(assess(self.record(allowed_targets=[]))["status"], "incomplete")
    def test_contradictory_target(self):
        self.assertEqual(assess(self.record(excluded_targets=[" Fixture-Local "]))["status"], "incomplete")
    def test_missing_stop_conditions(self):
        self.assertEqual(assess(self.record(stop_conditions=[]))["status"], "incomplete")
    def test_boolean_limits_not_integer(self):
        self.assertEqual(assess(self.record(load_limits={"requests":True,"concurrency":1}))["status"], "incomplete")
    def test_concurrency_exceeds_total(self):
        self.assertEqual(assess(self.record(load_limits={"requests":1,"concurrency":2}))["status"], "incomplete")
    def test_no_account(self):
        self.assertEqual(assess(self.record(test_accounts=[]))["status"], "incomplete")
    def test_no_placeholder(self):
        self.assertEqual(assess(self.record(authorization_reference="preencher"))["status"], "incomplete")
    def test_malformed(self):
        self.assertEqual(assess(None)["status"], "invalid")
    def test_output_no_value(self):
        self.assertNotIn("fixture-local", str(assess(self.record())))

    def test_reserved_allowed(self):
        self.assertEqual(assess(self.record(allowed_targets=["Production"]))["status"], "incomplete")
    def test_reserved_exclusions_required(self):
        self.assertEqual(assess(self.record(excluded_targets=["unrelated"]))["status"], "incomplete")
