import unittest
from workspace_service import Actor, Denied, Workspace

class AuditFail(list):
    def append(self, item):
        raise OSError("synthetic audit unavailable")

class AuditAppendThenFail(list):
    def append(self, item):
        super().append(item)
        raise OSError("synthetic audit unconfirmed")

class RecordWriteFail(dict):
    def __setitem__(self, key, value):
        raise OSError("synthetic storage unavailable")

class WorkspaceTests(unittest.TestCase):
    def setUp(self):
        self.ws = Workspace()
        self.a = Actor("user-a", "org-a", "editor")
        self.b = Actor("user-b", "org-b", "viewer")

    def test_read_shared_id_tenant_bound(self):
        self.assertEqual(self.ws.read(self.a, "contract-1"), {"label": "Alpha"})
        self.assertEqual(self.ws.read(self.b, "contract-1"), {"label": "Beta"})

    def test_rename_only_own_item_and_audit(self):
        self.assertEqual(self.ws.rename(self.a, "contract-1", "Updated"), {"label": "Updated"})
        self.assertEqual(self.ws.read(self.b, "contract-1"), {"label": "Beta"})
        self.assertEqual(self.ws.records[("org-a", "contract-1")]["owner"], "user-a")
        self.assertEqual(self.ws.audit, [("rename", "org-a", "contract-1")])

    def test_viewer_cannot_rename(self):
        with self.assertRaises(Denied):
            self.ws.rename(self.b, "contract-1", "Changed")
        self.assertEqual(self.ws.read(self.b, "contract-1"), {"label": "Beta"})
        self.assertEqual(self.ws.audit, [])

    def test_context_role_not_authoritative(self):
        adapter = Actor("user-b", "org-b", "editor")
        with self.assertRaises(Denied):
            self.ws.rename(adapter, "contract-1", "Changed")

    def test_unrelated_context_denied(self):
        actor = Actor("user-a", "org-b", "editor")
        for fn in (lambda: self.ws.read(actor, "contract-1"),
                   lambda: self.ws.rename(actor, "contract-1", "Changed"),
                   lambda: self.ws.export(actor)):
            with self.assertRaises(Denied):
                fn()

    def test_export_own_fields_and_tenant(self):
        self.assertEqual(self.ws.export(self.a), [{"label": "Alpha"}])
        self.assertEqual(self.ws.export(self.b), [{"label": "Beta"}])

    def test_current_membership_removed_denies_read_and_export(self):
        del self.ws.roles[("user-a", "org-a")]
        with self.assertRaises(Denied):
            self.ws.read(self.a, "contract-1")
        with self.assertRaises(Denied):
            self.ws.export(self.a)

    def test_unknown_role_default_denied(self):
        self.ws.roles[("user-a", "org-a")] = "future-role"
        with self.assertRaises(Denied):
            self.ws.read(self.a, "contract-1")

    def test_input_validation_state_unchanged(self):
        for bad in ("", "  ", "x"*81, 3):
            with self.subTest(label_type=type(bad).__name__):
                with self.assertRaises(ValueError):
                    self.ws.rename(self.a, "contract-1", bad)
        self.assertEqual(self.ws.read(self.a, "contract-1"), {"label": "Alpha"})
        self.assertEqual(self.ws.audit, [])

    def test_missing_record_denied(self):
        with self.assertRaises(Denied):
            self.ws.read(self.a, "not-present")
        with self.assertRaises(Denied):
            self.ws.rename(self.a, "not-present", "Changed")

    def test_audit_failure_preserves_business_state(self):
        self.ws.audit = AuditFail()
        with self.assertRaises(OSError):
            self.ws.rename(self.a, "contract-1", "Changed")
        self.assertEqual(self.ws.read(self.a, "contract-1"), {"label": "Alpha"})
        self.assertEqual(self.ws.audit, [])

    def test_audit_partial_append_does_not_publish(self):
        self.ws.audit = AuditAppendThenFail()
        with self.assertRaises(OSError):
            self.ws.rename(self.a, "contract-1", "Changed")
        self.assertEqual(self.ws.read(self.a, "contract-1"), {"label": "Alpha"})
        self.assertEqual(self.ws.audit, [])

    def test_retry_after_audit_restored(self):
        self.ws.audit = AuditFail()
        with self.assertRaises(OSError):
            self.ws.rename(self.a, "contract-1", "Changed")
        self.ws.audit = []
        self.assertEqual(self.ws.rename(self.a, "contract-1", "Changed"), {"label": "Changed"})
        self.assertEqual(self.ws.audit, [("rename", "org-a", "contract-1")])

    def test_existing_audit_preserved_in_next_commit(self):
        self.ws.rename(self.a, "contract-1", "First")
        self.ws.rename(self.a, "contract-1", "Second")
        self.assertEqual(len(self.ws.audit), 2)
        self.assertEqual(self.ws.read(self.a, "contract-1"), {"label": "Second"})

    def test_storage_failure_no_success_or_audit(self):
        self.ws.records[("org-a", "contract-1")] = RecordWriteFail(
            {"label": "Alpha", "owner": "user-a"})
        with self.assertRaises(OSError):
            self.ws.rename(self.a, "contract-1", "Changed")
        self.assertEqual(self.ws.read(self.a, "contract-1"), {"label": "Alpha"})
        self.assertEqual(self.ws.audit, [])

if __name__ == "__main__":
    unittest.main()
