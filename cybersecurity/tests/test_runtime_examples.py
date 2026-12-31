import configparser,copy,json,unittest
from pathlib import Path
from scripts.check_runtime_examples import assess
ROOT=Path(__file__).resolve().parents[1]
class RuntimeExampleTests(unittest.TestCase):
    def setUp(self):
        self.u=configparser.ConfigParser(interpolation=None);self.u.optionxform=str
        self.u.read(ROOT/"templates/systemd-web.service.example")
        self.c=json.loads((ROOT/"templates/compose-web.json.example").read_text())
    def test_expected_fixture(self):self.assertEqual(assess(self.u,self.c)["status"],"declared_examples_match")
    def test_root_or_exposed_port_rejected(self):
        self.u["Service"]["User"]="root";self.c["services"]["fictional-web"]["ports"]=["80:80"]
        self.assertEqual(assess(self.u,self.c)["status"],"incomplete")
    def test_no_auto_install(self):
        self.u.add_section("Install")
        self.assertEqual(assess(self.u,self.c)["status"],"incomplete")
    def test_no_privileged_container(self):
        self.c["services"]["fictional-web"]["privileged"]=True
        self.assertEqual(assess(self.u,self.c)["status"],"incomplete")
    def test_no_operational_executable(self):
        self.u["Service"]["ExecStart"]="/bin/true"
        self.assertEqual(assess(self.u,self.c)["status"],"incomplete")
    def test_no_real_image(self):
        self.c["services"]["fictional-web"]["image"]="unexpected"
        self.assertEqual(assess(self.u,self.c)["status"],"incomplete")

    def test_extra_service_rejected(self):
        self.c["services"]["other"]={"ports":["80:80"]}
        self.assertEqual(assess(self.u,self.c)["status"],"incomplete")
    def test_extra_directive_rejected(self):
        self.u["Service"]["ExecStartPre"]="/bin/true"
        self.assertEqual(assess(self.u,self.c)["status"],"incomplete")
    def test_unbounded_resource_rejected(self):
        self.u["Service"]["TasksMax"]="infinity"
        self.assertEqual(assess(self.u,self.c)["status"],"incomplete")
    def test_malformed_services_rejected(self):
        self.c["services"]=[]
        self.assertEqual(assess(self.u,self.c)["status"],"incomplete")
