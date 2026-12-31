"""Testes isolados de manifesto; sem segredos reais, sem chamadas de rede."""
import copy
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "check_config.py"
SPEC = importlib.util.spec_from_file_location("sent_check_config", SCRIPT)
check = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(check)


def full():
    obj = check.template()
    obj["scope"] = dict.fromkeys(check.SCOPES, True)
    obj["facts"] = dict.fromkeys(check.RULES, True)
    return obj


class CheckConfigTests(unittest.TestCase):
    def test_template_is_unassessed(self):
        report = check.evaluate(check.template())
        self.assertEqual(report["summary"]["not_assessed"], len(check.RULES))
        self.assertEqual(report["result"], "declarations_pending")
        self.assertIn("nao verifica", report["assurance"])

    def test_complete_is_only_declarations_complete(self):
        report = check.evaluate(full())
        self.assertEqual(report["result"], "declarations_complete")
        self.assertEqual(report["summary"]["declared_ok"], len(check.RULES))
        self.assertNotIn("verified", report["result"])

    def test_one_gap_blocks_complete(self):
        obj = full()
        obj["facts"]["INF-09"] = False
        self.assertEqual(check.evaluate(obj)["summary"]["declared_gap"], 1)
        self.assertEqual(check.evaluate(obj)["result"], "declarations_pending")

    def test_unknown_blocks_complete(self):
        obj = full()
        obj["facts"]["SEC-04"] = None
        self.assertEqual(check.evaluate(obj)["summary"]["not_assessed"], 1)
        self.assertEqual(check.evaluate(obj)["result"], "declarations_pending")

    def test_explicit_scope_exclusion(self):
        obj = full()
        obj["scope"]["containers"] = False
        for rid, (group, _) in check.RULES.items():
            if group == "containers":
                obj["facts"][rid] = None
        rep = check.evaluate(obj)
        self.assertEqual(rep["summary"]["not_applicable"], 4)
        self.assertEqual(rep["result"], "declarations_complete")

    def test_unknown_scope_cannot_be_excluded(self):
        obj = check.template()
        report = check.evaluate(obj)
        self.assertEqual(report["summary"]["not_applicable"], 0)

    def test_contradiction_rejected(self):
        obj = full()
        obj["scope"]["ci"] = False
        with self.assertRaises(check.InvalidManifest):
            check.evaluate(obj)

    def test_wrong_type_rejected(self):
        for val in ("true", 1, [], {}, 1.0):
            with self.subTest(val=type(val)):
                obj = full()
                obj["facts"]["INF-01"] = val
                with self.assertRaises(check.InvalidManifest):
                    check.evaluate(obj)

    def test_boolean_version_is_not_integer(self):
        obj = full()
        obj["schema"] = True
        with self.assertRaises(check.InvalidManifest):
            check.evaluate(obj)

    def test_required_and_unknown_fields_rejected(self):
        for mut in (lambda x: x["facts"].pop("INF-01"),
                    lambda x: x["facts"].update({"not-a-control": None}),
                    lambda x: x.update({"extra": "synthetic-only"}),
                    lambda x: x["scope"].update({"other": False})):
            obj = full()
            mut(obj)
            with self.assertRaises(check.InvalidManifest):
                check.evaluate(obj)

    def test_duplicate_fields_not_silently_overwritten(self):
        raw = json.dumps(full())
        with self.assertRaises(check.InvalidManifest):
            check.parse(raw.replace('"schema": 1', '"schema": 2, "schema": 1').encode())

    def test_malformed_and_non_json(self):
        for raw in (b'{', b'\xff', b'[]', b'{"x": NaN}', b'[' * 3500):
            with self.subTest(raw_len=len(raw)):
                with self.assertRaises(check.InvalidManifest):
                    check.parse(raw)

    def test_size_limit(self):
        with self.assertRaises(check.InvalidManifest):
            check.parse(b' ' * (check.MAX_BYTES + 1))

    def test_parse_roundtrip_and_nonmutation(self):
        obj = full()
        original = copy.deepcopy(obj)
        parsed = check.parse(json.dumps(obj).encode())
        check.evaluate(parsed)
        self.assertEqual(parsed, original)
        self.assertEqual(obj, original)

    def test_every_control_has_single_output(self):
        rows = check.evaluate(full())["controls"]
        self.assertEqual({row["control"] for row in rows}, set(check.RULES))
        self.assertEqual(len(rows), len(check.RULES))
        self.assertTrue(all(set(row) == {"control", "description", "status"} for row in rows))

    def run_cli(self, *args):
        return subprocess.run([sys.executable, str(SCRIPT), *args],
                              capture_output=True, text=True, timeout=4)

    def test_cli_template(self):
        p = self.run_cli("--template")
        self.assertEqual(p.returncode, 0)
        self.assertEqual(json.loads(p.stdout), check.template())

    @unittest.skipUnless(hasattr(os, "O_NOFOLLOW") and hasattr(os, "O_NONBLOCK"),
                         "Requer proteção POSIX no arquivo local")
    def test_cli_exit_codes_and_no_mutation(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "manifest.json"
            org = json.dumps(full())
            path.write_text(org)
            p = self.run_cli("--input", str(path))
            self.assertEqual(p.returncode, 0)
            self.assertEqual(path.read_text(), org)
            path.write_text(json.dumps(check.template()))
            p = self.run_cli("--input", str(path))
            self.assertEqual(p.returncode, 1)
            self.assertEqual(json.loads(p.stdout)["result"], "declarations_pending")

    @unittest.skipUnless(hasattr(os, "O_NOFOLLOW") and hasattr(os, "O_NONBLOCK"),
                         "Requer proteção POSIX no arquivo local")
    def test_cli_invalid_no_reflection(self):
        with tempfile.TemporaryDirectory() as tmp:
            marker = "SYNTHETIC_MARKER_NOT_A_SECRET"
            path = Path(tmp) / (marker + ".json")
            path.write_text('{"schema": "' + marker + '"}')
            p = self.run_cli("--input", str(path))
            self.assertEqual(p.returncode, 2)
            self.assertNotIn(marker, p.stdout + p.stderr)
            p = self.run_cli(marker)
            self.assertEqual(p.returncode, 2)
            self.assertNotIn(marker, p.stdout + p.stderr)

    @unittest.skipUnless(hasattr(os, "O_NOFOLLOW") and hasattr(os, "O_NONBLOCK"),
                         "Requer proteção POSIX no arquivo local")
    def test_cli_rejects_nonregular_and_final_symlink(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            path = d / "manifest.json"
            path.write_text(json.dumps(full()))
            symlink = d / "link.json"
            symlink.symlink_to(path)
            for invalid in (d, symlink, d / "missing"):
                with self.subTest(target=invalid.name):
                    self.assertEqual(self.run_cli("--input", str(invalid)).returncode, 2)

    @unittest.skipUnless(hasattr(os, "mkfifo") and hasattr(os, "O_NOFOLLOW")
                         and hasattr(os, "O_NONBLOCK"), "Requer FIFO POSIX")
    def test_cli_does_not_block_fifo(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "named_pipe"
            os.mkfifo(path)
            self.assertEqual(self.run_cli("--input", str(path)).returncode, 2)

    @unittest.skipUnless(hasattr(os, "O_NOFOLLOW") and hasattr(os, "O_NONBLOCK"),
                         "Requer proteção POSIX no arquivo local")
    def test_cli_oversized_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "big.json"
            path.write_bytes(b" " * (check.MAX_BYTES + 1))
            self.assertEqual(self.run_cli("--input", str(path)).returncode, 2)


if __name__ == "__main__":
    unittest.main()
