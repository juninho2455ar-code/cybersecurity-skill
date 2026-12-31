import tempfile
import unittest
from pathlib import Path
from scripts.validate_package import validate

class PackageTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
    def run_check(self):
        return validate(self.root, required={"a.md"}, directories=set())
    def test_valid_relative(self):
        (self.root / "a.md").write_text("[b](b.md) [x](https://example.invalid)")
        (self.root / "b.md").write_text("# b")
        self.assertEqual(self.run_check()["status"], "ok")
        self.assertEqual(self.run_check()["internal_links"], 1)
    def test_missing_link(self):
        (self.root / "a.md").write_text("[b](b.md)")
        self.assertEqual(self.run_check()["status"], "failed")
    def test_path_outside(self):
        (self.root / "a.md").write_text("[b](../b.md)")
        self.assertEqual(self.run_check()["status"], "failed")
    def test_percent_encoded_path(self):
        (self.root / "a.md").write_text("[b](%62.md)")
        (self.root / "b.md").write_text("# b")
        self.assertEqual(self.run_check()["status"], "ok")
    def test_symlink(self):
        (self.root / "a.md").write_text("# a")
        (self.root / "alias").symlink_to(self.root / "a.md")
        self.assertEqual(self.run_check()["status"], "failed")
    def test_empty(self):
        (self.root / "a.md").touch()
        self.assertEqual(self.run_check()["status"], "failed")
    def test_fence(self):
        (self.root / "a.md").write_text("# a\n```\n[example](no.md)\n```\n")
        self.assertEqual(self.run_check()["status"], "ok")
