"""Testes locais de recuperação: SQLite temporário e provas sintéticas."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
from threading import Barrier
import unittest
from unittest.mock import patch

from examples.recovery_workflow import (
    GENERIC_RESPONSE,
    RecoveryDenied,
    RecoveryProof,
    RecoveryWorkflow,
    public_request,
)


class Clock:
    def __init__(self):
        self.now = 1000

    def __call__(self):
        return self.now


class RecoveryTests(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory(ignore_cleanup_errors=False)
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / "synthetic.sqlite3"
        self.clock = Clock()
        self.service = RecoveryWorkflow(self.path, clock=self.clock,
                                        ttl_seconds=30, proof_max_age_seconds=10)
        self.service._seed_account("acct-a", "member")
        self.service._seed_account("acct-b", "member")
        self.service._seed_account("acct-admin", "admin")

    def proof(self, account="acct-a", purpose="password-recovery", stage="issue",
              assurance="standard", verified=True, verified_at=None):
        return RecoveryProof(account, purpose, stage, assurance, verified,
                             self.clock.now if verified_at is None else verified_at)

    def issue(self, **kwargs):
        return self.service._issue_after_verified_recovery(self.proof(**kwargs))

    def consume(self, ticket, **kwargs):
        return self.service._consume_after_verified_recovery(
            ticket.token, self.proof(stage="consume", **kwargs))

    def query(self, sql, params=()):
        # Leitura direta da fixture: evidência do estado persistido e do outbox.
        with sqlite3.connect(self.path) as db:
            return db.execute(sql, params).fetchall()

    def account_state(self, account="acct-a"):
        return self.query(
            "SELECT generation,credential_revision FROM synthetic_accounts WHERE id=?",
            (account,),
        )[0]

    def notifications(self):
        return self.query("SELECT account_id,event_kind,purpose FROM notification_events ORDER BY id")

    def test_public_response_generic_and_no_token_or_dispatch(self):
        for who in ("acct-a", "acct-b", "unknown", None, ""):
            self.assertEqual(public_request(who), GENERIC_RESPONSE)
        self.assertEqual(self.notifications(), [])
        self.assertEqual(self.query("SELECT count(*) FROM recovery_intents"), [(0,)])

    def test_valid_consume_commits_revision_generation_and_metadata(self):
        session = self.service._snapshot_after_verified_login("acct-a")
        ticket = self.issue()
        self.assertTrue(self.service._session_generation_current(session))
        self.consume(ticket)
        self.assertEqual(self.account_state(), (2, 1))
        self.assertFalse(self.service._session_generation_current(session))
        # Uma sessão genuinamente autenticada depois da recuperação usa nova geração.
        after_login = self.service._snapshot_after_verified_login("acct-a")
        self.assertTrue(self.service._session_generation_current(after_login))
        self.assertEqual(self.notifications(), [
            ("acct-a", "recovery-issued", "password-recovery"),
            ("acct-a", "recovery-completed", "password-recovery"),
        ])

    def test_consumption_one_time(self):
        t = self.issue()
        self.consume(t)
        with self.assertRaises(RecoveryDenied):
            self.consume(t)
        self.assertEqual(self.account_state(), (2, 1))
        self.assertEqual(len(self.notifications()), 2)

    def test_expiry_boundary(self):
        t = self.issue()
        self.clock.now = t.expires_at
        with self.assertRaises(RecoveryDenied):
            self.consume(t)
        self.assertEqual(self.account_state(), (1, 0))

    def test_before_expiry_boundary_succeeds(self):
        t = self.issue()
        self.clock.now = t.expires_at - 1
        self.consume(t)
        self.assertEqual(self.account_state(), (2, 1))

    def test_account_binding(self):
        t = self.issue()
        with self.assertRaises(RecoveryDenied):
            self.consume(t, account="acct-b")
        self.assertEqual(self.account_state("acct-a"), (1, 0))
        self.assertEqual(self.account_state("acct-b"), (1, 0))
        self.consume(t)

    def test_purpose_binding(self):
        t = self.issue()
        with self.assertRaises(RecoveryDenied):
            self.consume(t, purpose="authenticator-recovery")
        self.assertEqual(self.account_state(), (1, 0))
        self.consume(t)

    def test_fresh_proof_stage_account_and_assurance_required(self):
        for kwargs in (
            {"stage": "consume"}, {"purpose": "invalid"}, {"assurance": "none"},
            {"verified": False}, {"verified_at": 990}, {"verified_at": 1001},
            {"account": "unknown"},
        ):
            with self.subTest(kwargs=kwargs), self.assertRaises(RecoveryDenied):
                self.issue(**kwargs)
        self.assertEqual(self.notifications(), [])
        self.assertEqual(self.account_state(), (1, 0))

    def test_consume_requires_current_proof_of_consume_stage(self):
        t = self.issue()
        for proof in (self.proof(stage="issue"), self.proof(stage="consume", verified=False),
                      self.proof(stage="consume", verified_at=990)):
            with self.subTest(proof=proof), self.assertRaises(RecoveryDenied):
                self.service._consume_after_verified_recovery(t.token, proof)
        self.assertEqual(self.account_state(), (1, 0))
        self.consume(t)

    def test_admin_requires_high_assurance_at_issue_and_consume(self):
        with self.assertRaises(RecoveryDenied):
            self.issue(account="acct-admin")
        t = self.issue(account="acct-admin", assurance="high")
        with self.assertRaises(RecoveryDenied):
            self.consume(t, account="acct-admin")
        self.assertEqual(self.account_state("acct-admin"), (1, 0))
        self.consume(t, account="acct-admin", assurance="high")
        self.assertEqual(self.account_state("acct-admin"), (2, 1))

    def test_new_intent_revokes_previous_same_purpose(self):
        old = self.issue()
        new = self.issue()
        self.assertNotEqual(old.token, new.token)
        with self.assertRaises(RecoveryDenied):
            self.consume(old)
        self.consume(new)
        self.assertEqual(self.account_state(), (2, 1))

    def test_success_revokes_other_purpose_without_touching_other_account(self):
        first = self.issue()
        sibling = self.issue(purpose="authenticator-recovery")
        other = self.issue(account="acct-b")
        self.consume(first)
        with self.assertRaises(RecoveryDenied):
            self.consume(sibling, purpose="authenticator-recovery")
        self.consume(other, account="acct-b")
        self.assertEqual(self.account_state(), (2, 1))
        self.assertEqual(self.account_state("acct-b"), (2, 1))

    def test_disabled_account_cannot_recover_or_reuse_session(self):
        t = self.issue()
        session = self.service._snapshot_after_verified_login("acct-a")
        self.service._disable_account("acct-a")
        with self.assertRaises(RecoveryDenied):
            self.consume(t)
        with self.assertRaises(RecoveryDenied):
            self.issue()
        self.assertFalse(self.service._session_generation_current(session))

    def test_promotion_invalidates_older_intents_and_sessions(self):
        t = self.issue()
        session = self.service._snapshot_after_verified_login("acct-a")
        self.service._change_role("acct-a", "admin")
        with self.assertRaises(RecoveryDenied):
            self.consume(t, assurance="high")
        self.assertFalse(self.service._session_generation_current(session))
        new = self.issue(assurance="high")
        self.consume(new, assurance="high")

    def test_database_and_repr_do_not_retain_or_echo_raw_token(self):
        t = self.issue()
        self.assertNotIn(t.token, repr(t))
        self.assertNotIn(t.token.encode(), self.path.read_bytes())
        stored_digests = self.query("SELECT digest FROM recovery_intents")
        self.assertEqual(len(stored_digests[0][0]), 64)
        self.assertNotEqual(stored_digests[0][0], t.token)
        schema = self.query("PRAGMA table_info(notification_events)")
        self.assertEqual([column[1] for column in schema],
                         ["id", "account_id", "event_kind", "purpose", "occurred_at"])
        self.assertNotIn(t.token, str(self.notifications()))

    def test_notification_failure_rolls_back_consume_revision_and_intent(self):
        t = self.issue()
        with patch.object(self.service, "_metadata_event",
                          side_effect=sqlite3.OperationalError("falha sintética")):
            with self.assertRaises(sqlite3.OperationalError):
                self.consume(t)
        self.assertEqual(self.account_state(), (1, 0))
        self.assertEqual(self.query("SELECT consumed_at,revoked_at FROM recovery_intents"),
                         [(None, None)])
        self.assertEqual(len(self.notifications()), 1)
        self.consume(t)
        self.assertEqual(self.account_state(), (2, 1))
        self.assertEqual(len(self.notifications()), 2)

    def test_issue_failure_rolls_back_revocation_of_previous_intent(self):
        t = self.issue()
        with patch.object(self.service, "_metadata_event",
                          side_effect=sqlite3.OperationalError("falha sintética")):
            with self.assertRaises(sqlite3.OperationalError):
                self.issue()
        self.assertEqual(self.query("SELECT consumed_at,revoked_at FROM recovery_intents"),
                         [(None, None)])
        self.consume(t)

    def test_two_connections_concurrently_consume_only_one_effect(self):
        t = self.issue()
        barrier = Barrier(2, timeout=3)
        proof = self.proof(stage="consume")
        def worker(_):
            barrier.wait()
            try:
                self.service._consume_after_verified_recovery(t.token, proof)
                return True
            except RecoveryDenied:
                return False
        with ThreadPoolExecutor(max_workers=2) as pool:
            self.assertEqual(sum(pool.map(worker, range(2))), 1)
        self.assertEqual(self.account_state(), (2, 1))
        self.assertEqual(self.query("SELECT count(*) FROM notification_events WHERE event_kind='recovery-completed'"),
                         [(1,)])

    def test_concurrent_distinct_purposes_still_change_account_once(self):
        first = self.issue()
        second = self.issue(purpose="authenticator-recovery")
        barrier = Barrier(2, timeout=3)
        cases = [(first, "password-recovery"), (second, "authenticator-recovery")]
        def worker(case):
            ticket, purpose = case
            barrier.wait()
            try:
                self.consume(ticket, purpose=purpose)
                return True
            except RecoveryDenied:
                return False
        with ThreadPoolExecutor(max_workers=2) as pool:
            self.assertEqual(sum(pool.map(worker, cases)), 1)
        self.assertEqual(self.account_state(), (2, 1))
        self.assertEqual(self.query(
            "SELECT count(*) FROM recovery_intents WHERE consumed_at IS NOT NULL"), [(1,)])
        self.assertEqual(self.query(
            "SELECT count(*) FROM recovery_intents WHERE revoked_at IS NOT NULL"), [(1,)])

    def test_reopened_database_retains_consumption_and_generation(self):
        t = self.issue()
        old = self.service._snapshot_after_verified_login("acct-a")
        self.consume(t)
        reopened = RecoveryWorkflow(self.path, clock=self.clock,
                                    ttl_seconds=30, proof_max_age_seconds=10)
        self.assertFalse(reopened._session_generation_current(old))
        with self.assertRaises(RecoveryDenied):
            reopened._consume_after_verified_recovery(t.token, self.proof(stage="consume"))
        self.assertEqual(self.account_state(), (2, 1))

    def test_uniform_negative_errors_for_missing_wrong_and_expired(self):
        t = self.issue()
        cases = [("a" * 43, self.proof(stage="consume")),
                 (t.token, self.proof(account="acct-b", stage="consume")),
                 ("short", self.proof(stage="consume"))]
        failures = []
        for token, proof in cases:
            with self.assertRaises(RecoveryDenied) as captured:
                self.service._consume_after_verified_recovery(token, proof)
            failures.append(str(captured.exception))
        self.clock.now = t.expires_at
        with self.assertRaises(RecoveryDenied) as captured:
            self.consume(t)
        failures.append(str(captured.exception))
        self.assertEqual(len(set(failures)), 1)

    def test_clock_regression_before_issuance_denied(self):
        t = self.issue()
        self.clock.now -= 1
        with self.assertRaises(RecoveryDenied):
            self.consume(t)
        self.assertEqual(self.account_state(), (1, 0))

    def test_expired_token_cannot_be_revived_by_clock_regression(self):
        t = self.issue()
        self.clock.now = t.expires_at
        with self.assertRaises(RecoveryDenied) as expired:
            self.consume(t)
        # The ordinary denial has no business effect but preserves the time mark.
        self.assertEqual(self.account_state(), (1, 0))
        self.assertEqual(self.query("SELECT consumed_at,revoked_at FROM recovery_intents"),
                         [(None, None)])
        self.assertEqual(self.query("SELECT last_observed FROM recovery_clock"),
                         [(t.expires_at,)])
        self.clock.now = t.expires_at - 1
        with self.assertRaises(RecoveryDenied) as backward:
            self.consume(t)
        self.assertEqual(str(expired.exception), str(backward.exception))
        self.assertEqual(self.account_state(), (1, 0))
        self.assertEqual(len(self.notifications()), 1)

    def test_clock_watermark_from_denial_survives_reopening_database(self):
        t = self.issue()
        self.clock.now = t.expires_at + 5
        with self.assertRaises(RecoveryDenied):
            self.consume(t)
        # Move to a value which would otherwise be inside the ticket lifetime.
        self.clock.now = t.expires_at - 5
        reopened = RecoveryWorkflow(self.path, clock=self.clock,
                                    ttl_seconds=30, proof_max_age_seconds=10)
        with self.assertRaises(RecoveryDenied):
            reopened._consume_after_verified_recovery(t.token, self.proof(stage="consume"))
        self.assertEqual(self.query("SELECT last_observed FROM recovery_clock"),
                         [(t.expires_at + 5,)])
        self.assertEqual(self.account_state(), (1, 0))

    def test_business_rollback_preserves_observed_time(self):
        t = self.issue()
        self.clock.now += 10
        with patch.object(self.service, "_metadata_event",
                          side_effect=sqlite3.OperationalError("falha sintética")):
            with self.assertRaises(sqlite3.OperationalError):
                self.consume(t)
        self.assertEqual(self.account_state(), (1, 0))
        self.assertEqual(self.query("SELECT consumed_at,revoked_at FROM recovery_intents"),
                         [(None, None)])
        self.assertEqual(self.query("SELECT last_observed FROM recovery_clock"), [(1010,)])
        self.clock.now = 1009
        with self.assertRaises(RecoveryDenied):
            self.consume(t)
        self.clock.now = 1010
        self.consume(t)
        self.assertEqual(self.account_state(), (2, 1))

    def test_session_generation_checks_fail_closed_during_clock_regression(self):
        t = self.issue()
        session = self.service._snapshot_after_verified_login("acct-a")
        self.clock.now = t.expires_at
        self.assertTrue(self.service._session_generation_current(session))
        self.clock.now = t.expires_at - 5
        self.assertFalse(self.service._session_generation_current(session))
        with self.assertRaises(RecoveryDenied):
            self.service._snapshot_after_verified_login("acct-a")
        with self.assertRaises(RecoveryDenied):
            self.consume(t)

    def test_invalid_policy_limits_rejected_before_db_operations(self):
        for kwargs in ({"ttl_seconds": 0}, {"ttl_seconds": 901},
                       {"proof_max_age_seconds": 0}, {"proof_max_age_seconds": 301},
                       {"ttl_seconds": True}):
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                RecoveryWorkflow(self.path, **kwargs)


if __name__ == "__main__":
    unittest.main()
