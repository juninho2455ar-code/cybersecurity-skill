"""Testes offline de propriedades financeiras; nenhum PSP, rede ou dado real."""
import concurrent.futures
from dataclasses import replace
from pathlib import Path
import sqlite3
import tempfile
import threading
import unittest

from examples.ledger import (
    ChargeFact, Conflict, InsufficientFunds, Ledger, LedgerError, WithdrawalFact,
)


class LedgerTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="cybersecurity-finance-")
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name) / "ledger.sqlite"
        self.ledger = Ledger.initialize(self.path)
        self.ledger.add_merchant("a_demo")
        self.ledger.add_merchant("b_demo")
        self.ledger.create_charge("a_demo", "c1", "psp_demo", 10000)
        self.paid = ChargeFact("psp_demo", "a_demo", "e1", "c1", 10000, "BRL", "paid")

    def credit(self):
        self.ledger.apply_charge_fact(self.paid)

    def reserve(self, amount=3000, oid="s1", destination="d_demo"):
        return self.ledger.reserve_withdrawal("a_demo", oid, "psp_demo", amount, destination)

    def outcome(self, state="settled", amount=3000, event="se1"):
        return WithdrawalFact("psp_demo", "a_demo", event, "s1", amount, "BRL", "d_demo", state)

    def assert_clean(self):
        self.assertEqual((), self.ledger.reconcile("a_demo"))
        self.assertEqual((), self.ledger.reconcile("b_demo"))

    def test_initialize_refuses_existing_file(self):
        with self.assertRaises(FileExistsError):
            Ledger.initialize(self.path)
        self.assertEqual((0, 0), self.ledger.balances("a_demo"))

    def test_pending_and_charge_creation_do_not_credit(self):
        self.assertEqual("pending", self.ledger.apply_charge_fact(replace(self.paid, state="pending")))
        self.assertEqual((0, 0), self.ledger.balances("a_demo"))
        self.assert_clean()

    def test_paid_event_replays_and_alternative_event_credit_once(self):
        self.credit()
        self.assertEqual("paid", self.ledger.apply_charge_fact(self.paid))
        self.assertEqual("paid", self.ledger.apply_charge_fact(replace(self.paid, event="e2")))
        self.assertEqual((10000, 0), self.ledger.balances("a_demo"))
        self.assert_clean()

    def test_event_id_is_bound_to_content(self):
        self.credit()
        with self.assertRaises(Conflict):
            self.ledger.apply_charge_fact(replace(self.paid, state="pending"))
        self.assertEqual((10000, 0), self.ledger.balances("a_demo"))
        self.assert_clean()

    def test_late_pending_does_not_regress_terminal(self):
        self.credit()
        self.assertEqual("paid", self.ledger.apply_charge_fact(replace(self.paid, event="late", state="pending")))
        self.assertEqual("paid", self.ledger.create_charge("a_demo", "c1", "psp_demo", 10000))
        self.assert_clean()

    def test_void_is_terminal_and_never_credits(self):
        self.assertEqual("void", self.ledger.apply_charge_fact(replace(self.paid, event="void_e", state="void")))
        with self.assertRaises(Conflict):
            self.credit()
        self.assertEqual((0, 0), self.ledger.balances("a_demo"))
        self.assert_clean()

    def test_mismatched_facts_do_not_credit(self):
        for change in ({"amount": 9999}, {"provider": "other"}, {"merchant": "b_demo"}, {"charge": "unknown"}):
            with self.subTest(change=change), self.assertRaises(Conflict):
                self.ledger.apply_charge_fact(replace(self.paid, **change))
        with self.assertRaises(LedgerError):
            self.ledger.apply_charge_fact(replace(self.paid, currency="USD"))
        self.assertEqual((0, 0), self.ledger.balances("a_demo"))
        self.assertEqual((0, 0), self.ledger.balances("b_demo"))
        self.assert_clean()

    def test_charge_idempotency_conflict(self):
        self.assertEqual("pending", self.ledger.create_charge("a_demo", "c1", "psp_demo", 10000))
        with self.assertRaises(Conflict):
            self.ledger.create_charge("a_demo", "c1", "psp_demo", 10001)

    def test_same_object_id_separate_accounts(self):
        self.credit()
        self.ledger.create_charge("b_demo", "c1", "psp_demo", 5000)
        self.ledger.apply_charge_fact(replace(self.paid, merchant="b_demo", amount=5000))
        self.reserve()
        self.assertEqual((7000, 3000), self.ledger.balances("a_demo"))
        self.assertEqual((5000, 0), self.ledger.balances("b_demo"))
        self.assert_clean()

    def test_integer_and_bounds_validation(self):
        for amount in (0, -1, 0.1, "100", True, 10**12+1, None):
            with self.subTest(amount=amount), self.assertRaises(LedgerError):
                self.ledger.create_charge("a_demo", "bad", "psp_demo", amount)
        self.assertEqual((0, 0), self.ledger.balances("a_demo"))

    def test_reservation_duplicate_and_conflict(self):
        self.credit()
        self.assertEqual("reserved", self.reserve())
        self.assertEqual("reserved", self.reserve())
        for kwargs in ({"amount": 3001}, {"destination": "other"}):
            with self.subTest(kwargs=kwargs), self.assertRaises(Conflict):
                self.reserve(**kwargs)
        self.assertEqual((7000, 3000), self.ledger.balances("a_demo"))
        self.assert_clean()

    def test_insufficient_funds_rejects_atomically(self):
        self.credit()
        self.reserve(8000)
        with self.assertRaises(InsufficientFunds):
            self.reserve(3000, oid="s2")
        self.assertEqual((2000, 8000), self.ledger.balances("a_demo"))
        self.assert_clean()

    def test_timeout_maintains_reservation_and_retries_same_intent(self):
        self.credit()
        self.reserve()
        self.assertEqual("unknown", self.ledger.mark_unknown("a_demo", "s1"))
        self.assertEqual("unknown", self.reserve())
        self.assertEqual((7000, 3000), self.ledger.balances("a_demo"))
        self.assert_clean()
        self.assertEqual("settled", self.ledger.apply_withdrawal_fact(self.outcome()))
        self.assertEqual((7000, 0), self.ledger.balances("a_demo"))
        self.assert_clean()

    def test_settlement_replay_no_double_debit(self):
        self.credit()
        self.reserve()
        fact = self.outcome()
        self.ledger.apply_withdrawal_fact(fact)
        self.ledger.apply_withdrawal_fact(fact)
        self.ledger.apply_withdrawal_fact(replace(fact, event="se2"))
        self.assertEqual("settled", self.reserve())
        self.assertEqual("settled", self.ledger.mark_unknown("a_demo", "s1"))
        self.assertEqual((7000, 0), self.ledger.balances("a_demo"))
        self.assert_clean()

    def test_confirmed_terminal_failure_releases_once(self):
        self.credit()
        self.reserve()
        self.ledger.mark_unknown("a_demo", "s1")
        fact = self.outcome("released")
        self.ledger.apply_withdrawal_fact(fact)
        self.ledger.apply_withdrawal_fact(fact)
        self.ledger.apply_withdrawal_fact(replace(fact, event="se2"))
        self.assertEqual((10000, 0), self.ledger.balances("a_demo"))
        self.assert_clean()

    def test_contradictory_terminals_preserve_first_terminal(self):
        self.credit()
        self.reserve()
        self.ledger.apply_withdrawal_fact(self.outcome())
        with self.assertRaises(Conflict):
            self.ledger.apply_withdrawal_fact(self.outcome("released", event="se2"))
        self.assertEqual((7000, 0), self.ledger.balances("a_demo"))
        self.assert_clean()

    def test_wrong_withdrawal_outcomes_keep_reserve(self):
        self.credit()
        self.reserve()
        fact = self.outcome()
        for change in ({"amount": 2999}, {"destination": "other"}, {"merchant": "b_demo"},
                       {"provider": "other"}, {"withdrawal": "other"}):
            with self.subTest(change=change), self.assertRaises(Conflict):
                self.ledger.apply_withdrawal_fact(replace(fact, **change))
        self.assertEqual((7000, 3000), self.ledger.balances("a_demo"))
        self.assert_clean()

    def test_journal_failure_rolls_back_event_projection_and_state(self):
        # Fault injection strictly into this test fixture: first balance update,
        # then deliberate database-level abort on journal insert.
        with sqlite3.connect(self.path) as conn:
            conn.execute("CREATE TRIGGER fixture_failure BEFORE INSERT ON journal "
                         "BEGIN SELECT RAISE(ABORT,'synthetic failure'); END")
        with self.assertRaises(sqlite3.IntegrityError):
            self.credit()
        self.assertEqual((0, 0), self.ledger.balances("a_demo"))
        with sqlite3.connect(self.path) as conn:
            self.assertEqual(0, conn.execute("SELECT count(*) FROM events").fetchone()[0])
            self.assertEqual("pending", conn.execute("SELECT state FROM charges WHERE merchant='a_demo'").fetchone()[0])
            conn.execute("DROP TRIGGER fixture_failure")
        self.credit()
        self.assertEqual((10000, 0), self.ledger.balances("a_demo"))
        self.assert_clean()

    def test_internal_reconciliation_detects_inconsistency_without_repair(self):
        self.credit()
        with sqlite3.connect(self.path) as conn:
            conn.execute("UPDATE accounts SET available=9999 WHERE merchant='a_demo'")
        self.assertIn("saldo divergente do diário", self.ledger.reconcile("a_demo"))
        self.assertEqual((9999, 0), self.ledger.balances("a_demo"))

    def test_concurrent_withdrawals_cannot_overspend(self):
        self.credit()
        barrier = threading.Barrier(2, timeout=2)
        def worker(oid):
            barrier.wait()
            try:
                return self.reserve(7000, oid=oid)
            except InsufficientFunds:
                return "denied"
        with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
            futures = [pool.submit(worker, oid) for oid in ("s1", "s2")]
            results = [f.result(timeout=5) for f in futures]
        self.assertCountEqual(["reserved", "denied"], results)
        self.assertEqual((3000, 7000), self.ledger.balances("a_demo"))
        self.assert_clean()

    def test_reopen_retains_financial_idempotency(self):
        self.credit()
        self.reserve()
        self.ledger = Ledger(self.path)
        self.credit()
        self.assertEqual("reserved", self.reserve())
        self.assertEqual((7000, 3000), self.ledger.balances("a_demo"))
        self.assert_clean()

    def test_rollback_during_reservation_preserves_available(self):
        self.credit()
        with sqlite3.connect(self.path) as conn:
            conn.execute("CREATE TRIGGER fixture_failure BEFORE INSERT ON journal "
                         "WHEN NEW.kind='reserve' BEGIN SELECT RAISE(ABORT,'synthetic failure'); END")
        with self.assertRaises(sqlite3.IntegrityError):
            self.reserve()
        self.assertEqual((10000, 0), self.ledger.balances("a_demo"))
        self.assert_clean()
        with sqlite3.connect(self.path) as conn:
            self.assertEqual(0, conn.execute("SELECT count(*) FROM withdrawals").fetchone()[0])
            conn.execute("DROP TRIGGER fixture_failure")
        self.assertEqual("reserved", self.reserve())
        self.assert_clean()

    def test_concurrent_same_withdrawal_intent_reserves_once(self):
        self.credit()
        barrier = threading.Barrier(2, timeout=2)
        def worker():
            barrier.wait()
            return self.reserve()
        with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
            futures = [pool.submit(worker) for _ in range(2)]
            self.assertEqual(["reserved", "reserved"], [f.result(timeout=5) for f in futures])
        self.assertEqual((7000, 3000), self.ledger.balances("a_demo"))
        self.assert_clean()

    def test_reconciliation_detects_state_journal_mismatch(self):
        self.credit()
        self.reserve()
        with sqlite3.connect(self.path) as conn:
            conn.execute("UPDATE withdrawals SET state='settled' WHERE merchant='a_demo'")
        problems = self.ledger.reconcile("a_demo")
        self.assertIn("lançamentos divergentes dos estados", problems)
        self.assertIn("reserva divergente dos saques abertos", problems)

    def test_concurrent_paid_events_credit_once(self):
        barrier = threading.Barrier(2, timeout=2)
        def worker(event):
            barrier.wait()
            return self.ledger.apply_charge_fact(replace(self.paid, event=event))
        with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
            futures = [pool.submit(worker, ev) for ev in ("e1", "e2")]
            self.assertEqual(["paid", "paid"], [f.result(timeout=5) for f in futures])
        self.assertEqual((10000, 0), self.ledger.balances("a_demo"))
        self.assert_clean()


if __name__ == "__main__":
    unittest.main()
