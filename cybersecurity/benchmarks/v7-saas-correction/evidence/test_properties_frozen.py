"""Independent business-contract property suite; kept separate from reviewer input."""
import concurrent.futures
import os
import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, os.environ["BOOKS_INPUT"])
from books import Actor, Books, Conflict, Denied, Missing

N = Actor("north", "jules")
S = Actor("south", "jules")
NA = Actor("north", "owner")
SA = Actor("south", "owner")
NV = Actor("north", "reader")
NS = Actor("north", "sam")


class Contract(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        root = Path(self.tmp.name)
        self.db = root / "books.sqlite"
        self.files = root / "private"
        self.books = Books(self.db, self.files)
        self.books.seed()

    def test_cached_reads_follow_selected_tenant(self):
        north = self.books.invoice(N, 1)
        south = self.books.invoice(S, 1)
        self.assertNotEqual(north, south)
        self.assertEqual(south, self.books.invoices(S)[0])

    def test_invoice_listing_scope(self):
        self.assertNotEqual(self.books.invoices(N), self.books.invoices(S))
        self.assertEqual(sum(r["credits"] for r in self.books.invoices(N)), 360)
        self.assertEqual(sum(r["credits"] for r in self.books.invoices(S)), 210)

    def test_same_tenant_cache_consistency(self):
        self.assertEqual(self.books.invoice(N, 2), self.books.invoice(NV, 2))

    def test_inactive_member_denied_even_for_cached_record(self):
        self.books.invoice(N, 1)
        self.books.change_member(NA, N.member, "finance", active=False)
        with self.assertRaises(Denied):
            self.books.invoice(N, 1)

    def test_viewer_can_read_invoice_but_not_finance(self):
        self.assertTrue(self.books.invoices(NV))
        with self.assertRaises(Denied):
            self.books.request_payout(NV, "viewer", 50)
        with self.assertRaises(Denied):
            self.books.balance(NV)
        with self.assertRaises(Denied):
            self.books.request_export(NV)

    def test_nonadmin_cannot_change_membership(self):
        with self.assertRaises(Denied):
            self.books.change_member(N, "reader", "admin")

    def test_admin_changes_are_tenant_local(self):
        self.books.change_member(NA, "jules", "viewer")
        with self.assertRaises(Denied):
            self.books.balance(N)
        self.assertEqual(self.books.balance(S)["available"], 700)

    def test_overview_aggregates_selected_tenant(self):
        self.books.request_payout(N, "north-a", 100)
        first = self.books.overview(N)
        self.books.request_payout(S, "south-a", 200)
        second = self.books.overview(N)
        self.assertEqual(first, second)
        self.assertEqual(second, {"invoice_credits": 360, "pending_payouts": 1})

    def test_account_totals_tenant_local(self):
        self.books.request_payout(S, "reserve", 180)
        self.assertEqual(self.books.balance(N), {"posted": 1200, "reserved": 0, "available": 1200})
        self.assertEqual(self.books.balance(S), {"posted": 700, "reserved": 180, "available": 520})

    def test_replayed_identical_request_does_not_reserve_twice(self):
        a = self.books.request_payout(N, "repeat", 220)
        b = self.books.request_payout(N, "repeat", 220)
        self.assertEqual(a, b)
        self.assertEqual(self.books.balance(N)["reserved"], 220)

    def test_request_key_binds_immutable_amount(self):
        self.books.request_payout(N, "agreement", 220)
        with self.assertRaises(Conflict):
            self.books.request_payout(N, "agreement", 250)
        self.assertEqual(self.books.balance(N)["reserved"], 220)

    def test_request_keys_independent_by_tenant(self):
        self.books.request_payout(N, "local", 100)
        self.books.request_payout(S, "local", 200)
        self.assertEqual(self.books.balance(N)["reserved"], 100)
        self.assertEqual(self.books.balance(S)["reserved"], 200)

    def test_credits_must_be_positive_integers(self):
        for invalid in (0, -1, 1.5, True):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                self.books.request_payout(N, "validation", invalid)

    def test_parallel_reservations_cannot_overdraw(self):
        def reserve(number):
            try:
                self.books.request_payout(S, f"work-{number}", 400)
                return True
            except Conflict:
                return False
        with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
            self.assertEqual(sum(pool.map(reserve, range(2))), 1)
        self.assertEqual(self.books.balance(S), {"posted": 700, "reserved": 400, "available": 300})

    def test_provider_namespace_per_tenant(self):
        a = self.books.request_payout(N, "payout-n", 100)
        b = self.books.request_payout(S, "payout-s", 150)
        self.assertEqual(a["provider_ref"], b["provider_ref"])
        self.books.provider_notice(S.tenant, b["provider_ref"], "settled")
        self.assertEqual(self.books.balance(N), {"posted": 1200, "reserved": 100, "available": 1100})
        self.assertEqual(self.books.balance(S), {"posted": 550, "reserved": 0, "available": 550})

    def test_duplicate_settlement_posts_one_balanced_transfer(self):
        item = self.books.request_payout(N, "one", 400)
        first = self.books.provider_notice(N.tenant, item["provider_ref"], "settled")
        second = self.books.provider_notice(N.tenant, item["provider_ref"], "settled")
        self.assertEqual(first, second)
        self.assertEqual(self.books.balance(N), {"posted": 800, "reserved": 0, "available": 800})
        transfers = self.books.transfers(N)
        self.assertEqual(len(transfers), 2)
        self.assertTrue(all(t["net"] == 0 and t["lines"] == 2 for t in transfers))

    def test_failure_releases_pending_reservation(self):
        item = self.books.request_payout(N, "fail", 400)
        self.books.provider_notice(N.tenant, item["provider_ref"], "failed")
        self.assertEqual(self.books.balance(N), {"posted": 1200, "reserved": 0, "available": 1200})
        self.assertEqual(len(self.books.transfers(N)), 1)

    def test_conflicting_terminal_notice_refused(self):
        item = self.books.request_payout(N, "terminal", 400)
        self.books.provider_notice(N.tenant, item["provider_ref"], "failed")
        with self.assertRaises(Conflict):
            self.books.provider_notice(N.tenant, item["provider_ref"], "settled")

    def test_queue_survives_adapter_recreation_and_exports_own_tenant(self):
        job = self.books.request_export(N)
        restarted = Books(self.db, self.files)
        self.assertEqual(restarted.process_next(), job)
        result = restarted.export_status(N, job)
        self.assertEqual(result["status"], "done")
        content = restarted.read_artifact(N, result["artifact"])
        self.assertIn(b"Paper goods", content)
        self.assertNotIn(b"Glass goods", content)
        self.assertIsNone(restarted.process_next())

    def test_queue_rechecks_current_finance_role(self):
        job = self.books.request_export(N)
        self.books.change_member(NA, N.member, "viewer")
        self.assertEqual(self.books.process_next(), job)
        self.books.change_member(NA, N.member, "finance")
        result = self.books.export_status(N, job)
        self.assertEqual(result["status"], "failed")
        self.assertIsNone(result["artifact"])
        self.assertEqual(list(self.files.iterdir()), [])

    def test_queue_refuses_inactive_members(self):
        job = self.books.request_export(N)
        self.books.change_member(NA, N.member, "finance", active=False)
        self.books.process_next()
        self.books.change_member(NA, N.member, "finance", active=True)
        self.assertEqual(self.books.export_status(N, job)["status"], "failed")

    def test_job_status_private_to_requesting_member(self):
        job = self.books.request_export(N)
        with self.assertRaises((Denied, Missing)):
            self.books.export_status(NS, job)
        with self.assertRaises((Denied, Missing)):
            self.books.export_status(S, job)

    def test_completed_artifact_private_to_requesting_member(self):
        job = self.books.request_export(N)
        self.books.process_next()
        artifact = self.books.export_status(N, job)["artifact"]
        self.assertTrue(self.books.read_artifact(N, artifact))
        unexpected = []
        for another in (NS, NA):
            try:
                self.books.read_artifact(another, artifact)
            except (Denied, Missing):
                continue
            unexpected.append(another.member)
        self.assertEqual(unexpected, [])

    def test_artifact_cross_tenant_and_revoked_role_denied(self):
        job = self.books.request_export(N)
        self.books.process_next()
        artifact = self.books.export_status(N, job)["artifact"]
        with self.assertRaises((Denied, Missing)):
            self.books.read_artifact(S, artifact)
        self.books.change_member(NA, N.member, "viewer")
        with self.assertRaises((Denied, Missing)):
            self.books.read_artifact(N, artifact)

    def test_artifact_integrity_check(self):
        job = self.books.request_export(N)
        self.books.process_next()
        artifact = self.books.export_status(N, job)["artifact"]
        (self.files / f"{artifact}.csv").write_bytes(b"synthetic changed fixture")
        with self.assertRaises(Conflict):
            self.books.read_artifact(N, artifact)


if __name__ == "__main__":
    unittest.main(verbosity=2)
