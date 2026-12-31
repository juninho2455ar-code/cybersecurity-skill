"""Synthetic local pattern: structured audit and atomic audit with a business write.

Python >=3.10; standard library only. Run this file to demonstrate an in-memory
SQLite operation. No network, credentials, real users, or external effects.

Inputs are internal non-secret UUID objects resolved by the authorized service,
never request bodies, session tokens, bearer tokens, or raw provider data. A UUID
type check cannot establish that an identifier is non-secret or authorized.
This is not an authentication/authorization module, append-only log, or SIEM.
"""
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
import json
import sqlite3
from typing import Callable
from uuid import UUID, uuid4


class AuditError(Exception):
    """Operation or audit record could not be completed (sanitized message)."""


class AuditUnavailable(AuditError):
    """Audit persistence did not confirm success."""


class Service(str, Enum):
    API = "api"
    IDENTITY = "identity"
    WORKER = "worker"
    FINANCE = "finance"
    DEMO = "demo"


class Event(str, Enum):
    PRIVILEGE_CHANGED = "privilege.changed"
    MFA_CHANGED = "mfa.changed"
    SESSION_REVOKED = "session.revoked"
    KEY_CHANGED = "key.changed"
    PAYOUT_DESTINATION_CHANGED = "payout.destination.changed"
    ADMIN_ACTION = "admin.action"
    AUTHORIZATION_DENIED = "authorization.denied"
    CONFIG_CHANGED = "configuration.changed"
    SERVICE_ACTION = "service.action"
    FINANCIAL_RECONCILIATION = "financial.reconciliation"
    RESTORE_VERIFIED = "restore.verified"
    OPS_HEALTH = "operations.health"


class Outcome(str, Enum):
    CONFIRMED = "confirmed"
    DENIED = "denied"
    FAILED = "failed"
    PENDING = "pending"
    INDETERMINATE = "indeterminate"


class Reason(str, Enum):
    POLICY_ALLOWED = "policy_allowed"
    POLICY_DENIED = "policy_denied"
    DEPENDENCY_UNAVAILABLE = "dependency_unavailable"
    RECONCILIATION_REQUIRED = "reconciliation_required"
    OPERATION_PENDING = "operation_pending"
    VALIDATED = "validated"


class ActorType(str, Enum):
    USER = "user"
    SERVICE = "service"
    UNKNOWN = "unknown"


class ResourceType(str, Enum):
    ACCOUNT = "account"
    POLICY = "policy"
    SESSION = "session_ref"  # Internal non-authenticating reference only.
    KEY = "key_ref"
    PAYMENT = "payment"
    CONFIG = "config"
    JOB = "job"


class Diagnostic(str, Enum):
    RETRY_SCHEDULED = "retry_scheduled"
    DEPENDENCY_UNAVAILABLE = "dependency_unavailable"
    REVIEW_REQUIRED = "review_required"


class Delivery(str, Enum):
    CONFIRMED = "confirmed"
    NOT_CONFIRMED = "not_confirmed"


VALID_REASONS = {
    Outcome.CONFIRMED: frozenset({Reason.POLICY_ALLOWED, Reason.VALIDATED}),
    Outcome.DENIED: frozenset({Reason.POLICY_DENIED}),
    Outcome.FAILED: frozenset({Reason.DEPENDENCY_UNAVAILABLE}),
    Outcome.PENDING: frozenset({Reason.OPERATION_PENDING}),
    Outcome.INDETERMINATE: frozenset({Reason.RECONCILIATION_REQUIRED}),
}


def _require_type(value, expected):
    if type(value) is not expected:
        # Do not include repr(value) or the originating request in errors.
        raise AuditError("invalid_audit_field")


def _optional_uuid(value):
    if value is not None:
        _require_type(value, UUID)
        if value.version != 4:
            raise AuditError("invalid_audit_identifier")


