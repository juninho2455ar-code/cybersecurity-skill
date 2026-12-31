"""Regressões do exemplo, com dados sintéticos e nenhum acesso de rede."""
from io import BytesIO
import json
import os
from pathlib import Path
import stat
import tempfile
import unittest
from unittest.mock import patch
import uuid

from examples import safe_upload as upload


RECORD = '{"title":"Olá","description":"Descrição fictícia"}'.encode()


class FailingStream:
    def read(self, length):
        raise OSError("Falha simulada de leitura")


class PartialStream(BytesIO):
    def read(self, size=-1):
        return super().read(min(2, size))


@unittest.skipUnless(os.name == "posix", "Exemplo usa permissões POSIX.")
class UploadTests(unittest.TestCase):
    def setUp(self):
        self.working = tempfile.TemporaryDirectory()
        self.addCleanup(self.working.cleanup)
        self.root = Path(self.working.name) / "store"
        self.store = upload.UploadStore(self.root)
        self.owner = uuid.uuid4()
        self.other = uuid.uuid4()

    def put(self, data=RECORD, media="application/json", source=None):
        return self.store.save(
            self.owner, source if source is not None else BytesIO(data),
            media_type=media
        )

    def files(self):
        return [p for p in self.root.rglob("*") if p.is_file()]

    def test_valid_read_delete_private(self):
        receipt = self.put()
        self.assertEqual(self.store.read(self.owner, receipt.file_id), RECORD)
        self.assertEqual(receipt.size, len(RECORD))
        file = self.files()[0]
        self.assertEqual(stat.S_IMODE(file.stat().st_mode), 0o600)
        self.assertEqual(stat.S_IMODE(file.parent.stat().st_mode), 0o700)
        self.store.delete(self.owner, receipt.file_id)
        self.assertEqual(self.files(), [])

    def test_partial_reads(self):
        receipt = self.put(source=PartialStream(RECORD))
        self.assertEqual(self.store.read(self.owner, receipt.file_id), RECORD)

    def test_invalid_type_rejected_even_with_valid_body(self):
        with self.assertRaises(upload.UploadRejected):
            self.put(media="text/plain")
        self.assertEqual(self.files(), [])

    def test_wrong_shape_or_invalid_encoding(self):
        cases = (
            b"plain note", b"[]", b'{"title":"A"}',
            b'{"title":"A","description":"B","other":true}',
            b'{"title":12,"description":"B"}',
            b'{"title":" ","description":"B"}',
            b'{"title":"A","description":"B","title":"C"}',
            b'{"title":"A","description":NaN}',
            b'{"title":"A","description":"\\ud800"}',
            b'{"title":"A","description":"\\u0000"}',
            b'\xff\xfe',
        )
        for item in cases:
            with self.subTest(item=item):
                with self.assertRaises(upload.UploadRejected):
                    self.put(item)
        self.assertEqual(self.files(), [])

    def test_length_bounds(self):
        self.put(json.dumps({"title": "x" * 80, "description": "y" * 400}).encode())
        with self.assertRaises(upload.UploadRejected):
            self.put(json.dumps({"title": "x" * 81, "description": "y"}).encode())
        with self.assertRaises(upload.UploadRejected):
            self.put(json.dumps({"title": "x", "description": "y" * 401}).encode())
        self.assertEqual(len(self.files()), 1)

    def test_exact_byte_bound_and_one_above(self):
        raw = RECORD + b" " * (upload.MAX_BYTES - len(RECORD))
        self.assertEqual(self.put(raw).size, upload.MAX_BYTES)
        with self.assertRaises(upload.UploadRejected):
            self.put(raw + b" ")
        self.assertEqual(len(self.files()), 1)

    def test_stream_failure_leaves_no_files(self):
        with self.assertRaises(OSError):
            self.put(source=FailingStream())
        self.assertEqual(self.files(), [])

    def test_storage_failure_cleans_pending_files(self):
        with patch.object(upload.os, "fsync", side_effect=OSError("simulado")):
            with self.assertRaises(OSError):
                self.put()
        self.assertEqual(self.files(), [])
        self.assertEqual(list(self.root.rglob(".pending-*")), [])

    def test_publish_failure_cleans_pending_files(self):
        with patch.object(upload.os, "link", side_effect=OSError("simulado")):
            with self.assertRaises(OSError):
                self.put()
        self.assertEqual(self.files(), [])

    def test_collision_does_not_overwrite_original(self):
        first = self.put()
        with patch.object(upload.uuid, "uuid4", return_value=first.file_id):
            with self.assertRaises(FileExistsError):
                self.put(b'{"title":"Novo","description":"Outro"}')
        self.assertEqual(self.store.read(self.owner, first.file_id), RECORD)
        self.assertEqual(len(self.files()), 1)

    def test_tenant_namespace_controls_read_delete(self):
        receipt = self.put()
        self.store.save(self.other, BytesIO(RECORD), media_type="application/json")
        with self.assertRaises(FileNotFoundError):
            self.store.read(self.other, receipt.file_id)
        with self.assertRaises(FileNotFoundError):
            self.store.delete(self.other, receipt.file_id)
        self.assertEqual(self.store.read(self.owner, receipt.file_id), RECORD)

    def test_invalid_identity_rejected(self):
        with self.assertRaises(PermissionError):
            self.store.save(str(self.owner), BytesIO(RECORD), media_type="application/json")
        self.assertEqual(self.files(), [])

    def test_symbolic_link_not_a_storage_root(self):
        alias = self.root.parent / "alias"
        alias.symlink_to(self.root, target_is_directory=True)
        with self.assertRaises(PermissionError):
            upload.UploadStore(alias)

    def test_changed_file_permissions_rejected(self):
        receipt = self.put()
        stored = self.files()[0]
        stored.chmod(0o644)
        with self.assertRaises(PermissionError):
            self.store.read(self.owner, receipt.file_id)

    def test_insecure_directory_rejected(self):
        self.root.chmod(0o755)
        with self.assertRaises(PermissionError):
            upload.UploadStore(self.root)
        with self.assertRaises(PermissionError):
            self.put()


if __name__ == "__main__":
    unittest.main()
