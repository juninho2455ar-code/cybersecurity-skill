import unittest
from scripts.verify_catalogs import compare
class CatalogConsistencyTests(unittest.TestCase):
    def test_matching(self):
        rows=[{"id":"X"}];lab=[{"project_status":"not_project_tested"}]
        self.assertEqual(compare(rows,rows,lab,lab),[])
    def test_stale_catalog_and_matrix(self):
        self.assertEqual(len(compare([1],[2],[{"project_status":"not_project_tested"}],[])),2)
    def test_project_claim_not_allowed(self):
        lab=[{"project_status":"passed"}]
        self.assertEqual(len(compare([],[],lab,lab)),1)
