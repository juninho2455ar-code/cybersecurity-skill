"""Regressões de recuperação exclusivamente sintéticas e locais."""
from datetime import datetime, timedelta, timezone
import importlib.util
import json
from pathlib import Path
import sqlite3
import subprocess
import sys
import unittest
from unittest.mock import patch

SCRIPT = Path(__file__).resolve().parents[1] / "examples" / "restore_lab.py"
SPEC = importlib.util.spec_from_file_location("sent_restore_lab", SCRIPT)
restore = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = restore
SPEC.loader.exec_module(restore)


def retention():
    return restore.RetentionState(20, frozenset({4}), frozenset({3}))


def ids(path):
    with restore.closing(restore._connect(path, readonly=True)) as conn:
        return conn.execute("SELECT id,hold FROM records ORDER BY id").fetchall()


def rehash(lab):
    # Simula inconsistência de conteúdo sem alterar o formato do manifesto.
    # Hash não autentica; validações semânticas adicionais devem impedir a cópia.
    manifest = json.loads(lab.manifest.read_text())
    manifest["size"], manifest["sha256"] = restore._file_digest(lab.backup)
    lab.manifest.write_text(json.dumps(manifest))


class RestoreLabTests(unittest.TestCase):
    def test_happy_path_retention_and_source_unchanged(self):
        with restore.RestoreLab() as lab:
            manifest = lab.create_backup()
            incident_at, seq = lab.simulate_post_backup()
            source_before = lab.source.read_bytes()
            snapshot_before = lab.backup.read_bytes()
            report = lab.restore(retention(), incident_at, seq)
            self.assertEqual(report["result"], "synthetic_restore_verified")
            self.assertEqual(report["snapshot_records"], 4)
            self.assertEqual(report["restored_records_after_retention"], 2)
            self.assertEqual(report["removed_by_retention"], 2)
            self.assertEqual(report["holds_preserved_or_applied"], 2)
            self.assertEqual(report["synthetic_insertions_after_snapshot"], 1)
            self.assertFalse(report["production_objectives_verified"])
            self.assertGreaterEqual(report["observed_stage_restore_seconds"], 0)
            self.assertGreaterEqual(report["observed_snapshot_age_seconds"], 0)
            self.assertEqual(ids(lab.stage), [(2, 1), (3, 1)])
            self.assertEqual(ids(lab.source), [(1, 0), (2, 1), (3, 0), (4, 0), (5, 0)])
            self.assertEqual(lab.source.read_bytes(), source_before)
            self.assertEqual(lab.backup.read_bytes(), snapshot_before)
            self.assertEqual(restore._file_digest(lab.backup), (manifest["size"], manifest["sha256"]))
            self.assertNotEqual(lab.source, lab.stage)

    def test_restore_with_source_unavailable(self):
        with restore.RestoreLab() as lab:
            lab.create_backup()
            incident, seq = lab.simulate_post_backup()
            lab.source.unlink()  # arquivo criado no diretório temporário do caso
            result = lab.restore(retention(), incident, seq)
            self.assertEqual(result["restored_records_after_retention"], 2)
            self.assertFalse(lab.source.exists())

    def test_missing_backup_fails_without_touching_source(self):
        with restore.RestoreLab() as lab:
            lab.create_backup()
            incident, seq = lab.simulate_post_backup()
            source = lab.source.read_bytes()
            lab.backup.unlink()
            with self.assertRaises(restore.LabError):
                lab.restore(retention(), incident, seq)
            self.assertFalse(lab.stage.exists())
            self.assertEqual(source, lab.source.read_bytes())

    def test_missing_manifest_fails(self):
        with restore.RestoreLab() as lab:
            lab.create_backup()
            lab.manifest.unlink()
            with self.assertRaises(restore.LabError):
                lab.restore(retention(), datetime.now(timezone.utc), 4)
            self.assertFalse(lab.stage.exists())

    def test_altered_backup_checksum_fails_and_valid_copy_recovers(self):
        with restore.RestoreLab() as lab:
            lab.create_backup()
            incident, seq = lab.simulate_post_backup()
            original = lab.backup.read_bytes()
            tampered = bytearray(original)
            tampered[-1] ^= 1
            lab.backup.write_bytes(tampered)
            with self.assertRaisesRegex(restore.LabError, "backup_digest_mismatch"):
                lab.restore(retention(), incident, seq)
            self.assertFalse(lab.stage.exists())
            # Substituto sintético íntegro separado; não reexecuta contra fonte real.
            lab.backup.write_bytes(original)
            self.assertEqual(lab.restore(retention(), incident, seq)["result"],
                             "synthetic_restore_verified")

    def test_altered_backup_size_fails(self):
        with restore.RestoreLab() as lab:
            lab.create_backup()
            with lab.backup.open("ab") as file:
                file.write(b"synthetic-extra")
            with self.assertRaisesRegex(restore.LabError, "backup_digest_mismatch"):
                lab.restore(retention(), datetime.now(timezone.utc), 4)
            self.assertFalse(lab.stage.exists())

    def test_manifest_rejects_duplicate_key_wrong_types_and_missing_key(self):
        for change in (
            lambda m: json.dumps(m).replace('"schema": 1', '"schema": 1, "schema": 1'),
            lambda m: json.dumps(dict(m, schema=True)),
            lambda m: json.dumps(dict(m, size="invalid")),
            lambda m: json.dumps({k: v for k, v in m.items() if k != "sha256"}),
        ):
            with self.subTest(change=change):
                with restore.RestoreLab() as lab:
                    manifest = lab.create_backup()
                    lab.manifest.write_text(change(manifest))
                    with self.assertRaisesRegex(restore.LabError, "manifest_invalid"):
                        lab.restore(retention(), datetime.now(timezone.utc), 4)
                    self.assertFalse(lab.stage.exists())

    def test_manifest_oversized_invalid(self):
        with restore.RestoreLab() as lab:
            lab.create_backup()
            lab.manifest.write_bytes(b" " * (restore.MAX_MANIFEST + 1))
            with self.assertRaises(restore.LabError):
                lab.restore(retention(), datetime.now(timezone.utc), 4)
            self.assertFalse(lab.stage.exists())

    def test_wrong_snapshot_content_with_updated_file_hash_fails(self):
        with restore.RestoreLab() as lab:
            lab.create_backup()
            with restore.closing(sqlite3.connect(lab.backup)) as conn, conn:
                conn.execute("UPDATE records SET payload='synthetic-modified' WHERE id=3")
            rehash(lab)
            with self.assertRaisesRegex(restore.LabError, "snapshot_mismatch"):
                lab.restore(retention(), datetime.now(timezone.utc), 4)
            self.assertFalse(lab.stage.exists())

    def test_schema_version_mismatch_and_cleanup(self):
        with restore.RestoreLab() as lab:
            lab.create_backup()
            with restore.closing(sqlite3.connect(lab.backup)) as conn:
                conn.execute("PRAGMA user_version=2")
            rehash(lab)
            with self.assertRaisesRegex(restore.LabError, "schema_version_mismatch"):
                lab.restore(retention(), datetime.now(timezone.utc), 4)
            self.assertFalse(lab.stage.exists())

    def test_unexpected_schema_object_rejected(self):
        with restore.RestoreLab() as lab:
            lab.create_backup()
            with restore.closing(sqlite3.connect(lab.backup)) as conn, conn:
                conn.execute("CREATE TABLE sqlitex_extra (id INTEGER)")
            rehash(lab)
            with self.assertRaisesRegex(restore.LabError, "schema_mismatch"):
                lab.restore(retention(), datetime.now(timezone.utc), 4)
            self.assertFalse(lab.stage.exists())

    def test_foreign_key_integrity_checked_separately(self):
        with restore.RestoreLab() as lab:
            lab.create_backup()
            with restore.closing(sqlite3.connect(lab.backup)) as conn, conn:
                # Fixture deliberadamente inconsistente na cópia sintética.
                conn.execute("PRAGMA foreign_keys=OFF")
                conn.execute("UPDATE records SET account_id=999 WHERE id=3")
            rehash(lab)
            with self.assertRaisesRegex(restore.LabError, "foreign_key_invalid"):
                lab.restore(retention(), datetime.now(timezone.utc), 4)
            self.assertFalse(lab.stage.exists())

    def test_dynamic_sqlite_type_invalid_rejected(self):
        with restore.RestoreLab() as lab:
            lab.create_backup()
            with restore.closing(sqlite3.connect(lab.backup)) as conn, conn:
                conn.execute("UPDATE records SET keep_until_day='synthetic-invalid' WHERE id=3")
            rehash(lab)
            with self.assertRaisesRegex(restore.LabError, "record_type_invalid"):
                lab.restore(retention(), datetime.now(timezone.utc), 4)
            self.assertFalse(lab.stage.exists())

    def test_conflicting_current_retention_policy_fails_closed(self):
        with restore.RestoreLab() as lab:
            lab.create_backup()
            conflicting = restore.RetentionState(20, frozenset({2}), frozenset({2}))
            with self.assertRaisesRegex(restore.LabError, "retention_conflict"):
                lab.restore(conflicting, datetime.now(timezone.utc), 4)
            self.assertFalse(lab.stage.exists())

    def test_old_hold_conflicting_with_current_erase_fails_closed(self):
        with restore.RestoreLab() as lab:
            lab.create_backup()
            conflict = restore.RetentionState(20, frozenset({2}))
            with self.assertRaisesRegex(restore.LabError, "retention_conflict"):
                lab.restore(conflict, datetime.now(timezone.utc), 4)
            self.assertFalse(lab.stage.exists())

    def test_current_hold_not_in_snapshot_blocks_stage(self):
        with restore.RestoreLab() as lab:
            lab.create_backup()
            incident, seq = lab.simulate_post_backup()
            with self.assertRaisesRegex(restore.LabError, "required_hold_not_in_snapshot"):
                lab.restore(restore.RetentionState(20, hold_ids=frozenset({5})), incident, seq)
            self.assertFalse(lab.stage.exists())

    def test_restore_copy_failure_cleans_stage_and_can_retry(self):
        with restore.RestoreLab() as lab:
            lab.create_backup()
            incident, seq = lab.simulate_post_backup()
            with patch.object(restore, "_copy_database", side_effect=restore.LabError("simulated")):
                with self.assertRaisesRegex(restore.LabError, "simulated"):
                    lab.restore(retention(), incident, seq)
            self.assertFalse(lab.stage.exists())
            self.assertEqual(lab.restore(retention(), incident, seq)["result"],
                             "synthetic_restore_verified")

    def test_backup_copy_failure_cleans_owned_files_and_can_retry(self):
        with restore.RestoreLab() as lab:
            with patch.object(restore, "_copy_database", side_effect=restore.LabError("simulated")):
                with self.assertRaisesRegex(restore.LabError, "simulated"):
                    lab.create_backup()
            self.assertFalse(lab.backup.exists())
            self.assertFalse(lab.manifest.exists())
            self.assertTrue(lab.source.exists())
            self.assertEqual(lab.create_backup()["record_count"], 4)

    def test_backup_and_stage_not_overwritten(self):
        with restore.RestoreLab() as lab:
            lab.create_backup()
            backup_bytes = lab.backup.read_bytes()
            with self.assertRaisesRegex(restore.LabError, "destination_unavailable"):
                lab.create_backup()
            self.assertEqual(lab.backup.read_bytes(), backup_bytes)
            incident, seq = lab.simulate_post_backup()
            lab.restore(retention(), incident, seq)
            staged = lab.stage.read_bytes()
            with self.assertRaisesRegex(restore.LabError, "destination_unavailable"):
                lab.restore(retention(), incident, seq)
            self.assertEqual(lab.stage.read_bytes(), staged)

    def test_invalid_incident_marker_blocks(self):
        with restore.RestoreLab() as lab:
            manifest = lab.create_backup()
            prior = datetime.fromisoformat(manifest["captured_at"]) - timedelta(seconds=1)
            for incident, seq in ((prior, 4), (datetime.now(timezone.utc), 3),
                                  (datetime.now(), 4)):
                with self.assertRaisesRegex(restore.LabError, "incident_marker_invalid"):
                    lab.restore(retention(), incident, seq)
            self.assertFalse(lab.stage.exists())

    def test_temporary_directory_cleanup(self):
        with restore.RestoreLab() as lab:
            root = lab.root
            lab.create_backup()
            lab.restore(retention(), datetime.now(timezone.utc), 4)
            self.assertTrue(root.exists())
        self.assertFalse(root.exists())

    def test_run_cli_disallows_external_paths(self):
        p = subprocess.run([sys.executable, "-B", str(SCRIPT), "ignored-path"],
                           capture_output=True, text=True, timeout=6)
        self.assertEqual(p.returncode, 2)
        self.assertNotIn("ignored-path", p.stdout + p.stderr)

    def test_run_cli_success_does_not_expose_data(self):
        p = subprocess.run([sys.executable, "-B", str(SCRIPT)],
                           capture_output=True, text=True, timeout=6)
        self.assertEqual(p.returncode, 0)
        result = json.loads(p.stdout)
        self.assertTrue(result["source_file_unchanged_by_restore"])
        self.assertFalse(result["production_objectives_verified"])
        self.assertNotIn("synthetic-hold", p.stdout + p.stderr)


if __name__ == "__main__":
    unittest.main()