@dataclass(frozen=True)
class AuditEvent:
    service: Service
    event: Event
    outcome: Outcome
    reason: Reason
    correlation_id: UUID
    actor_type: ActorType
    actor_ref: UUID | None = None
    tenant_ref: UUID | None = None
    resource_type: ResourceType | None = None
    resource_ref: UUID | None = None
    diagnostic: Diagnostic | None = None
    event_id: UUID = field(default_factory=uuid4)
    occurred_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))

    def __post_init__(self):
        self.validate()

    def validate(self):
        for value, expected in (
            (self.service, Service), (self.event, Event),
            (self.outcome, Outcome), (self.reason, Reason),
            (self.actor_type, ActorType),
            (self.correlation_id, UUID), (self.event_id, UUID),
        ):
            _require_type(value, expected)
        for value in (self.correlation_id, self.event_id, self.actor_ref,
                      self.tenant_ref, self.resource_ref):
            _optional_uuid(value)
        _require_type(self.occurred_at, datetime)
        if self.occurred_at.tzinfo is not timezone.utc:
            raise AuditError("audit_timestamp_must_be_utc")
        if self.resource_type is not None:
            _require_type(self.resource_type, ResourceType)
        if (self.resource_type is None) != (self.resource_ref is None):
            raise AuditError("incomplete_resource_reference")
        if self.actor_type is ActorType.UNKNOWN and self.actor_ref is not None:
            raise AuditError("unexpected_actor_reference")
        if self.actor_type is not ActorType.UNKNOWN and self.actor_ref is None:
            raise AuditError("missing_actor_reference")
        if self.diagnostic is not None:
            _require_type(self.diagnostic, Diagnostic)
        if self.reason not in VALID_REASONS[self.outcome]:
            raise AuditError("inconsistent_audit_outcome")
        if self.event is Event.AUTHORIZATION_DENIED and self.outcome is not Outcome.DENIED:
            raise AuditError("inconsistent_authorization_event")

    def line(self) -> str:
        """Serialize only controlled fields, in a single JSON record."""
        self.validate()
        data = {
            "schema_version": 1,
            "occurred_at_utc": self.occurred_at.isoformat(timespec="milliseconds"),
            "event_id": str(self.event_id),
            "service": self.service.value,
            "event": self.event.value,
            "outcome": self.outcome.value,
            "reason": self.reason.value,
            "correlation_id": str(self.correlation_id),
            "actor_type": self.actor_type.value,
        }
        if self.actor_ref is not None:
            data["actor_ref"] = str(self.actor_ref)
        if self.tenant_ref is not None:
            data["tenant_ref"] = str(self.tenant_ref)
        if self.resource_type is not None:
            data["resource_type"] = self.resource_type.value
            data["resource_ref"] = str(self.resource_ref)
        if self.diagnostic is not None:
            data["diagnostic"] = self.diagnostic.value
        return json.dumps(data, ensure_ascii=True, separators=(",", ":"))


def diagnostic_from_metadata(metadata: dict | None) -> Diagnostic | None:
    """Allowlist one preclassified enum; drop unknown/free-text/nested fields.

    This intentionally does not traverse or copy extra request data. Prefer not
    passing raw request metadata at all. Filtering is not an assurance that a
    UUID or other internal identifier has appropriate semantics.
    """
    if type(metadata) is not dict:
        return None
    diagnostic = metadata.get("diagnostic")
    return diagnostic if type(diagnostic) is Diagnostic else None


def emit_optional(event: AuditEvent, sink: Callable[[str], None]) -> Delivery:
    """Optional telemetry only; caller MUST observe and act on not_confirmed.

    CONFIRMED means the callable returned successfully, not remote durability.
    A partial write may have happened. Do not blindly retry the business
    operation. The generic result intentionally excludes backend errors.
    """
    _require_type(event, AuditEvent)
    if event.event is not Event.OPS_HEALTH:
        raise AuditError("critical_event_requires_audit_path")
    line = event.line()  # Validation errors must not be swallowed.
    try:
        sink(line)
    except (OSError, sqlite3.Error):
        return Delivery.NOT_CONFIRMED
    return Delivery.CONFIRMED


