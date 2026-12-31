import json, copy, unittest
from pathlib import Path
from scripts.check_inventory import assess
BASE=json.loads((Path(__file__).resolve().parents[1]/"templates/inventory-web-sample.json").read_text())
class InventoryTests(unittest.TestCase):
    def fresh(self):return copy.deepcopy(BASE)
    def fail(self,r):self.assertEqual(assess(r)["status"],"incomplete")
    def test_declaration(self):self.assertEqual(assess(self.fresh())["status"],"declaration_complete")
    def test_no_server_auth(self):
        r=self.fresh();r["operations"][1]["server_authorization"]=False;self.fail(r)
    def test_tenant_binding(self):
        r=self.fresh();r["operations"][1].pop("tenant_binding_ref");self.fail(r)
    def test_invalid_identity(self):
        r=self.fresh();r["operations"][1]["identity"]="unknown";self.fail(r)
    def test_orphan_flow(self):
        r=self.fresh();r["flows"].pop();self.fail(r)
    def test_finance_no_invariant(self):
        r=self.fresh();r["operations"][2].pop("invariant_ref");self.fail(r)
    def test_missing_service_privilege(self):
        r=self.fresh();r["operations"][2].pop("privilege_ref");self.fail(r)
    def test_duplicate_route(self):
        r=self.fresh(); duplicate=copy.deepcopy(r["operations"][1]);duplicate["id"]="other";r["operations"].append(duplicate);self.fail(r)
    def test_unregistered_store(self):
        r=self.fresh();r["operations"][1]["stores"]=["unregistered"];self.fail(r)
    def test_undeclared_public(self):
        r=self.fresh();r["operations"][0].pop("public_reason");self.fail(r)
    def test_financial_public(self):
        r=self.fresh();r["operations"][2]["access"]="public";r["operations"][2]["public_reason"]="demo";self.fail(r)
    def test_sensitive_no_audit(self):
        r=self.fresh();r["operations"][1].pop("audit_ref");self.fail(r)
    def test_no_echo(self):
        r=self.fresh();r["operations"][0]["path"]="/SYNTHETIC_MARKER";self.assertNotIn("SYNTHETIC_MARKER",str(assess(r)))
    def test_invalid_type(self):self.fail([])

    def test_no_store_reason(self):
        r=self.fresh();r["operations"][2]["stores"]=[];self.fail(r)
    def test_unscoped_protected(self):
        r=self.fresh();r["operations"][1]["tenant_scoped"]=False;self.fail(r)
    def test_unscoped_protected_no_reason(self):
        r=self.fresh();r["operations"][1]["tenant_scoped"]=False;r["operations"][1].pop("tenant_binding_ref");self.fail(r)
    def test_flow_wrong_zone(self):
        r=self.fresh();r["flows"][0]["destination_zone"]="other";self.fail(r)
    def test_documented_alternate_boundary(self):
        r=self.fresh();r["flows"][0]["destination_zone"]="other";r["flows"][0]["alternate_boundary_reason"]="fixture proxy boundary"
        self.assertEqual(assess(r)["status"],"declaration_complete")
