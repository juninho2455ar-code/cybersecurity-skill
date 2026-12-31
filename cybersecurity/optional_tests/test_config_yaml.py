import unittest
from scripts.inspect_config_files import compose_yaml,InputError
try:import yaml
except ImportError:yaml=None
@unittest.skipIf(yaml is None,"PyYAML optional dependency unavailable")
class ConfigYamlTests(unittest.TestCase):
    def test_compose_yaml_plain_file(self):
        r=compose_yaml("services:\n  app:\n    user: '1001'\n    read_only: true\n    cap_drop: [ALL]\n")
        self.assertEqual([x["status"] for x in r],["pass"]*4)
    def test_yaml_duplicate_refused(self):
        with self.assertRaises(InputError):compose_yaml("services:\n  app:\n    read_only: true\n    read_only: false\n")
    def test_yaml_anchors_refused(self):
        with self.assertRaises(InputError):compose_yaml("services:\n  app: &demo {read_only: true}\n  worker: *demo\n")
    def test_yaml_explicit_tag_refused(self):
        with self.assertRaises(InputError):compose_yaml("services:\n  app: !!map {read_only: true}\n")
    def test_yaml_variable_not_approved(self):
        q=compose_yaml("services:\n  app:\n    user: ${APP_USER}\n    read_only: ${READ_ONLY}\n")
        self.assertEqual(q[1]["status"],"inconclusive")
        self.assertEqual(q[2]["status"],"inconclusive")
    def test_yaml_legacy_boolean_not_assumed(self):
        r=compose_yaml("services:\n  app:\n    privileged: no\n    read_only: yes\n")
        self.assertEqual(r[0]["status"],"inconclusive")
        self.assertEqual(r[1]["status"],"inconclusive")
