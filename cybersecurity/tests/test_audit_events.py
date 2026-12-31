"""Offline synthetic tests; stdlib only. Run from skill root with unittest."""
import json
import sqlite3
import unittest
from dataclasses import replace
from datetime import datetime, timedelta, timezone
from uuid import UUID, uuid4

from examples.audit_events import (
    ActorType, AuditError, AuditEvent, AuditUnavailable, Delivery, Diagnostic,
    Event, Outcome, Reason, ResourceType, Service, commit_demo_change,
    demo_event, diagnostic_from_metadata, emit_optional, optional_health_event, setup_demo,
)


class AuditSchemaTests(unittest.TestCase):
    def test_json_contract_and_time(self):
        event = demo_event()
        item = json.loads(event.line())
        self.assertEqual(item["schema_version"], 1)
        self.assertEqual(item["event"], "configuration.changed")
        self.assertEqual(item["event_id"], str(event.event_id))
        self.assertEqual(item["resource_type"], "config")
        self.assertEqual(item["outcome"], "confirmed")
        self.assertEqual(datetime.fromisoformat(item["occurred_at_utc"]).utcoffset(), timedelta(0))
        self.assertNotIn("\n", event.line())

    def test_timestamp_stable_across_serialization(self):
        event = demo_event()
        self.assertEqual(event.line(), event.line())

    def test_naive_timestamp_rejected(self):
        with self.assertRaisesRegex(AuditError, "^audit_timestamp_must_be_utc$"):
            replace(demo_event(), occurred_at=datetime(2026, 1, 1))

    def test_non_utc_timestamp_rejected(self):
        with self.assertRaisesRegex(AuditError, "^audit_timestamp_must_be_utc$"):
            replace(demo_event(), occurred_at=datetime(2026, 1, 1, tzinfo=timezone(timedelta(hours=-3))))

    def test_correlation_keeps_events_distinct(self):
        correlation = uuid4()
        first, second = demo_event(correlation_id=correlation), demo_event(correlation_id=correlation)
        a, b = json.loads(first.line()), json.loads(second.line())
        self.assertEqual(a["correlation_id"], b["correlation_id"])
        self.assertNotEqual(a["event_id"], b["event_id"])

    def test_allowlist_drops_sensitive_extras(self):
        sentinel = "SYNTHETIC_DO_NOT_RECORD\n"
        metadata = {
            "password": sentinel, "headers": {"Authorization": sentinel},
            "body": sentinel, "nested": {"token": sentinel},
            "diagnostic": Diagnostic.REVIEW_REQUIRED,
        }
        event = demo_event(diagnostic=diagnostic_from_metadata(metadata))
        line = event.line()
        self.assertIn("review_required", line)
        for item in ("SYNTHETIC", "password", "Authorization", "headers", "body", "nested", "token"):
            self.assertNotIn(item, line)

    def test_allowed_field_rejects_raw_text_and_nested_data(self):
        for value in ("review_required", {"raw": "SYNTHETIC"}, ["SYNTHETIC"], 5, None):
            with self.subTest(value=type(value).__name__):
                self.assertIsNone(diagnostic_from_metadata({"diagnostic": value}))
        self.assertIsNone(diagnostic_from_metadata("not a dict"))
        self.assertNotIn("diagnostic", json.loads(demo_event().line()))

    def test_no_free_text_in_schema(self):
        with self.assertRaisesRegex(AuditError, "^invalid_audit_field$"):
            replace(demo_event(), reason="SYNTHETIC\n")
        with self.assertRaisesRegex(AuditError, "^invalid_audit_field$"):
            replace(demo_event(), actor_ref="SYNTHETIC")

    def test_uuid1_identifier_rejected(self):
        with self.assertRaisesRegex(AuditError, "^invalid_audit_identifier$"):
            replace(demo_event(), correlation_id=UUID("00000000-0000-1000-8000-000000000001"))

    def test_require_auth_context_for_known_actor(self):
        with self.assertRaisesRegex(AuditError, "^missing_actor_reference$"):
            replace(demo_event(), actor_ref=None)

    def test_unknown_actor_has_no_identity_reference(self):
        with self.assertRaisesRegex(AuditError, "^unexpected_actor_reference$"):
            replace(demo_event(), actor_type=ActorType.UNKNOWN)
        event = AuditEvent(Service.API, Event.AUTHORIZATION_DENIED, Outcome.DENIED,
                           Reason.POLICY_DENIED, uuid4(), ActorType.UNKNOWN)
        self.assertNotIn("actor_ref", json.loads(event.line()))

    def test_resource_reference_requires_both_fields(self):
        with self.assertRaisesRegex(AuditError, "^incomplete_resource_reference$"):
            replace(demo_event(), resource_ref=None)

    def test_denied_event_cannot_report_success(self):
        with self.assertRaisesRegex(AuditError, "^inconsistent_authorization_event$"):
            replace(demo_event(), event=Event.AUTHORIZATION_DENIED)
        with self.assertRaisesRegex(AuditError, "^inconsistent_audit_outcome$"):
            replace(demo_event(), outcome=Outcome.DENIED)

    def test_indeterminate_is_a_distinct_outcome(self):
        event = replace(demo_event(), service=Service.FINANCE,
                        event=Event.FINANCIAL_RECONCILIATION,
                        outcome=Outcome.INDETERMINATE,
                        reason=Reason.RECONCILIATION_REQUIRED,
                        resource_type=ResourceType.PAYMENT)
        self.assertEqual(json.loads(event.line())["outcome"], "indeterminate")

    def test_optional_sink_success(self):
        lines = []
        self.assertIs(emit_optional(optional_health_event(), lines.append), Delivery.CONFIRMED)
        self.assertEqual(len(lines), 1)
        self.assertEqual(json.loads(lines[0])["event"], "operations.health")

    def test_optional_sink_rejects_critical_event(self):
        lines = []
        with self.assertRaisesRegex(AuditError, "^critical_event_requires_audit_path$"):
            emit_optional(demo_event(), lines.append)
        self.assertEqual(lines, [])

    def test_optional_sink_failure_is_not_confirmed(self):
        def unavailable(_):
            raise OSError("SYNTHETIC_EXCEPTION_DETAIL")
        self.assertIs(emit_optional(optional_health_event(), unavailable), Delivery.NOT_CONFIRMED)

    def test_optional_sink_partial_write_is_not_confirmed(self):
        lines = []
        def ambiguous(line):
            lines.append(line)
            raise OSError("SYNTHETIC_FAILURE")
        self.assertIs(emit_optional(optional_health_event(), ambiguous), Delivery.NOT_CONFIRMED)
        self.assertEqual(len(lines), 1)

    def test_optional_sink_unexpected_failure_not_hidden(self):
        def programming_error(_):
            raise ValueError("synthetic programming error")
        with self.assertRaises(ValueError):
            emit_optional(optional_health_event(), programming_error)


class AtomicAuditTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:", isolation_level=None)
        setup_demo(self.db)
    def tearDown(self):
        self.db.close()
    def version(self):
        return self.db.execute("SELECT version FROM demo_settings").fetchone()[0]
    def count(self):
        return self.db.execute("SELECT COUNT(*) FROM audit_events").fetchone()[0]

    def test_success_commits_business_and_audit(self):
        event = demo_event()
        self.assertEqual(commit_demo_change(self.db, event), "committed")
        self.assertEqual(self.version(), 1)
        self.assertEqual(self.count(), 1)
        row = self.db.execute("SELECT event_id,event_json FROM audit_events").fetchone()
        self.assertEqual(row[0], str(event.event_id))
        self.assertEqual(json.loads(row[1])["event_id"], row[0])

    def test_missing_audit_table_rolls_back_business(self):
        self.db.execute("DROP TABLE audit_events")
        with self.assertRaisesRegex(AuditUnavailable, "^required_audit_not_persisted$"):
            commit_demo_change(self.db, demo_event())
        self.assertEqual(self.version(), 0)
        self.assertFalse(self.db.in_transaction)

    def test_duplicate_event_rolls_back_second_effect(self):
        event = demo_event()
        commit_demo_change(self.db, event)
        with self.assertRaises(AuditUnavailable):
            commit_demo_change(self.db, event)
        self.assertEqual(self.version(), 1)
        self.assertEqual(self.count(), 1)

    def test_nested_transaction_preserved_and_rejected(self):
        self.db.execute("BEGIN")
        self.db.execute("UPDATE demo_settings SET version=9 WHERE id=1")
        with self.assertRaisesRegex(AuditError, "^demo_requires_no_transaction$"):
            commit_demo_change(self.db, demo_event())
        self.assertTrue(self.db.in_transaction)
        self.db.execute("ROLLBACK")
        self.assertEqual(self.version(), 0)
        self.assertEqual(self.count(), 0)

    def test_missing_resource_creates_no_success_audit(self):
        self.db.execute("DELETE FROM demo_settings")
        with self.assertRaisesRegex(AuditError, "^demo_resource_missing$"):
            commit_demo_change(self.db, demo_event())
        self.assertEqual(self.count(), 0)

    def test_invalid_event_creates_no_effect(self):
        event = replace(demo_event(), service=Service.FINANCE)
        with self.assertRaisesRegex(AuditError, "^invalid_demo_event$"):
            commit_demo_change(self.db, event)
        self.assertEqual(self.version(), 0)
        self.assertEqual(self.count(), 0)

    def test_audit_failure_detail_not_leaked(self):
        self.db.executescript("""
            CREATE TRIGGER reject_event BEFORE INSERT ON audit_events BEGIN
                SELECT RAISE(ABORT,'SYNTHETIC_SECRET_DB_DETAIL');
            END;
        """)
        with self.assertRaises(AuditUnavailable) as cm:
            commit_demo_change(self.db, demo_event())
        self.assertNotIn("SYNTHETIC", str(cm.exception))
        self.assertEqual(self.version(), 0)
        self.assertEqual(self.count(), 0)
        self.assertFalse(self.db.in_transaction)

    def test_legacy_default_connection_transaction(self):
        db = sqlite3.connect(":memory:")
        try:
            setup_demo(db)
            db.commit()
            self.assertEqual(commit_demo_change(db, demo_event()), "committed")
            self.assertFalse(db.in_transaction)
            self.assertEqual(db.execute("SELECT version FROM demo_settings").fetchone()[0], 1)
        finally:
            db.close()


if __name__ == "__main__":
    unittest.main()
