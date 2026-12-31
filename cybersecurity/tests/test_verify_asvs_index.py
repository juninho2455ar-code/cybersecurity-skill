import copy,unittest
from scripts.verify_asvs_index import verify
I=[{"id":"v5.0.0-1.1.1","level":"2","chapter":"V1","section":"V1.1"}]
C="| v5.0.0-1.1.1 | 2 | example |"
L=[dict(I[0],cybersecurity_reference_status="selected_partial_crosswalk",project_status="not_project_tested")]
class AsvsIndexTests(unittest.TestCase):
    def test_valid_fixture(self):self.assertEqual(verify(I,C,L,1)["status"],"ok")
    def test_bad_level(self):self.assertEqual(verify(I,C.replace("| 2 |","| 3 |"),L,1)["status"],"failed")
    def test_false_pass(self):
        l=copy.deepcopy(L);l[0]["project_status"]="passed"
        self.assertEqual(verify(I,C,l,1)["status"],"failed")
    def test_duplicate_index(self):self.assertEqual(verify(I+I,C,L,1)["status"],"failed")
    def test_ledger_missing(self):self.assertEqual(verify(I,C,[],1)["status"],"failed")
