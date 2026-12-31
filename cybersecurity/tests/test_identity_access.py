"""Testes de propriedades em objetos locais; nenhum alvo de rede."""
import unittest
from unittest.mock import patch
from concurrent.futures import ThreadPoolExecutor

from examples.identity_access import (
    Denied,
    Document,
    IdentityAccess,
    InvalidInput,
    VerifiedIdentity,
)


class FakeClock:
    def __init__(self):
        self.now = 1000.0

    def __call__(self):
        return self.now

    def tick(self, seconds):
        self.now += seconds


class IdentityTests(unittest.TestCase):
    def setUp(self):
        self.clock = FakeClock()
        self.app = IdentityAccess(clock=self.clock, absolute_seconds=100,
                                  idle_seconds=20, stepup_seconds=8)
        self.app._provision_membership("alice", "org-a", "member")
        self.app._provision_membership("alice", "org-b", "viewer")
        self.app._provision_membership("ana", "org-a", "admin")
        self.app._provision_membership("bruno", "org-b", "member")
        self.app._provision_membership("carla", "org-a", "viewer")
        self.app._seed_document(Document("org-a", "mesmo-id", "alice", "Documento A"))
        self.app._seed_document(Document("org-b", "mesmo-id", "bruno", "Documento B"))
        self.app._seed_document(Document("org-b", "so-b", "bruno", "Outro B"))
        self.app._seed_document(Document("org-a", "so-ana", "ana", "Outro A"))
        self.app._seed_document(Document("org-a", "so-carla", "carla", "Leitura"))
        self.alice = self.login("alice", "org-a")
        self.ana = self.login("ana", "org-a", True)
        self.bruno = self.login("bruno", "org-b")

    def login(self, subject, tenant, mfa=False):
        return self.app._issue_after_verified_login(VerifiedIdentity(subject, mfa), tenant)

    def test_positive_owner_read_and_edit(self):
        self.assertEqual(self.app.read_document(self.alice, "mesmo-id")["title"], "Documento A")
        self.assertEqual(self.app.update_document(self.alice, "mesmo-id", {"title": "Novo A"})["title"], "Novo A")
        self.assertEqual(self.app.read_document(self.bruno, "mesmo-id")["title"], "Documento B")

    def test_unknown_membership_denied_even_with_mfa(self):
        with self.assertRaises(Denied):
            self.login("carla", "org-b", True)

    def test_admin_login_requires_verified_mfa(self):
        with self.assertRaises(Denied):
            self.login("ana", "org-a", False)

    def test_admin_stays_within_tenant(self):
        with self.assertRaises(Denied):
            self.app.read_document(self.ana, "so-b")
        self.assertEqual(self.app.read_document(self.ana, "mesmo-id")["title"], "Documento A")
        self.assertEqual(self.app.read_document(self.ana, "so-ana")["title"], "Outro A")

    def test_same_tenant_different_owner_denied(self):
        with self.assertRaises(Denied):
            self.app.read_document(self.alice, "so-ana")
        with self.assertRaises(Denied):
            self.app.update_document(self.alice, "so-ana", {"title": "Novo"})

    def test_viewer_only_reads_owned_document(self):
        t = self.login("carla", "org-a")
        self.assertEqual(self.app.read_document(t, "so-carla")["title"], "Leitura")
        with self.assertRaises(Denied):
            self.app.update_document(t, "so-carla", {"title": "Novo"})
        with self.assertRaises(Denied):
            self.app.read_document(t, "mesmo-id")

    def test_multiple_memberships_do_not_mix_permissions(self):
        t = self.login("alice", "org-b")
        with self.assertRaises(Denied):
            self.app.read_document(t, "mesmo-id")
        self.assertEqual(self.app.list_documents(t), [])

    def test_explicit_projection(self):
        self.assertEqual(set(self.app.read_document(self.alice, "mesmo-id")), {"id", "title"})
        self.assertEqual(set(self.app.export_documents(self.ana)[0]), {"id", "title"})

    def test_invalid_privileged_fields_rejected_without_mutation(self):
        for field in ("tenant", "owner", "internal_note", "role"):
            with self.subTest(field=field), self.assertRaises(InvalidInput):
                self.app.update_document(self.alice, "mesmo-id", {"title": "Alterado", field: "org-b"})
        self.assertEqual(self.app.read_document(self.alice, "mesmo-id")["title"], "Documento A")

    def test_invalid_titles_rejected(self):
        for title in (None, 3, "", " ", "a" * 101):
            with self.subTest(title=title), self.assertRaises(InvalidInput):
                self.app.update_document(self.alice, "mesmo-id", {"title": title})

    def test_lists_and_bulk_are_scoped(self):
        self.assertEqual([d["id"] for d in self.app.list_documents(self.alice)], ["mesmo-id"])
        self.assertEqual([d["id"] for d in self.app.list_documents(self.ana)],
                         ["mesmo-id", "so-ana", "so-carla"])
        self.assertEqual(len(self.app.read_bulk(self.ana, ["mesmo-id", "so-ana"])), 2)
        for foreign in ("so-ana", "so-b", "nao-existe"):
            with self.subTest(foreign=foreign), self.assertRaises(Denied):
                self.app.read_bulk(self.alice, ["mesmo-id", foreign])

    def test_batch_and_list_limits(self):
        for ids in ([], ["mesmo-id"] * 21, "mesmo-id"):
            with self.subTest(ids=ids), self.assertRaises(InvalidInput):
                self.app.read_bulk(self.alice, ids)
        for limit in (0, -1, 101, True, "20"):
            with self.subTest(limit=limit), self.assertRaises(InvalidInput):
                self.app.list_documents(self.alice, limit=limit)

    def test_non_admin_cannot_export_even_with_mfa(self):
        t = self.login("alice", "org-a", True)
        with self.assertRaises(Denied):
            self.app.export_documents(t)

    def test_sensitive_export_requires_fresh_mfa(self):
        self.clock.tick(8)
        with self.assertRaises(Denied):
            self.app.export_documents(self.ana)
        # Sessão continua válida para leitura normal.
        self.app.read_document(self.ana, "mesmo-id")
        fresh = self.app._rotate_after_verified_reauthentication(
            self.ana, VerifiedIdentity("ana", True))
        self.assertEqual(len(self.app.export_documents(fresh)), 3)
        with self.assertRaises(Denied):
            self.app.export_documents(self.ana)

    def test_reauth_requires_same_subject_and_mfa(self):
        for identity in (VerifiedIdentity("alice", True), VerifiedIdentity("ana", False)):
            with self.subTest(identity=identity), self.assertRaises(Denied):
                self.app._rotate_after_verified_reauthentication(self.ana, identity)
        self.assertEqual(len(self.app.export_documents(self.ana)), 3)

    def test_logout_revokes_session_for_all_operations(self):
        self.app.logout(self.alice)
        for call in (lambda: self.app.read_document(self.alice, "mesmo-id"),
                     lambda: self.app.update_document(self.alice, "mesmo-id", {"title": "x"}),
                     lambda: self.app.list_documents(self.alice),
                     lambda: self.app.enqueue_update(self.alice, "mesmo-id", {"title": "x"})):
            with self.assertRaises(Denied):
                call()
        self.assertEqual(self.app.read_document(self.ana, "mesmo-id")["title"], "Documento A")

    def test_idle_expiration_boundary(self):
        self.clock.tick(19)
        self.app.read_document(self.alice, "mesmo-id")
        self.clock.tick(20)
        with self.assertRaises(Denied):
            self.app.read_document(self.alice, "mesmo-id")

    def test_denied_request_does_not_keep_idle_session_alive(self):
        self.clock.tick(19)
        with self.assertRaises(Denied):
            self.app.read_document(self.alice, "so-b")
        self.clock.tick(1)
        with self.assertRaises(Denied):
            self.app.read_document(self.alice, "mesmo-id")

    def test_absolute_expiration_even_when_active(self):
        for _ in range(10):
            self.clock.tick(9)
            self.app.read_document(self.alice, "mesmo-id")
        self.clock.tick(10)
        with self.assertRaises(Denied):
            self.app.read_document(self.alice, "mesmo-id")

    def test_promotion_or_demotion_requires_new_session(self):
        self.app._provision_membership("alice", "org-a", "admin")
        with self.assertRaises(Denied):
            self.app.read_document(self.alice, "mesmo-id")
        with self.assertRaises(Denied):
            self.login("alice", "org-a")
        promoted = self.login("alice", "org-a", True)
        self.assertEqual(len(self.app.export_documents(promoted)), 3)
        self.app._provision_membership("alice", "org-a", "viewer")
        with self.assertRaises(Denied):
            self.app.export_documents(promoted)
        demoted = self.login("alice", "org-a")
        with self.assertRaises(Denied):
            self.app.update_document(demoted, "mesmo-id", {"title": "Novo"})

    def test_removal_of_one_membership_does_not_remove_other(self):
        other = self.login("alice", "org-b")
        self.app._provision_membership("alice", "org-a", None)
        with self.assertRaises(Denied):
            self.app.read_document(self.alice, "mesmo-id")
        self.assertEqual(self.app.list_documents(other), [])

    def test_account_disable_revokes_all_tenant_sessions(self):
        other = self.login("alice", "org-b")
        self.app._disable_account("alice")
        for token in (self.alice, other):
            with self.assertRaises(Denied):
                self.app.list_documents(token)
        with self.assertRaises(Denied):
            self.login("alice", "org-b")

    def test_raw_bearer_not_retained_as_store_key(self):
        self.assertNotIn(self.alice, self.app._sessions)
        self.assertEqual(len(self.app._sessions), 3)
        self.assertTrue(all(len(key) == 64 for key in self.app._sessions))

    def test_unknown_or_malformed_token_denied(self):
        for token in ("", "a" * 43, "ç" * 43, None):
            with self.subTest(token=token), self.assertRaises(Denied):
                self.app.list_documents(token)

    def test_queued_job_updates_owned_document_once(self):
        job_id = self.app.enqueue_update(self.alice, "mesmo-id", {"title": "Fila A"})
        self.assertEqual(self.app._run_job(job_id)["title"], "Fila A")
        with self.assertRaises(Denied):
            self.app._run_job(job_id)
        self.assertEqual(self.app.read_document(self.bruno, "mesmo-id")["title"], "Documento B")

    def test_queued_job_revalidates_authorization_after_role_change(self):
        job_id = self.app.enqueue_update(self.alice, "mesmo-id", {"title": "Fila A"})
        self.app._provision_membership("alice", "org-a", "viewer")
        with self.assertRaises(Denied):
            self.app._run_job(job_id)
        self.assertEqual(self.app.read_document(self.ana, "mesmo-id")["title"], "Documento A")

    def test_queued_job_canceled_after_logout(self):
        job_id = self.app.enqueue_update(self.alice, "mesmo-id", {"title": "Fila A"})
        self.app.logout(self.alice)
        with self.assertRaises(Denied):
            self.app._run_job(job_id)
        self.assertEqual(self.app.read_document(self.ana, "mesmo-id")["title"], "Documento A")

    def test_queued_job_does_not_refresh_human_idle_timeout(self):
        job_id = self.app.enqueue_update(self.alice, "mesmo-id", {"title": "Fila A"})
        self.clock.tick(19)
        self.app._run_job(job_id)
        self.clock.tick(1)
        with self.assertRaises(Denied):
            self.app.read_document(self.alice, "mesmo-id")

    def test_queued_job_rejected_at_submission_for_wrong_owner(self):
        with self.assertRaises(Denied):
            self.app.enqueue_update(self.alice, "so-ana", {"title": "Fila A"})

    def test_duplicate_worker_runs_only_one_result_single_process(self):
        job_id = self.app.enqueue_update(self.alice, "mesmo-id", {"title": "Fila A"})
        def worker():
            try:
                self.app._run_job(job_id)
                return True
            except Denied:
                return False
        with ThreadPoolExecutor(max_workers=4) as pool:
            self.assertEqual(sum(pool.map(lambda _: worker(), range(8))), 1)

    def test_reauthentication_preserves_original_absolute_limit(self):
        for _ in range(10):
            self.clock.tick(9)
            self.app.read_document(self.ana, "mesmo-id")
        fresh = self.app._rotate_after_verified_reauthentication(
            self.ana, VerifiedIdentity("ana", True))
        self.clock.tick(10)
        with self.assertRaises(Denied):
            self.app.list_documents(fresh)

    def test_role_store_failure_does_not_permit_mutation(self):
        with patch.object(self.app, "_role", side_effect=RuntimeError("mock indisponível")):
            with self.assertRaises(RuntimeError):
                self.app.update_document(self.alice, "mesmo-id", {"title": "não gravar"})
        self.assertEqual(self.app.read_document(self.ana, "mesmo-id")["title"], "Documento A")

    def test_job_session_expiry_denies_without_mutation(self):
        job_id = self.app.enqueue_update(self.alice, "mesmo-id", {"title": "não gravar"})
        self.clock.tick(20)
        with self.assertRaises(Denied):
            self.app._run_job(job_id)
        admin = self.login("ana", "org-a", True)
        self.assertEqual(self.app.read_document(admin, "mesmo-id")["title"], "Documento A")

    def test_job_collision_does_not_replace_existing_job(self):
        with patch("examples.identity_access.token_urlsafe",
                   side_effect=["job-local-1", "job-local-1", "job-local-2"]):
            first = self.app.enqueue_update(self.alice, "mesmo-id", {"title": "primeiro"})
            second = self.app.enqueue_update(self.alice, "mesmo-id", {"title": "segundo"})
        self.assertNotEqual(first, second)
        self.assertEqual(self.app._run_job(first)["title"], "primeiro")
        self.assertEqual(self.app._run_job(second)["title"], "segundo")

    def test_invalid_policy_configuration(self):
        for params in ({"idle_seconds": 901}, {"idle_seconds": 0},
                       {"stepup_seconds": 901}, {"absolute_seconds": -1}):
            with self.subTest(params=params), self.assertRaises(ValueError):
                IdentityAccess(**params)


if __name__ == "__main__":
    unittest.main()