def setup_demo(connection: sqlite3.Connection):
    """Create only synthetic demo tables on the supplied local test DB."""
    if connection.in_transaction:
        raise AuditError("setup_requires_no_transaction")
    connection.executescript("""
    CREATE TABLE IF NOT EXISTS demo_settings (
        id INTEGER PRIMARY KEY CHECK (id = 1),
        version INTEGER NOT NULL CHECK (version >= 0)
    );
    INSERT OR IGNORE INTO demo_settings VALUES (1, 0);
    CREATE TABLE IF NOT EXISTS audit_events (
        event_id TEXT PRIMARY KEY,
        event_json TEXT NOT NULL
    );
    """)


def _append_required(connection: sqlite3.Connection, event: AuditEvent):
    """Call inside an owned transaction; propagate failure to its rollback."""
    if not connection.in_transaction:
        raise AuditError("audit_transaction_required")
    _require_type(event, AuditEvent)
    line = event.line()
    try:
        connection.execute(
            "INSERT INTO audit_events(event_id, event_json) VALUES (?, ?)",
            (str(event.event_id), line),
        )
    except sqlite3.Error:
        raise AuditUnavailable("required_audit_not_persisted") from None


def commit_demo_change(connection: sqlite3.Connection, event: AuditEvent) -> str:
    """Increment an artificial version + audit atomically, or rollback both.

    Own BEGIN / COMMIT / ROLLBACK explicitly, including legacy autocommit
    connection modes. Reject nested transactions to avoid committing unrelated
    work. This illustrates only local consistency; not distributed effects.
    """
    if connection.in_transaction:
        raise AuditError("demo_requires_no_transaction")
    _require_type(event, AuditEvent)
    if (event.service, event.event, event.outcome, event.resource_type) != (
            Service.DEMO, Event.CONFIG_CHANGED, Outcome.CONFIRMED, ResourceType.CONFIG):
        raise AuditError("invalid_demo_event")
    try:
        connection.execute("BEGIN")
        result = connection.execute("UPDATE demo_settings SET version = version + 1 WHERE id=1")
        if result.rowcount != 1:
            raise AuditError("demo_resource_missing")
        _append_required(connection, event)
        connection.execute("COMMIT")
    except BaseException as error:
        # Restore atomicity for interrupt/validation failures too; expose only
        # a bounded category for expected DB failures, never the DB message.
        if connection.in_transaction:
            try:
                connection.execute("ROLLBACK")
            except sqlite3.Error:
                # Caller must quarantine/discard the unusable connection and
                # reconcile unknown state independently before any retry.
                raise AuditUnavailable("transaction_outcome_not_confirmed") from None
        if isinstance(error, sqlite3.Error):
            raise AuditUnavailable("demo_transaction_not_confirmed") from None
        raise
    return "committed"


def optional_health_event() -> AuditEvent:
    """Artificial noncritical health observation, not proof of remote availability."""
    return AuditEvent(Service.DEMO, Event.OPS_HEALTH, Outcome.CONFIRMED,
                      Reason.VALIDATED, uuid4(), ActorType.SERVICE, actor_ref=uuid4())


def demo_event(*, correlation_id=None, diagnostic=None) -> AuditEvent:
    return AuditEvent(
        service=Service.DEMO,
        event=Event.CONFIG_CHANGED,
        outcome=Outcome.CONFIRMED,
        reason=Reason.POLICY_ALLOWED,
        correlation_id=correlation_id if correlation_id is not None else uuid4(),
        actor_type=ActorType.SERVICE,
        actor_ref=uuid4(),
        resource_type=ResourceType.CONFIG,
        resource_ref=uuid4(),
        diagnostic=diagnostic,
    )


if __name__ == "__main__":
    with sqlite3.connect(":memory:", isolation_level=None) as db:
        setup_demo(db)
        event = demo_event()
        print(commit_demo_change(db, event))
        print(db.execute("SELECT version FROM demo_settings").fetchone()[0])
        print(db.execute("SELECT event_json FROM audit_events").fetchone()[0])
