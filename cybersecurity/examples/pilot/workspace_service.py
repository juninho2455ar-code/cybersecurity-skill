"""Fictional local-only company workspace. No network/authentication provider."""
from copy import copy
from dataclasses import dataclass
from threading import RLock


class Denied(Exception):
    pass


@dataclass(frozen=True)
class Actor:
    subject: str
    tenant: str
    role: str


class Workspace:
    def __init__(self):
        self._lock = RLock()
        self._state = ({
            ("org-a", "contract-1"): {"label": "Alpha", "owner": "user-a"},
            ("org-b", "contract-1"): {"label": "Beta", "owner": "user-b"}
        }, [])
        self.roles = {("user-a", "org-a"): "editor", ("user-b", "org-b"): "viewer"}

    # Accessors preserve the fixture setup/introspection API. Direct writes are
    # reserved for trusted synthetic test setup; no production persistence.
    @property
    def records(self):
        with self._lock:
            return self._state[0]

    @records.setter
    def records(self, records):
        with self._lock:
            self._state = (records, self._state[1])

    @property
    def audit(self):
        with self._lock:
            return self._state[1]

    @audit.setter
    def audit(self, audit):
        with self._lock:
            self._state = (self._state[0], audit)

    def read(self, actor, record):
        with self._lock:
            if self.roles.get((actor.subject, actor.tenant)) not in ("editor", "viewer"):
                raise Denied("not allowed")
            item = self.records.get((actor.tenant, record))
            if item is None:
                raise Denied("not allowed")
            return {"label": item["label"]}

    def rename(self, actor, record, label):
        with self._lock:
            if self.roles.get((actor.subject, actor.tenant)) != "editor":
                raise Denied("not allowed")
            if not isinstance(label, str) or not label.strip() or len(label) > 80:
                raise ValueError("invalid")
            key = (actor.tenant, record)
            records, audit = self._state
            item = records.get(key)
            if item is None:
                raise Denied("not allowed")

            # Stage both effects in private copies. Only publish the pair
            # after the synthetic storage write and required audit succeed.
            # This is an in-memory fixture pattern, not a DB transaction.
            next_records = copy(records)
            next_item = copy(item)
            next_item["label"] = label
            next_records[key] = next_item
            next_audit = copy(audit)
            next_audit.append(("rename", actor.tenant, record))
            self._state = (next_records, next_audit)
            return {"label": label}

    def export(self, actor):
        with self._lock:
            if self.roles.get((actor.subject, actor.tenant)) not in ("editor", "viewer"):
                raise Denied("not allowed")
            return [self.read(actor, key[1]) for key in self.records if key[0] == actor.tenant]
