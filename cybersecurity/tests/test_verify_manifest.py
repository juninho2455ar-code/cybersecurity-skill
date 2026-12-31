import hashlib,tempfile,unittest
from pathlib import Path
from scripts.verify_manifest import verify

class ManifestTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name);self.file=self.root/"example.md";self.file.write_text("synthetic")
        self.manifest=self.root/"MANIFEST.sha256"
        self.hash=hashlib.sha256(self.file.read_bytes()).hexdigest()
        self.manifest.write_text(f"{self.hash}  example.md\n")
    def test_valid(self):self.assertEqual(verify(self.root)["status"],"ok")
    def test_altered(self):
        self.file.write_text("different");self.assertEqual(verify(self.root)["status"],"failed")
    def test_missing(self):
        self.file.unlink();self.assertEqual(verify(self.root)["status"],"failed")
    def test_extra(self):
        (self.root/"extra").write_text("synthetic");self.assertEqual(verify(self.root)["status"],"failed")
    def test_symlink(self):
        (self.root/"alias").symlink_to(self.file);self.assertEqual(verify(self.root)["status"],"failed")
    def test_path_outside(self):
        self.manifest.write_text(f"{self.hash}  ../example.md\n");self.assertEqual(verify(self.root)["status"],"failed")
    def test_duplicate(self):
        self.manifest.write_text(f"{self.hash}  example.md\n"*2);self.assertEqual(verify(self.root)["status"],"failed")
    def test_empty(self):
        self.manifest.write_text("");self.assertEqual(verify(self.root)["status"],"failed")

    def test_symlink_with_ignored_name(self):
        (self.root/"__pycache__").symlink_to(self.root, target_is_directory=True)
        self.assertEqual(verify(self.root)["status"],"failed")
