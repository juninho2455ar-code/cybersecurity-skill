import tempfile
import unittest
from pathlib import Path
from scripts.control_catalog import build
class CatalogTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)/"root";self.root.mkdir()
        for n in ("policies","runbooks","checklists"):(self.root/n).mkdir()
    def test_valid(self):
        (self.root/"policies"/"a.md").write_text("| TEST-01 | Regra | evidencia |\n### TEST-02 — Outra")
        self.assertEqual([x["control_id"] for x in build(self.root)],["TEST-01","TEST-02"])
        self.assertTrue(all(x["evidence_status"]=="not_project_tested" for x in build(self.root)))
    def test_duplicate(self):
        (self.root/"policies"/"a.md").write_text("### TEST-01 — A\n### TEST-01 — B")
        with self.assertRaises(ValueError):build(self.root)
    def test_symlink_dir(self):
        outside=Path(self.tmp.name)/"outside";outside.mkdir()
        (outside/"a.md").write_text("### TEST-01 — secret")
        (self.root/"policies").rmdir();(self.root/"policies").symlink_to(outside, target_is_directory=True)
        with self.assertRaises(ValueError):build(self.root)
    def test_symlink_file(self):
        outside=Path(self.tmp.name)/"a.md";outside.write_text("### TEST-01 — secret")
        (self.root/"policies"/"a.md").symlink_to(outside)
        with self.assertRaises(ValueError):build(self.root)
