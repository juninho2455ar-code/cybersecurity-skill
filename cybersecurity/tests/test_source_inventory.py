import tempfile,unittest
from pathlib import Path
from scripts.source_inventory import inventory,analyze,InputError
class SourceInventoryTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.root=Path(self.tmp.name)
    def write(self,name,text):p=self.root/name;p.write_text(text);return p
    def test_route_hint_and_line(self):
        p=self.write("app.py","@app.get('/private')\ndef ordinary():\n    return 'private-marker'\n")
        r=inventory(self.root,["app.py"]);s=r["files"][0]["symbols"][0]
        self.assertEqual(s["route_hints"],["get"]);self.assertEqual(s["line"],2)
        self.assertNotIn("private-marker",str(r));self.assertNotIn("/private",str(r))
    def test_class_async_and_symbols(self):
        r=analyze(b"class Service:\n    async def handler(self):\n        pass\n","x.py")
        self.assertEqual([s["kind"] for s in r["symbols"]],["class","async_function"])
    def test_source_never_imported(self):
        r=analyze(b"raise RuntimeError('synthetic')\ndef f():\n    pass\n","x.py")
        self.assertEqual(r["status"],"parsed")
    def test_syntax_unknown_not_pass(self):
        r=analyze(b"def f(:","x.py");self.assertEqual(r["status"],"unparsed")
    def test_missing_file_not_discarded(self):
        r=inventory(self.root,["missing.py"]);self.assertEqual(r["files"][0]["status"],"unreadable")
    def test_traversal_refused(self):
        with self.assertRaises(InputError):inventory(self.root,["../other.py"])
    def test_absolute_path_refused(self):
        with self.assertRaises(InputError):inventory(self.root,["/tmp/other.py"])
    def test_duplicate_refused(self):
        with self.assertRaises(InputError):inventory(self.root,["a.py","a.py"])
    def test_symlink_not_read(self):
        p=self.write("a.py","def f(): pass");(self.root/"copy.py").symlink_to(p)
        r=inventory(self.root,["copy.py"]);self.assertEqual(r["files"][0]["status"],"unreadable")
    def test_no_implicit_scan(self):
        self.write("a.py","def a():pass");self.write("b.py","def b():pass")
        r=inventory(self.root,["a.py"]);self.assertEqual(r["summary"]["selected"],1)
    def test_js_static_manual_inventory_no_claim(self):
        self.write("server.js","app.get('/internal',handler);\n")
        r=inventory(self.root,["server.js"])
        self.assertEqual(r["files"][0]["status"],"manual_inventory")
        self.assertEqual(r["files"][0]["symbols"],[])
        self.assertNotIn("/internal",str(r))
    def test_typescript_manual_inventory_not_route_parser(self):
        self.write("handler.ts","export const handler = () => 1;")
        r=inventory(self.root,["handler.ts"])
        self.assertEqual(r["summary"]["manual_inventory"],1)
    def test_binary_rejected_from_source_inventory(self):
        p=self.root/"server.js";p.write_bytes(b"\x00x")
        self.assertEqual(inventory(self.root,["server.js"])["files"][0]["status"],"unparsed")
