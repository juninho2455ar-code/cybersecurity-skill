"""Local synthetic model of scoped precautionary restrictions.
No login, network, IP lookup, real identities, or automatic global shutdown.
Signals are supplied by a trusted fixture; they are not proof of compromise.
"""
from dataclasses import dataclass
from threading import RLock
from enum import Enum

class Decision(str, Enum):
    ALLOW = "allow"
    DENY = "deny"
    STEP_UP = "step_up"
    HOLD = "hold"

class Scope(str, Enum):
    READ = "read"
    SENSITIVE_READ = "sensitive_read"
    ADMIN = "admin"
    FINANCIAL = "financial"

class Signal(str, Enum):
    UNKNOWN_DEVICE = "unknown_device"
    CREDENTIAL_ALERT = "credential_alert"
    DIRECTORY_UNAVAILABLE = "directory_unavailable"
    AUDIT_UNAVAILABLE = "audit_unavailable"

@dataclass(frozen=True)
class Context:
    tenant: str
    subject: str
    role: str
    active: bool = True
    recent_factor: bool = False

@dataclass(frozen=True)
class Hold:
    tenant: str
    scope: Scope
    reason: Signal
    generation: int

class Guard:
    """Single-process model; do not expose methods directly to browser inputs."""
    def __init__(self):
        self._holds = {}
        self._approvals = {}
        self._audit = []
        self._generation = 0
        self._lock = RLock()

    def audit(self):
        with self._lock:
            return tuple(self._audit)

    def signal(self, tenant, scope, signal, *, source_verified):
        if not isinstance(tenant, str) or not tenant or not isinstance(scope, Scope) or not isinstance(signal, Signal):
            raise ValueError("invalid fixture signal")
        if source_verified is not True or scope == Scope.READ:
            return False
        if signal != Signal.CREDENTIAL_ALERT:
            return False
        with self._lock:
            key = tenant, scope
            if key in self._holds:
                return False
            self._generation += 1
            self._holds[key] = Hold(tenant, scope, signal, self._generation)
            self._audit.append(("hold", tenant, scope.value, signal.value, self._generation))
            return True

    def decide(self, ctx, tenant, scope, *, signal=None, context_available=True, audit_available=True):
        if not isinstance(ctx, Context) or not isinstance(scope, Scope) or not isinstance(tenant, str):
            return Decision.DENY
        if (ctx.active is not True or not isinstance(ctx.subject, str) or not ctx.subject
                or not isinstance(ctx.role, str) or not tenant or ctx.tenant != tenant):
            return Decision.DENY
        roles = {Scope.READ: {"viewer","admin","finance","recovery"},
                 Scope.SENSITIVE_READ: {"admin","finance"},
                 Scope.ADMIN: {"admin"}, Scope.FINANCIAL: {"finance"}}
        if ctx.role not in roles[scope]:
            return Decision.DENY
        if context_available is not True or (signal is not None and not isinstance(signal, Signal)) or signal == Signal.DIRECTORY_UNAVAILABLE:
            return Decision.DENY
        if scope == Scope.READ:
            # A current per-identity credential alert is distinct from a scoped
            # tenant hold. Low-risk authenticated reads need a new decision.
            return Decision.STEP_UP if signal == Signal.CREDENTIAL_ALERT else Decision.ALLOW
        with self._lock:
            if (tenant, scope) in self._holds:
                return Decision.HOLD
            if audit_available is not True or signal == Signal.AUDIT_UNAVAILABLE:
                return Decision.DENY
            if signal == Signal.CREDENTIAL_ALERT:
                return Decision.HOLD
            if ctx.recent_factor is not True or signal == Signal.UNKNOWN_DEVICE:
                return Decision.STEP_UP
            return Decision.ALLOW

    def approve_release(self, ctx, tenant, scope, *, generation, audit_available=True):
        """Two distinct current fixture recovery operators are necessary for release.
        The fixture caller must ensure current authenticated identities and proper
        separation of duties. It does not persist or implement real approvals.
        """
        if (not isinstance(ctx, Context) or ctx.tenant != tenant or ctx.role != "recovery"
                or ctx.active is not True or ctx.recent_factor is not True or not isinstance(ctx.subject, str) or not ctx.subject
                or not isinstance(tenant, str) or not tenant or not isinstance(scope, Scope) or type(generation) is not int
                or audit_available is not True):
            return False
        with self._lock:
            key = tenant, scope
            hold = self._holds.get(key)
            if hold is None or hold.generation != generation:
                return False
            approvals = self._approvals.setdefault((key, generation), set())
            if ctx.subject in approvals:
                return False
            approvals.add(ctx.subject)
            self._audit.append(("approval", tenant, scope.value, generation, ctx.subject))
            # Approval record is never by itself authorization to clear a hold.
            return len(approvals) >= 2

    def release(self, tenant, scope, generation, *, current_approvers, audit_available=True):
        """Revalidate both authoritative fixture identities before releasing."""
        if (audit_available is not True or not isinstance(scope, Scope) or type(generation) is not int
                or not isinstance(tenant, str) or not tenant
                or not isinstance(current_approvers, (tuple, list)) or len(current_approvers)>20):
            return False
        with self._lock:
            key = tenant, scope
            hold = self._holds.get(key)
            if hold is None or hold.generation != generation:
                return False
            approvals = self._approvals.get((key, generation), set())
            subjects = set()
            valid = set()
            for ctx in current_approvers:
                if not isinstance(ctx, Context) or ctx.tenant != tenant or not isinstance(ctx.subject, str) or not ctx.subject:
                    return False
                if ctx.subject in subjects:  # canonical identity list must be unambiguous
                    return False
                subjects.add(ctx.subject)
                if ctx.role == "recovery" and ctx.active is True and ctx.recent_factor is True:
                    valid.add(ctx.subject)
            if len(approvals & valid) < 2:
                return False
            del self._holds[key]
            self._approvals.pop((key, generation), None)
            self._audit.append(("release", tenant, scope.value, generation))
            return True

    def generation(self, tenant, scope):
        with self._lock:
            hold = self._holds.get((tenant, scope))
            return None if hold is None else hold.generation
