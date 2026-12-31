"""Bounded malformed declaration cases (not traffic), never real project values."""
import copy
import json
import unittest
from pathlib import Path
from scripts.review_gate import evaluate
from scripts.check_scope import assess as scope_assess
from scripts.check_inventory import assess as inventory_assess
ROOT=Path(__file__).resolve().parents[1]
GATE=json.loads((ROOT/"templates/review-sample.json").read_text())
INVENTORY=json.loads((ROOT/"templates/inventory-web-sample.json").read_text())
BAD=[None,[],{},True,0,"",["synthetic-invalid"]]

class MetadataRobustness(unittest.TestCase):
    def test_core_fields_fail_closed(self):
        for field in ("scope_ref","version","environment","inventory_ref","coverage_ref","architect","implementers","reviewer","controls","tests"):
            for value in BAD:
                if field=="implementers" and value==["synthetic-invalid"]:
                    continue # structurally valid name; metadata gate cannot authenticate identity
                with self.subTest(field=field,value=value):
                    r=copy.deepcopy(GATE);r[field]=value
                    self.assertNotEqual(evaluate(r)["status"],"approved_in_scope")
    def test_test_status_unknown_is_not_approval(self):
        for value in BAD:
            with self.subTest(value=value):
                r=copy.deepcopy(GATE);r["tests"][0]["status"]=value
                self.assertNotEqual(evaluate(r)["status"],"approved_in_scope")
    def test_declaration_invalid_field(self):
        for field in ("component","method","access","risk","path","tenant_scoped","policy_ref"):
            for value in BAD:
                if field=="tenant_scoped" and value is True:
                    continue
                with self.subTest(field=field,value=value):
                    r=copy.deepcopy(INVENTORY);r["operations"][0][field]=value
                    self.assertNotEqual(inventory_assess(r)["status"],"declaration_complete")
    def test_non_object_inputs(self):
        for value in BAD:
            self.assertNotEqual(scope_assess(value)["status"],"declared_active_scope")
            self.assertNotEqual(inventory_assess(value)["status"],"declaration_complete")
