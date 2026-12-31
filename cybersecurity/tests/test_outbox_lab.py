import sqlite3
import unittest
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory

from examples.outbox_lab import Denied, MockProvider, OutboxLab, transaction


class OutboxTests(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.local = Path(self.temp.name) / 'local.db'
        self.remote = Path(self.temp.name) / 'fixture.db'
        self.lab = OutboxLab(self.local)
        self.provider = MockProvider(self.remote)
        self.lab.bind_provider(self.provider)
        self.key = self.lab.enqueue('tenant-a', 'req-a', 'reservation', 3, 100)

    def claim(self):
        claim = self.lab.claim('worker-a', 101, 10)
        self.assertEqual(claim.key, self.key)
        return claim

    def state(self, state='pending', outbox='queued', receipts=0, attempts=0):
        self.assertEqual(self.lab.snapshot(self.key), dict(intent_state=state,
            outbox_state=outbox, receipts=receipts, attempt=attempts, key=self.key))

    def test_enqueue_is_pending_with_outbox(self):
        self.state()

    def test_duplicate_request_same_payload_is_idempotent(self):
        self.assertEqual(self.lab.enqueue('tenant-a','req-a','reservation',3,101), self.key)
        self.assertNotEqual(self.lab.enqueue('tenant-b','req-a','reservation',3,101), self.key)
        self.state()

    def test_mismatched_request_rejected(self):
        with self.assertRaises(Denied):
            self.lab.enqueue('tenant-a','req-a','reservation',4,101)
        self.state()

    def test_enqueue_atomic_rollback(self):
        with transaction(self.local) as db:
            db.execute("""CREATE TRIGGER reject_enqueue BEFORE INSERT ON outbox
                       BEGIN SELECT RAISE(ABORT,'synthetic failure'); END""")
        with self.assertRaises(sqlite3.IntegrityError):
            self.lab.enqueue('tenant-a','req-new','reservation',3,101)
        with transaction(self.local) as db:
            self.assertEqual(db.execute("SELECT count(*) FROM intents WHERE request='req-new'").fetchone()[0],0)
        self.state()

    def test_concurrent_repeated_enqueue_same_key(self):
        with ThreadPoolExecutor(max_workers=4) as executor:
            keys = list(executor.map(lambda _: self.lab.enqueue('tenant-a','req-2','res',1,101), range(8)))
        self.assertEqual(len(set(keys)),1)

    def test_concurrent_claim_only_one_worker(self):
        with ThreadPoolExecutor(max_workers=4) as executor:
            claims = list(executor.map(lambda n: self.lab.claim('worker-'+str(n),101),range(8)))
        claims = [c for c in claims if c is not None]
        self.assertEqual(len(claims),1)
        self.state(outbox='leased', attempts=1)

    def test_lease_expiry_does_not_redeliver(self):
        self.claim()
        self.assertIsNone(self.lab.claim('worker-b',110))
        self.assertIsNone(self.lab.claim('worker-b',111))
        self.state(outbox='unknown',attempts=1)
        self.assertIsNone(self.lab.claim('worker-b',1000))

    def test_lost_response_stays_pending_until_reconciled(self):
        claim = self.claim()
        with self.assertRaises(TimeoutError):
            self.provider.submit(claim,102,lost_response=True)
        self.assertEqual(self.provider.confirmed_effects(),1)
        self.assertTrue(self.lab.mark_unknown(claim,103))
        self.state(outbox='unknown',attempts=1)
        self.assertEqual(self.lab.reconcile(self.key,self.provider,104),'confirmed')
        self.state('confirmed','complete',1,1)

    def test_even_normal_submit_is_not_local_success(self):
        claim = self.claim()
        self.provider.submit(claim,102)
        self.state(outbox='leased',attempts=1)
        self.assertEqual(self.lab.reconcile(self.key,self.provider,103),'confirmed')
        self.state('confirmed','complete',1,1)

    def test_duplicate_provider_submit_and_receipt_do_not_multiply_effect(self):
        claim = self.claim()
        for _ in range(4):
            self.provider.submit(claim,102)
        self.assertEqual(self.provider.confirmed_effects(),1)
        for now in (103,104,105):
            self.assertEqual(self.lab.reconcile(self.key,self.provider,now),'confirmed')
        self.state('confirmed','complete',1,1)

    def test_no_receipt_is_not_proof_of_failure(self):
        claim = self.claim()
        self.assertTrue(self.lab.mark_unknown(claim,102))
        for now in (103,111,1000):
            self.assertEqual(self.lab.reconcile(self.key,self.provider,now),'pending')
        self.state(outbox='unknown',attempts=1)

    def test_crash_after_provider_commit_restarts_without_success_guess(self):
        claim = self.claim()
        with self.assertRaises(TimeoutError):
            self.provider.submit(claim,102,lost_response=True)
        self.lab = OutboxLab(self.local)
        self.provider = MockProvider(self.remote)
        self.assertEqual(self.provider.confirmed_effects(),1)
        self.state(outbox='leased',attempts=1)
        self.assertIsNone(self.lab.claim('worker-b',111))
        self.state(outbox='unknown',attempts=1)
        self.assertEqual(self.lab.reconcile(self.key,self.provider,112),'confirmed')
        self.state('confirmed','complete',1,1)

    def test_restart_before_dispatch_preserves_queued_work(self):
        self.lab = OutboxLab(self.local)
        self.claim()
        self.state(outbox='leased',attempts=1)

    def test_unknown_without_dispatch_is_not_automatically_retried(self):
        self.claim()
        self.lab = OutboxLab(self.local)
        self.assertIsNone(self.lab.claim('worker-b',111))
        self.assertEqual(self.lab.reconcile(self.key,self.provider,112),'pending')
        self.state(outbox='unknown',attempts=1)

    def test_late_result_after_lease_expiry_can_reconcile(self):
        claim = self.claim()
        self.assertIsNone(self.lab.claim('worker-b',111))
        self.provider.submit(claim,112)
        self.assertFalse(self.lab.mark_unknown(claim,113))
        self.assertEqual(self.lab.reconcile(self.key,self.provider,113),'confirmed')
        self.state('confirmed','complete',1,1)

    def test_stale_or_wrong_claim_cannot_update_local(self):
        claim = self.claim()
        for fake in (replace(claim,worker='other'),replace(claim,token='other'),replace(claim,attempt=2)):
            self.assertFalse(self.lab.mark_unknown(fake,102))
        self.assertFalse(self.lab.mark_unknown(claim,100))
        self.assertFalse(self.lab.mark_unknown(claim,111))
        self.state(outbox='unknown',attempts=1)

    def test_provider_rejects_idempotency_context_mismatch(self):
        claim = self.claim()
        self.provider.submit(claim,102)
        for fields in ({'tenant':'tenant-b'},{'quantity':4},{'resource':'other'},{'request':'other'}):
            with self.subTest(fields=fields), self.assertRaises(Denied):
                self.provider.submit(replace(claim,**fields),103)
        self.assertEqual(self.provider.confirmed_effects(),1)

    def test_terminal_rejection_requires_observation_and_stays_rejected(self):
        claim = self.claim()
        self.provider.submit(claim,102,outcome='rejected')
        self.state(outbox='leased',attempts=1)
        self.assertEqual(self.lab.reconcile(self.key,self.provider,103),'rejected')
        self.provider.submit(claim,104,outcome='confirmed')
        self.assertEqual(self.lab.reconcile(self.key,self.provider,105),'rejected')
        self.assertEqual(self.provider.confirmed_effects(),0)
        self.state('rejected','rejected',1,1)

    def test_inbox_and_local_state_atomic_on_failure(self):
        claim = self.claim()
        self.provider.submit(claim,102)
        self.lab.mark_unknown(claim,103)
        with transaction(self.local) as db:
            db.execute("""CREATE TRIGGER fail_confirm BEFORE UPDATE ON intents
                       WHEN NEW.state='confirmed'
                       BEGIN SELECT RAISE(ABORT,'synthetic failure'); END""")
        with self.assertRaises(sqlite3.IntegrityError):
            self.lab.reconcile(self.key,self.provider,104)
        self.state(outbox='unknown',attempts=1)
        self.assertEqual(self.provider.confirmed_effects(),1)
        with transaction(self.local) as db:
            db.execute('DROP TRIGGER fail_confirm')
        self.assertEqual(self.lab.reconcile(self.key,self.provider,105),'confirmed')
        self.state('confirmed','complete',1,1)

    def test_incompatible_receipt_has_no_local_effect(self):
        claim = self.claim()
        self.provider.submit(replace(claim,tenant='tenant-b'),102)
        with self.assertRaises(Denied):
            self.lab.reconcile(self.key,self.provider,103)
        self.state(outbox='leased',attempts=1)

    def test_time_incompatible_receipt_does_not_confirm(self):
        claim = self.claim()
        self.provider.submit(claim,100)
        with self.assertRaises(Denied):
            self.lab.reconcile(self.key,self.provider,103)
        self.state(outbox='leased',attempts=1)

    def test_future_receipt_does_not_confirm(self):
        claim = self.claim()
        self.provider.submit(claim,110)
        with self.assertRaises(Denied):
            self.lab.reconcile(self.key,self.provider,109)
        self.state(outbox='leased',attempts=1)

    def test_no_reconciliation_of_unclaimed_work(self):
        self.assertEqual(self.lab.reconcile(self.key,self.provider,101),'pending')
        self.state()

    def test_changed_receipt_cannot_replace_terminal_result(self):
        claim = self.claim()
        self.provider.submit(claim,102)
        self.lab.reconcile(self.key,self.provider,103)
        # Simulated source corruption outside normal mock API.
        with transaction(self.remote) as db:
            db.execute("UPDATE results SET receipt='other' WHERE key=?",(self.key,))
        with self.assertRaises(Denied):
            self.lab.reconcile(self.key,self.provider,104)
        self.state('confirmed','complete',1,1)

    def test_terminal_without_known_provider_receipt_is_error(self):
        claim = self.claim()
        self.provider.submit(claim,102)
        self.lab.reconcile(self.key,self.provider,103)
        empty = MockProvider(Path(self.temp.name)/'empty.db')
        with self.assertRaises(Denied):
            self.lab.reconcile(self.key,empty,104)
        self.state('confirmed','complete',1,1)

    def test_concurrent_reconciliation_deduplicates_inbox(self):
        claim = self.claim()
        self.provider.submit(claim,102)
        with ThreadPoolExecutor(max_workers=4) as executor:
            results = list(executor.map(lambda _:self.lab.reconcile(self.key,self.provider,103),range(8)))
        self.assertEqual(results,['confirmed']*8)
        self.state('confirmed','complete',1,1)

    def test_provider_observation_failure_preserves_pending(self):
        claim = self.claim()
        self.lab.mark_unknown(claim,102)
        with transaction(self.remote) as db:
            db.execute('DROP TABLE results')
        with self.assertRaises(sqlite3.OperationalError):
            self.lab.reconcile(self.key,self.provider,103)
        self.state(outbox='unknown',attempts=1)

    def test_claim_transition_failure_leaves_work_queued(self):
        with transaction(self.local) as db:
            db.execute("""CREATE TRIGGER reject_claim BEFORE UPDATE ON outbox
                       WHEN NEW.state='leased'
                       BEGIN SELECT RAISE(ABORT,'synthetic failure'); END""")
        with self.assertRaises(sqlite3.IntegrityError):
            self.lab.claim('worker-a',101)
        self.state()
        with transaction(self.local) as db:
            db.execute('DROP TRIGGER reject_claim')
        self.claim()
        self.state(outbox='leased',attempts=1)

    def test_invalid_metadata_rejected(self):
        for quantity in (True,0,-1,10001,'3'):
            with self.subTest(quantity=quantity),self.assertRaises(Denied):
                self.lab.enqueue('tenant-a','other','res',quantity,100)
        for lease in (True,0,-1,61,1.5):
            with self.subTest(lease=lease),self.assertRaises(Denied):
                self.lab.claim('worker',101,lease)
        for now in (True,-1,'1'):
            with self.subTest(now=now),self.assertRaises(Denied):
                self.lab.claim('worker',now)
        with self.assertRaises(Denied):
            self.lab.reconcile(self.key,None,101)
        self.state()

    def test_no_claim_before_intent_time(self):
        with self.assertRaises(Denied):
            self.lab.claim('worker-a',99)
        self.state()


    def test_observed_expiry_durable_across_restart_and_clock_regression(self):
        claim=self.claim()
        self.assertFalse(self.lab.mark_unknown(claim,111))
        self.lab=OutboxLab(self.local)
        self.assertFalse(self.lab.mark_unknown(claim,110))
        self.state(outbox="unknown",attempts=1)
        with self.assertRaises(Denied):self.lab.claim("worker-b",110)

    def test_other_provider_cannot_finalize_pending_intent(self):
        claim=self.claim()
        alternative=MockProvider(Path(self.temp.name)/"other.db")
        alternative.submit(claim,102)
        with self.assertRaises(Denied):self.lab.reconcile(self.key,alternative,103)
        self.state(outbox="leased",attempts=1)
        with self.assertRaises(Denied):self.lab.bind_provider(alternative)
        self.provider.submit(claim,104)
        self.assertEqual(self.lab.reconcile(self.key,self.provider,105),"confirmed")

if __name__ == '__main__':
    unittest.main()
