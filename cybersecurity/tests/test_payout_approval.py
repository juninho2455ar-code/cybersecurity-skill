"""Testes sintéticos do laboratório de alçada; nada é enviado a um PSP."""
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from pathlib import Path
import sqlite3
import tempfile
import threading
import unittest

from examples.payout_approval import (
    ApprovalLab, AuthContext, Denied, MFA_MAX_AGE, APPROVAL_MAX_AGE,
    REQUEST_MAX_AGE, MAX_CENTS,
)


class PayoutApprovalTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="cybersecurity-payout-")
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "fixture.sqlite"
        self.now = 1000
        self.lab = ApprovalLab.initialize(self.path, lambda: self.now)
        self.epochs = {}
        for tenant in ("a_demo", "b_demo"):
            for actor, role in (("maker", "maker"), ("review_a", "approver"),
                                ("review_b", "approver"), ("review_c", "approver"),
                                ("dispatch", "dispatcher")):
                self.epochs[tenant, actor] = self.lab.fixture_set_member(tenant, actor, role)
            self.lab.fixture_set_destination(tenant, "dest_demo")
        self.lab.fixture_set_destination("a_demo", "dest_other")

    def ctx(self, actor, tenant="a_demo", mfa_at=None):
        return AuthContext(actor, tenant, self.epochs[tenant, actor],
                           self.now if mfa_at is None else mfa_at)

    def create(self, **kw):
        return self.lab.create(kw.get("ctx", self.ctx("maker")), kw.get("request_id", "op1"),
                               kw.get("amount", 2000), kw.get("currency", "BRL"),
                               kw.get("destination", "dest_demo"))

    def approve(self, actor, **kw):
        return self.lab.approve(kw.get("ctx", self.ctx(actor)), kw.get("request_id", "op1"),
                                kw.get("amount", 2000), kw.get("currency", "BRL"),
                                kw.get("destination", "dest_demo"))

    def prepare(self):
        self.create()
        self.approve("review_a")
        self.approve("review_b")

    def ready(self, ctx=None):
        return self.lab.mark_ready(self.ctx("dispatch") if ctx is None else ctx, "op1")

    def snapshot(self, tenant="a_demo"):
        return self.lab.fixture_snapshot(tenant, "op1")

    def test_happy_path_and_atomic_audit(self):
        self.prepare()
        self.assertEqual("ready", self.ready())
        self.assertEqual(("ready", ("review_a", "review_b"), (
            ("create","maker"),("approve","review_a"),("approve","review_b"),
            ("ready_local","dispatch"))), self.snapshot())

    def test_zero_or_single_approval_is_insufficient(self):
        self.create()
        with self.assertRaises(Denied):
            self.ready()
        self.approve("review_a")
        with self.assertRaises(Denied):
            self.ready()
        self.assertEqual("pending", self.snapshot()[0])

    def test_same_approver_replay_is_not_second_approval(self):
        self.create()
        self.approve("review_a")
        self.approve("review_a")
        with self.assertRaises(Denied):
            self.ready()
        self.assertEqual(("review_a",), self.snapshot()[1])
        self.assertEqual(2, len(self.snapshot()[2]))

    def test_wrong_role_cannot_create_approve_or_dispatch(self):
        for actor in ("review_a", "dispatch"):
            with self.subTest(actor=actor), self.assertRaises(Denied):
                self.create(ctx=self.ctx(actor))
        self.create()
        for actor in ("maker", "dispatch"):
            with self.subTest(actor=actor), self.assertRaises(Denied):
                self.approve(actor)
        self.approve("review_a")
        self.approve("review_b")
        for actor in ("maker", "review_a"):
            with self.subTest(actor=actor), self.assertRaises(Denied):
                self.ready(self.ctx(actor))

    def test_tenants_partition_same_request_identifiers(self):
        self.prepare()
        self.create(ctx=self.ctx("maker", "b_demo"))
        self.approve("review_a",ctx=self.ctx("review_a", "b_demo"))
        with self.assertRaises(Denied):
            self.ready(self.ctx("dispatch", "b_demo"))
        self.assertEqual("ready", self.ready())
        self.assertEqual("pending", self.snapshot("b_demo")[0])
        self.assertEqual(("review_a",), self.snapshot("b_demo")[1])

    def test_missing_other_tenant_intention_denied(self):
        self.create()
        with self.assertRaises(Denied):
            self.approve("review_a",ctx=self.ctx("review_a", "b_demo"))
        self.assertEqual((),self.snapshot()[1])

    def test_approval_binds_amount_currency_destination(self):
        self.create()
        for change in ({"amount": 1999}, {"currency": "USD"}, {"destination": "dest_other"}):
            with self.subTest(change=change), self.assertRaises(Denied):
                self.approve("review_a", **change)
        self.assertEqual((),self.snapshot()[1])

    def test_creation_retry_does_not_mutate_intention(self):
        self.create()
        self.assertEqual("pending", self.create())
        for change in ({"amount": 1999},{"destination":"dest_other"}):
            with self.subTest(change=change), self.assertRaises(Denied):
                self.create(**change)
        self.assertEqual(1,len(self.snapshot()[2]))

    def test_amounts_out_of_policy_rejected(self):
        for amount in (0,-1,1.1,"1",True,MAX_CENTS+1):
            with self.subTest(amount=amount), self.assertRaises(Denied):
                self.create(amount=amount)

    def test_unknown_destination_denied(self):
        with self.assertRaises(Denied):
            self.create(destination="not_registered")

    def test_stale_future_and_invalid_mfa_fail_closed(self):
        ctx=self.ctx("maker")
        for val in (self.now-MFA_MAX_AGE-1,self.now+1,None,True,0):
            with self.subTest(val=val),self.assertRaises(Denied):
                self.create(ctx=replace(ctx,mfa_at=val))
        self.create()
        with self.assertRaises(Denied):
            self.approve("review_a",ctx=replace(self.ctx("review_a"),mfa_at=0))

    def test_dispatch_requires_recent_mfa_too(self):
        self.prepare()
        with self.assertRaises(Denied):
            self.ready(replace(self.ctx("dispatch"),mfa_at=self.now-MFA_MAX_AGE-1))
        self.assertEqual("pending",self.snapshot()[0])

    def test_missing_trusted_context_denied(self):
        with self.assertRaises(Denied):
            self.create(ctx={"actor":"maker","tenant":"a_demo","mfa_at":self.now})

    def test_revoked_approver_prevents_readiness(self):
        self.prepare()
        self.lab.fixture_set_member("a_demo","review_a","approver",False)
        with self.assertRaises(Denied):
            self.ready()
        self.assertEqual("pending",self.snapshot()[0])

    def test_reenable_does_not_restore_old_approval(self):
        self.prepare()
        self.lab.fixture_set_member("a_demo","review_a","approver",False)
        self.epochs["a_demo","review_a"] = self.lab.fixture_set_member("a_demo","review_a","approver",True)
        with self.assertRaises(Denied):
            self.ready()
        with self.assertRaises(Denied):
            self.approve("review_a")

    def test_revoked_maker_prevents_readiness(self):
        self.prepare()
        self.lab.fixture_set_member("a_demo","maker","maker",False)
        with self.assertRaises(Denied):
            self.ready()
        self.assertEqual("pending",self.snapshot()[0])

    def test_revoked_dispatcher_context_denied(self):
        self.prepare()
        self.lab.fixture_set_member("a_demo","dispatch","dispatcher",False)
        with self.assertRaises(Denied):
            self.ready()
        self.assertEqual("pending",self.snapshot()[0])

    def test_membership_generation_binds_context_even_when_role_same(self):
        self.create()
        old = self.ctx("review_a")
        self.epochs["a_demo","review_a"] = self.lab.fixture_set_member("a_demo","review_a","approver")
        with self.assertRaises(Denied):
            self.approve("review_a",ctx=old)
        self.approve("review_a")

    def test_destination_change_or_revocation_prevents_readiness(self):
        for enabled in (True, False):
            with self.subTest(enabled=enabled):
                self.lab.fixture_set_destination("a_demo","dest_demo",True)
                rid = "test_" + str(enabled)
                self.create(request_id=rid)
                self.approve("review_a",request_id=rid)
                self.approve("review_b",request_id=rid)
                self.lab.fixture_set_destination("a_demo","dest_demo",enabled)
                with self.assertRaises(Denied):
                    self.lab.mark_ready(self.ctx("dispatch"),rid)

    def test_expired_approvals_end_readiness(self):
        self.prepare()
        self.now += APPROVAL_MAX_AGE + 1
        with self.assertRaises(Denied):
            self.ready()
        self.assertEqual("pending",self.snapshot()[0])

    def test_expired_intention_cannot_be_approved(self):
        self.create()
        self.now += REQUEST_MAX_AGE + 1
        with self.assertRaises(Denied):
            self.approve("review_a")

    def test_no_third_approval_or_post_ready_mutation(self):
        self.prepare()
        with self.assertRaises(Denied):
            self.approve("review_c")
        self.ready()
        with self.assertRaises(Denied):
            self.approve("review_a")
        self.assertEqual(("review_a","review_b"),self.snapshot()[1])

    def test_ready_replay_remains_one_state_transition(self):
        self.prepare()
        self.ready()
        self.lab = ApprovalLab(self.path,lambda:self.now)
        self.assertEqual("ready",self.ready())
        self.assertEqual(1,[a for a,x in self.snapshot()[2]].count("ready_local"))

    def test_ready_replay_revalidates_current_membership(self):
        self.prepare()
        self.ready()
        self.lab.fixture_set_member("a_demo","review_a","approver",False)
        with self.assertRaises(Denied):
            self.ready()

    def test_invalid_clock_denies_changes(self):
        self.now = None
        with self.assertRaises(Denied):
            self.create()

    def test_ready_audit_failure_rolls_back_state(self):
        self.prepare()
        with sqlite3.connect(self.path) as conn:
            conn.execute("CREATE TRIGGER fixture_failure BEFORE INSERT ON audit "
                         "WHEN NEW.action='ready_local' BEGIN SELECT RAISE(ABORT,'fixture'); END")
        with self.assertRaises(sqlite3.IntegrityError):
            self.ready()
        self.assertEqual("pending",self.snapshot()[0])
        self.assertEqual(3,len(self.snapshot()[2]))
        with sqlite3.connect(self.path) as conn:
            conn.execute("DROP TRIGGER fixture_failure")
        self.assertEqual("ready",self.ready())

    def test_approval_audit_failure_rolls_back_approval(self):
        self.create()
        with sqlite3.connect(self.path) as conn:
            conn.execute("CREATE TRIGGER fixture_failure BEFORE INSERT ON audit "
                         "WHEN NEW.action='approve' BEGIN SELECT RAISE(ABORT,'fixture'); END")
        with self.assertRaises(sqlite3.IntegrityError):
            self.approve("review_a")
        self.assertEqual((),self.snapshot()[1])

    def test_current_binding_checked_at_dispatch_after_fixture_fault(self):
        self.prepare()
        # Simula inconsistência local no armazenamento descartável, não um
        # caminho da aplicação. O laboratório não fornece edição de intenção.
        with sqlite3.connect(self.path) as conn:
            conn.execute("UPDATE requests SET amount=2001 WHERE tenant='a_demo'")
        with self.assertRaises(Denied):
            self.ready()
        self.assertEqual("pending",self.snapshot()[0])

    def test_concurrent_duplicate_approval_counts_once(self):
        self.create()
        barrier = threading.Barrier(2,timeout=2)
        def worker():
            barrier.wait()
            return self.approve("review_a")
        with ThreadPoolExecutor(max_workers=2) as pool:
            futures=[pool.submit(worker) for _ in range(2)]
            self.assertEqual(["pending","pending"],[f.result(timeout=5) for f in futures])
        self.assertEqual(("review_a",),self.snapshot()[1])
        with self.assertRaises(Denied):
            self.ready()

    def test_concurrent_dispatch_marks_once(self):
        self.prepare()
        barrier=threading.Barrier(2,timeout=2)
        def worker():
            barrier.wait()
            return self.ready()
        with ThreadPoolExecutor(max_workers=2) as pool:
            futures=[pool.submit(worker) for _ in range(2)]
            self.assertEqual(["ready","ready"],[f.result(timeout=5) for f in futures])
        self.assertEqual(1,[a for a,x in self.snapshot()[2]].count("ready_local"))

    def test_revocation_committed_before_dispatch_denies(self):
        self.prepare()
        done=threading.Event()
        def revoke():
            self.lab.fixture_set_member("a_demo","review_a","approver",False)
            done.set()
        def dispatch():
            if not done.wait(timeout=2):
                raise RuntimeError("fixture synchronization failed")
            try:
                return self.ready()
            except Denied:
                return "denied"
        with ThreadPoolExecutor(max_workers=2) as pool:
            f1=pool.submit(revoke); f2=pool.submit(dispatch)
            f1.result(timeout=5)
            self.assertEqual("denied",f2.result(timeout=5))
        self.assertEqual("pending",self.snapshot()[0])


if __name__ == "__main__":
    unittest.main()
