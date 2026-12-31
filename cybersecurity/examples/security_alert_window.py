"""Local synthetic aggregation of sanitized, verified security events.

Only event IDs/tenants from an authorized audit pipeline; no client assertions,
no secrets, no outgoing alerts, no real monitoring, no automatic restrictions.
Bounded memory and monotonic time; deliberately fails explicitly on capacity.
"""
from dataclasses import dataclass
from enum import Enum
from threading import Lock
from math import isfinite
from time import monotonic
from uuid import UUID

class AlertError(ValueError): pass
class AlertUnavailable(RuntimeError): pass

class Signal(Enum):
    AUTH_DENIED="authorization.denied"
    ADMIN_PRIVILEGE="admin.privilege.changed"
    MFA_CHANGE="mfa.changed"
    PAYOUT_DESTINATION="payout.destination.changed"

class Priority(Enum):
    REVIEW="review"
    URGENT="urgent"

@dataclass(frozen=True)
class AuditSignal:
    event_id: UUID
    tenant: UUID
    kind: Signal

@dataclass(frozen=True)
class Notice:
    tenant: UUID
    kind: Signal
    priority: Priority
    count: int

@dataclass(frozen=True)
class Policy:
    window_seconds: int=60
    denied_threshold: int=3
    max_events: int=256
    def __post_init__(self):
        if any(type(v) is not int or v<1 for v in (self.window_seconds,self.denied_threshold,self.max_events)):
            raise AlertError("invalid alert policy")
        if self.denied_threshold>self.max_events:
            raise AlertError("invalid alert policy")

class AlertWindow:
    def __init__(self,policy=Policy(),clock=monotonic):
        if type(policy) is not Policy:raise AlertError("invalid alert policy")
        self.policy=policy;self.clock=clock;self._lock=Lock()
        self._events={};self._counts={};self._last=None;self._window=None

    def observe(self,event:AuditSignal):
        if type(event) is not AuditSignal or type(event.event_id) is not UUID or type(event.tenant) is not UUID or type(event.kind) is not Signal:
            raise AlertError("invalid audit signal")
        with self._lock:
            try:
                now=self.clock()
                if type(now) not in (int,float) or not isfinite(now) or now<0 or (self._last is not None and now<self._last):
                    raise ValueError
                window=int(now//self.policy.window_seconds)
            except Exception:
                raise AlertUnavailable("alert decision unavailable") from None
            self._last=now
            if window!=self._window:
                self._events.clear();self._counts.clear();self._window=window
            prior=self._events.get(event.event_id)
            key=(event.tenant,event.kind)
            if prior is not None:
                if prior!=key:raise AlertError("contradictory audit reference")
                return None
            if len(self._events)>=self.policy.max_events:
                raise AlertUnavailable("alert capacity exceeded")
            self._events[event.event_id]=key
            count=self._counts.get(key,0)+1
            self._counts[key]=count
            if event.kind is Signal.AUTH_DENIED:
                return Notice(event.tenant,event.kind,Priority.REVIEW,count) if count==self.policy.denied_threshold else None
            # First high-risk signal of each kind per tenant per window requires
            # investigation, not a declaration of compromise or auto-lockout.
            return Notice(event.tenant,event.kind,Priority.URGENT,count) if count==1 else None
