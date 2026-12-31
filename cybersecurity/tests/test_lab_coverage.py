import unittest
import tempfile
from pathlib import Path
from scripts.lab_coverage import test_ids as discover_ids
from scripts.lab_coverage import build_rows
CAT=[{"control_id":"A-01","reference":"p.md:1"},{"control_id":"A-02","reference":"p.md:2"}]
T={"test_x.TestCase.test_one"}
class LabCoverageTests(unittest.TestCase):
    def test_partial_not_project_status(self):
        rows=build_rows(CAT,{"A-01":list(T)},T)
        self.assertEqual(rows[0]["lab_reference_status"],"partial_local_reference")
        self.assertEqual(rows[1]["lab_reference_status"],"requires_project_evidence")
        self.assertTrue(all(x["project_status"]=="not_project_tested" for x in rows))
    def test_unknown_control(self):
        with self.assertRaises(ValueError):build_rows(CAT,{"Z":list(T)},T)
    def test_unknown_test(self):
        with self.assertRaises(ValueError):build_rows(CAT,{"A-01":["missing"]},T)
    def test_duplicate_catalog(self):
        with self.assertRaises(ValueError):build_rows(CAT+[CAT[0]],{},T)
    def test_no_test_reference_not_labeled_passed(self):
        rows=build_rows(CAT,{},T)
        self.assertTrue(all(x["lab_reference_status"]=="requires_project_evidence" for x in rows))

    def test_invalid_mapping(self):
        with self.assertRaises(ValueError):build_rows(CAT,[],T)
    def test_outside_tests_directory_symlink(self):
        with tempfile.TemporaryDirectory() as a,tempfile.TemporaryDirectory() as b:
            root=Path(a);outside=Path(b)
            (outside/"test_x.py").write_text("class Tests: pass")
            (root/"tests").symlink_to(outside,target_is_directory=True)
            with self.assertRaises(ValueError):discover_ids(root)
    def test_duplicate_test_refs(self):
        with self.assertRaises(ValueError):build_rows(CAT,{"A-01":[*T,*T]},T)
