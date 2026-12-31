import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import threading
import unittest

from examples.financial_workflow_v6 import (
    Denied, Identity, ProviderFact, SimulatedCrash, SimulatedProvider, Workflow, tx
)


class FinancialWorkflowV6Tests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.local_path = Path(tmp.name) / "local.sqlite"
        self.psp_path = Path(tmp.name) / "fixture.sqlite"
        self.provider = SimulatedProvider(self.psp_path)
        self.flow = Workflow(self.local_path, self.provider)
        self.alice = Identity("t1", "alice", True)
        self.bob = Identity("t1", "bob", True)
        self.carol = Identity("t2", "carol", True)
        self.flow.provision_fixture("t1", "a", "alice", "BRL", 1000)
        self.flow.provision_fixture("t1", "b", "bob", "BRL", 500)
        self.flow.provision_fixture("t2", "a", "carol", "USD", 1000)

    def assert_amounts(self, available, reserved, external):
        self.assertEqual(self.flow.balances(self.alice, "a"),
                         dict(available=available, reserved=reserved, external=external))
        audit = self.flow.audit_internal()
        self.assertTrue(audit["balanced"])
        self.assertTrue(audit["nonnegative"])
        self.assertTrue(audit["operation_consistent"])

    def reserve(self, key="r1", qty=300, **kwargs):
        return self.flow.request(self.alice, "a", key, "BRL", qty, **kwargs)

    def test_opening_balanced_and_integer(self):
        self.assert_amounts(1000, 0, 0)
        self.assertEqual(self.flow.audit_internal()["posting_count"], 6)

    def test_api_reserves_and_worker_settles(self):
        self.assertEqual(self.reserve(), "reserved")
        self.assert_amounts(700, 300, 0)
        self.assertEqual(self.flow.dispatch_internal("t1", "r1"), "settled")
        self.assert_amounts(700, 0, 300)
        self.assertEqual(self.provider.count(), 1)

    def test_rejected_provider_releases_reservation(self):
        self.reserve()
        self.assertEqual(self.flow.dispatch_internal("t1", "r1", outcome="rejected"), "released")
        self.assert_amounts(1000, 0, 0)

    def test_reject_shared_provider_store(self):
        with self.assertRaises(Denied):
            Workflow(self.psp_path, self.provider)

    def test_audit_detects_state_posting_disagreement(self):
        self.reserve()
        # Trusted test-only mutation creates an inconsistent state.
        with tx(self.local_path) as db:
            db.execute("UPDATE operations SET state='settled' WHERE tenant=? AND request_id=?",
                       ("t1", "r1"))
        audit = self.flow.audit_internal()
        self.assertTrue(audit["balanced"])
        self.assertFalse(audit["operation_consistent"])

    def test_wrong_currency_never_reserves(self):
        with self.assertRaises(Denied):
            self.flow.request(self.alice, "a", "r1", "USD", 300)
        self.assert_amounts(1000, 0, 0)

    def test_invalid_minor_units(self):
        for qty in (True, 0, -1, 1.0, "100", 1_000_000_001):
            with self.subTest(qty=qty), self.assertRaises(Denied):
                self.reserve(qty=qty)
        self.assert_amounts(1000, 0, 0)

    def test_same_tenant_other_owner_denied(self):
        self.reserve()
        with self.assertRaises(Denied):
            self.flow.request(self.bob, "a", "other", "BRL", 1)
        with self.assertRaises(Denied):
            self.flow.status(self.bob, "a", "r1")
        self.assert_amounts(700, 300, 0)

    def test_different_tenant_same_ids_independent(self):
        self.reserve()
        self.assertEqual(self.flow.request(self.carol, "a", "r1", "USD", 200), "reserved")
        self.assertEqual(self.flow.status(self.alice, "a", "r1"), "reserved")
        self.assertEqual(self.flow.dispatch_internal("t2", "r1"), "settled")
        self.assertEqual(self.flow.balances(self.carol, "a"), dict(available=800, reserved=0, external=200))
        self.assert_amounts(700, 300, 0)

    def test_disabled_identity_denied(self):
        with self.assertRaises(Denied):
            self.flow.request(Identity("t1", "alice", False), "a", "r1", "BRL", 5)
        self.assert_amounts(1000, 0, 0)

    def test_repeated_api_request_no_duplicate_posting(self):
        self.reserve()
        self.assertEqual(self.reserve(), "reserved")
        self.flow.dispatch_internal("t1", "r1")
        self.assertEqual(self.reserve(), "settled")
        self.assert_amounts(700, 0, 300)
        self.assertEqual(self.flow.audit_internal()["posting_count"], 10)

    def test_conflicting_idempotency_request_denied(self):
        self.reserve()
        with self.assertRaises(Denied):
            self.reserve(qty=301)
        with self.assertRaises(Denied):
            self.flow.request(self.bob, "b", "r1", "BRL", 300)
        self.assert_amounts(700, 300, 0)

    def test_concurrent_distinct_requests_cannot_overspend(self):
        barrier = threading.Barrier(2)
        def reserve(key):
            barrier.wait(timeout=5)
            try:
                return self.reserve(key=key, qty=700)
            except Denied:
                return "denied"
        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(reserve, ["r1", "r2"]))
        self.assertCountEqual(results, ["reserved", "denied"])
        self.assert_amounts(300, 700, 0)

    def test_concurrent_same_request_reserves_once(self):
        barrier = threading.Barrier(2)
        def reserve(_):
            barrier.wait(timeout=5)
            return self.reserve()
        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(reserve, [0, 1]))
        self.assertEqual(results, ["reserved", "reserved"])
        self.assert_amounts(700, 300, 0)
        self.assertEqual(self.flow.audit_internal()["posting_count"], 8)

    def test_concurrent_duplicate_workers_single_effect(self):
        self.reserve()
        barrier = threading.Barrier(2)
        def dispatch(_):
            barrier.wait(timeout=5)
            return self.flow.dispatch_internal("t1", "r1")
        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(dispatch, [0, 1]))
        self.assertIn("settled", results)
        self.assertTrue(set(results) <= {"sending", "settled"})
        self.assertEqual(self.provider.count(), 1)
        self.assert_amounts(700, 0, 300)

    def test_timeout_no_fictional_success_then_reconcile(self):
        self.reserve()
        self.assertEqual(self.flow.dispatch_internal("t1", "r1", timeout=True), "unknown")
        self.assert_amounts(700, 300, 0)
        self.assertEqual(self.provider.count(), 1)
        self.assertEqual(self.flow.dispatch_internal("t1", "r1"), "unknown")
        self.assertEqual(self.flow.reconcile_internal("t1", "r1"), "settled")
        self.assert_amounts(700, 0, 300)

    def test_crash_after_provider_commit_restart_reconciles(self):
        self.reserve()
        with self.assertRaises(SimulatedCrash):
            self.flow.dispatch_internal("t1", "r1", crash_before_result=True)
        # Construct fresh instances to prove local durable state survives object loss.
        self.provider = SimulatedProvider(self.psp_path)
        self.flow = Workflow(self.local_path, self.provider)
        self.assertEqual(self.flow.status(self.alice, "a", "r1"), "sending")
        self.assert_amounts(700, 300, 0)
        self.assertEqual(self.flow.reconcile_internal("t1", "r1"), "settled")
        self.assertEqual(self.provider.count(), 1)
        self.assert_amounts(700, 0, 300)

    def test_failure_before_request_commit_rolls_back_all(self):
        with self.assertRaises(SimulatedCrash):
            self.reserve(fail_before_save=True)
        self.assert_amounts(1000, 0, 0)
        with self.assertRaises(Denied):
            self.flow.status(self.alice, "a", "r1")
        self.assertEqual(self.reserve(), "reserved")
        self.assert_amounts(700, 300, 0)

    def test_failure_between_terminal_posting_pair_rolls_back(self):
        self.reserve()
        with self.assertRaises(SimulatedCrash):
            self.flow.dispatch_internal("t1", "r1", fail_after_first_posting=True)
        self.assert_amounts(700, 300, 0)
        self.assertEqual(self.provider.count(), 1)
        self.assertEqual(self.flow.reconcile_internal("t1", "r1"), "settled")
        self.assert_amounts(700, 0, 300)

    def test_reconcile_duplicate_messages_does_not_post_again(self):
        self.reserve()
        self.flow.dispatch_internal("t1", "r1")
        for _ in range(3):
            self.assertEqual(self.flow.reconcile_internal("t1", "r1"), "settled")
        self.assertEqual(self.flow.audit_internal()["posting_count"], 10)
        self.assert_amounts(700, 0, 300)

    def test_unconfirmed_observation_keeps_reservation(self):
        self.reserve()
        # Inject a trusted fixture transition modelling a worker lost before
        # submitting. No provider record means uncertainty, not release.
        with tx(self.local_path) as db:
            db.execute("UPDATE operations SET state='sending' WHERE tenant=? AND request_id=?",
                       ("t1", "r1"))
        self.assertEqual(self.flow.reconcile_internal("t1", "r1"), "unknown")
        self.assertEqual(self.provider.count(), 0)
        self.assert_amounts(700, 300, 0)

    def test_mismatched_independent_provider_observation_refused(self):
        self.reserve()
        with tx(self.local_path) as db:
            key = db.execute("SELECT provider_key FROM operations WHERE tenant=? AND request_id=?",
                             ("t1", "r1")).fetchone()[0]
            db.execute("UPDATE operations SET state='sending' WHERE tenant=? AND request_id=?",
                       ("t1", "r1"))
        self.provider.submit(ProviderFact(key, "t2", "a", "USD", 300, "accepted"))
        with self.assertRaises(Denied):
            self.flow.reconcile_internal("t1", "r1")
        self.assert_amounts(700, 300, 0)

    def test_provider_duplicate_same_key_first_outcome_is_canonical(self):
        fact = ProviderFact("p1", "t1", "a", "BRL", 25, "accepted")
        self.assertEqual(self.provider.submit(fact).outcome, "accepted")
        second = ProviderFact("p1", "t1", "a", "BRL", 25, "rejected")
        self.assertEqual(self.provider.submit(second).outcome, "accepted")
        self.assertEqual(self.provider.count(), 1)
        with self.assertRaises(Denied):
            self.provider.submit(ProviderFact("p1", "t1", "a", "BRL", 26, "accepted"))


    def test_audit_detects_balanced_orphan_operation(self):
        # Trusted fixture mutation; no public route or production action.
        with tx(self.local_path) as db:
            self.flow._post(db,"orphan-demo","t1","a","BRL","available","reserved",50)
        a=self.flow.audit_internal()
        self.assertTrue(a["balanced"])
        self.assertFalse(a["operation_consistent"])

    def test_audit_detects_second_opening_group(self):
        with tx(self.local_path) as db:
            self.flow._post(db,"second-opening-demo","t1","a","BRL","opening","available",50)
        a=self.flow.audit_internal()
        self.assertTrue(a["balanced"])
        self.assertFalse(a["operation_consistent"])


if __name__ == "__main__":
    unittest.main()
