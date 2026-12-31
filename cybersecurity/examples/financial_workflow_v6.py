"""Defensive local payment workflow: server API -> durable ledger/outbox -> worker.
Two independent SQLite files, synthetic minor units and fictional provider.
No network, credentials, real funds, UI, or production payment integration.
"""
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
import re
import sqlite3
from uuid import uuid4

IDENT = re.compile(r"[A-Za-z0-9_-]{1,80}\Z")
CURRENCIES = frozenset(("BRL", "USD"))
MAX_AMOUNT = 1_000_000_000


class Denied(ValueError):
    pass


class SimulatedCrash(RuntimeError):
    pass


def identifier(value):
    if type(value) is not str or not IDENT.fullmatch(value):
        raise Denied("invalid identifier")
    return value


def amount(value):
    if type(value) is not int or not 1 <= value <= MAX_AMOUNT:
        raise Denied("invalid minor-unit amount")
    return value


def currency(value):
    if type(value) is not str or value not in CURRENCIES:
        raise Denied("unsupported currency")
    return value


@contextmanager
def tx(path):
    conn = sqlite3.connect(path, timeout=10, isolation_level=None)
    conn.row_factory = sqlite3.Row
    try:
        conn.execute("PRAGMA foreign_keys=ON")
        conn.execute("BEGIN IMMEDIATE")
        yield conn
        conn.commit()
    except BaseException:
        conn.rollback()
        raise
    finally:
        conn.close()


@dataclass(frozen=True)
class Identity:
    """Trusted server-side identity fixture, never parsed from request form."""
    tenant: str
    actor: str
    active: bool


@dataclass(frozen=True)
class ProviderFact:
    """Internal synthetic observation, not a webhook body from a client."""
    provider_key: str
    tenant: str
    account: str
    currency: str
    amount: int
    outcome: str


class SimulatedProvider:
    """Financial effect and idempotency persist in a separate SQLite store."""
    def __init__(self, path: Path):
        self.path = Path(path)
        with tx(self.path) as db:
            db.execute("""CREATE TABLE IF NOT EXISTS effects(
                provider_key TEXT PRIMARY KEY, tenant TEXT NOT NULL,
                account TEXT NOT NULL, currency TEXT NOT NULL,
                amount INTEGER NOT NULL CHECK(amount > 0),
                outcome TEXT NOT NULL CHECK(outcome IN ('accepted','rejected')))""")

    def submit(self, fact: ProviderFact, *, timeout_after_accept=False):
        if type(fact) is not ProviderFact:
            raise Denied("internal fact required")
        for v in (fact.provider_key, fact.tenant, fact.account):
            identifier(v)
        currency(fact.currency)
        amount(fact.amount)
        if fact.outcome not in ("accepted", "rejected") or type(timeout_after_accept) is not bool:
            raise Denied("invalid fixture outcome")
        values = (fact.provider_key, fact.tenant, fact.account, fact.currency, fact.amount, fact.outcome)
        with tx(self.path) as db:
            old = db.execute("SELECT * FROM effects WHERE provider_key=?", (fact.provider_key,)).fetchone()
            if old is None:
                db.execute("INSERT INTO effects VALUES(?,?,?,?,?,?)", values)
                observed = fact
            else:
                if tuple(old[k] for k in ("tenant", "account", "currency", "amount")) != values[1:5]:
                    raise Denied("conflicting provider key")
                observed = ProviderFact(*tuple(old))
        if timeout_after_accept:
            raise TimeoutError("simulated response lost after provider commit")
        return observed

    def observe(self, key):
        identifier(key)
        with tx(self.path) as db:
            r = db.execute("SELECT * FROM effects WHERE provider_key=?", (key,)).fetchone()
            return ProviderFact(*tuple(r)) if r else None

    def count(self):
        with tx(self.path) as db:
            return db.execute("SELECT COUNT(*) FROM effects").fetchone()[0]


class Workflow:
    """SQLite transaction serializes local reservations and posting pairs.

    Balances are derived from signed integer postings; each posting operation
    contributes two entries for the same tenant, account and currency.
    """
    def __init__(self, path: Path, provider: SimulatedProvider):
        self.path = Path(path)
        if type(provider) is not SimulatedProvider or self.path.resolve() == provider.path.resolve():
            raise Denied("configured independent provider fixture required")
        self.provider = provider
        with tx(self.path) as db:
            db.execute("""CREATE TABLE IF NOT EXISTS accounts(
              tenant TEXT NOT NULL, account TEXT NOT NULL, owner TEXT NOT NULL,
              currency TEXT NOT NULL, PRIMARY KEY(tenant, account))""")
            db.execute("""CREATE TABLE IF NOT EXISTS operations(
              tenant TEXT NOT NULL, request_id TEXT NOT NULL, account TEXT NOT NULL,
              actor TEXT NOT NULL, currency TEXT NOT NULL, amount INTEGER NOT NULL CHECK(amount > 0),
              provider_key TEXT NOT NULL UNIQUE, state TEXT NOT NULL CHECK(state IN
                ('reserved','sending','unknown','settled','released')),
              PRIMARY KEY(tenant, request_id), FOREIGN KEY(tenant, account)
                REFERENCES accounts(tenant, account))""")
            db.execute("""CREATE TABLE IF NOT EXISTS postings(
              entry_id INTEGER PRIMARY KEY, group_id TEXT NOT NULL, tenant TEXT NOT NULL,
              account TEXT NOT NULL, currency TEXT NOT NULL,
              bucket TEXT NOT NULL CHECK(bucket IN ('available','reserved','external','opening')),
              delta INTEGER NOT NULL CHECK(delta <> 0),
              UNIQUE(group_id, bucket), FOREIGN KEY(tenant, account)
                REFERENCES accounts(tenant, account))""")

    @staticmethod
    def _post(db, group, tenant, account, curr, debit, credit, qty, *, fail_after_first=False):
        amount(qty)
        if debit == credit:
            raise Denied("posting buckets must differ")
        db.execute("""INSERT INTO postings(group_id,tenant,account,currency,bucket,delta)
                      VALUES(?,?,?,?,?,?)""", (group, tenant, account, curr, debit, -qty))
        if fail_after_first:
            raise SimulatedCrash("synthetic interruption between postings")
        db.execute("""INSERT INTO postings(group_id,tenant,account,currency,bucket,delta)
                      VALUES(?,?,?,?,?,?)""", (group, tenant, account, curr, credit, qty))

    @staticmethod
    def _authorize(db, identity, account):
        if type(identity) is not Identity or identity.active is not True:
            raise Denied("access denied")
        identifier(identity.tenant)
        identifier(identity.actor)
        identifier(account)
        row = db.execute("SELECT * FROM accounts WHERE tenant=? AND account=? AND owner=?",
                         (identity.tenant, account, identity.actor)).fetchone()
        if row is None:
            raise Denied("access denied")
        return row

    @staticmethod
    def _balance(db, tenant, account, curr, bucket):
        return db.execute("""SELECT COALESCE(SUM(delta),0) FROM postings
           WHERE tenant=? AND account=? AND currency=? AND bucket=?""",
           (tenant, account, curr, bucket)).fetchone()[0]

    def provision_fixture(self, tenant, account, owner, curr, initial):
        """Trusted fixture setup, not public application registration."""
        for v in (tenant, account, owner):
            identifier(v)
        curr = currency(curr)
        qty = amount(initial)
        with tx(self.path) as db:
            db.execute("INSERT INTO accounts VALUES(?,?,?,?)", (tenant, account, owner, curr))
            self._post(db, "open-" + uuid4().hex, tenant, account, curr,
                       "opening", "available", qty)

    def request(self, identity, account, request_id, curr, qty, *, fail_before_save=False):
        """Server API boundary: authorize, validate, atomically reserve + enqueue."""
        identifier(request_id)
        curr = currency(curr)
        qty = amount(qty)
        with tx(self.path) as db:
            row = self._authorize(db, identity, account)
            if curr != row["currency"]:
                raise Denied("currency mismatch")
            op = db.execute("SELECT * FROM operations WHERE tenant=? AND request_id=?",
                            (identity.tenant, request_id)).fetchone()
            if op is not None:
                if (op["actor"], op["account"], op["currency"], op["amount"]) != (
                        identity.actor, account, curr, qty):
                    raise Denied("conflicting idempotency request")
                return op["state"]
            if self._balance(db, identity.tenant, account, curr, "available") < qty:
                raise Denied("insufficient available funds")
            key = uuid4().hex
            db.execute("INSERT INTO operations VALUES(?,?,?,?,?,?,?,?)",
                       (identity.tenant, request_id, account, identity.actor,
                        curr, qty, key, "reserved"))
            self._post(db, key + "-reserve", identity.tenant, account, curr,
                       "available", "reserved", qty)
            if fail_before_save:
                raise SimulatedCrash("synthetic interruption before request commit")
            return "reserved"

    def status(self, identity, account, request_id):
        identifier(request_id)
        with tx(self.path) as db:
            self._authorize(db, identity, account)
            row = db.execute("""SELECT state FROM operations
                WHERE tenant=? AND request_id=? AND account=? AND actor=?""",
                (identity.tenant, request_id, account, identity.actor)).fetchone()
            if row is None:
                raise Denied("access denied")
            return row["state"]

    def balances(self, identity, account):
        with tx(self.path) as db:
            row = self._authorize(db, identity, account)
            return {b: self._balance(db, identity.tenant, account, row["currency"], b)
                    for b in ("available", "reserved", "external")}

    @staticmethod
    def _get_op(db, tenant, request_id):
        identifier(tenant)
        identifier(request_id)
        row = db.execute("SELECT * FROM operations WHERE tenant=? AND request_id=?",
                         (tenant, request_id)).fetchone()
        if row is None:
            raise Denied("unknown operation")
        return row

    def dispatch_internal(self, tenant, request_id, *, outcome="accepted", timeout=False,
                          crash_before_result=False, fail_after_first_posting=False):
        """Authorized internal worker, not an endpoint taking client tenant IDs.

        Claim one durable reserved message. Once claimed, duplicates never
        blindly send an external operation again; a reconciliation step is needed.
        """
        if outcome not in ("accepted", "rejected"):
            raise Denied("invalid fixture outcome")
        with tx(self.path) as db:
            op = self._get_op(db, tenant, request_id)
            if op["state"] != "reserved":
                return op["state"]
            db.execute("UPDATE operations SET state='sending' WHERE tenant=? AND request_id=?",
                       (tenant, request_id))
            fact = ProviderFact(op["provider_key"], tenant, op["account"], op["currency"],
                                op["amount"], outcome)
        try:
            self.provider.submit(fact, timeout_after_accept=timeout)
        except TimeoutError:
            with tx(self.path) as db:
                db.execute("""UPDATE operations SET state='unknown'
                            WHERE tenant=? AND request_id=? AND state='sending'""",
                           (tenant, request_id))
                return self._get_op(db, tenant, request_id)["state"]
        if crash_before_result:
            raise SimulatedCrash("synthetic interruption after provider commit")
        return self.reconcile_internal(tenant, request_id, fail_after_first_posting=fail_after_first_posting)

    def reconcile_internal(self, tenant, request_id, *, fail_after_first_posting=False):
        """Trust only observation from configured fixture; do not accept client outcome."""
        with tx(self.path) as db:
            op = self._get_op(db, tenant, request_id)
            if op["state"] not in ("sending", "unknown"):
                return op["state"]
            key = op["provider_key"]
        observation = self.provider.observe(key)
        if observation is None:
            # No proof of rejection, acceptance or rollback; retain reservation.
            with tx(self.path) as db:
                db.execute("""UPDATE operations SET state='unknown'
                            WHERE tenant=? AND request_id=? AND state='sending'""",
                           (tenant, request_id))
                return self._get_op(db, tenant, request_id)["state"]
        with tx(self.path) as db:
            op = self._get_op(db, tenant, request_id)
            if op["state"] in ("settled", "released"):
                return op["state"]
            if op["state"] not in ("sending", "unknown"):
                raise Denied("invalid state transition")
            if (observation.provider_key, observation.tenant, observation.account,
                observation.currency, observation.amount) != (
                    op["provider_key"], tenant, op["account"], op["currency"], op["amount"]):
                raise Denied("provider observation does not bind to operation")
            state, bucket = (("settled", "external") if observation.outcome == "accepted"
                             else ("released", "available") if observation.outcome == "rejected"
                             else (None, None))
            if state is None:
                raise Denied("nonterminal observation")
            self._post(db, key + "-terminal", tenant, op["account"], op["currency"],
                       "reserved", bucket, op["amount"], fail_after_first=fail_after_first_posting)
            db.execute("UPDATE operations SET state=? WHERE tenant=? AND request_id=?",
                       (state, tenant, request_id))
            return state

    def audit_internal(self):
        """Local invariant checks; no assertion about production external reconciliation."""
        with tx(self.path) as db:
            bad_groups = db.execute("""SELECT group_id FROM postings GROUP BY group_id
                HAVING COUNT(*)<>2 OR SUM(delta)<>0 OR COUNT(DISTINCT tenant)<>1
                   OR COUNT(DISTINCT account)<>1 OR COUNT(DISTINCT currency)<>1""").fetchall()
            bad_balances = db.execute("""SELECT tenant,account,currency,bucket FROM postings
                WHERE bucket IN ('available','reserved','external')
                GROUP BY tenant,account,currency,bucket HAVING SUM(delta)<0""").fetchall()
            mismatches = 0
            expected_groups = set()
            # Every account must have exactly one valid, positive opening pair.
            for account in db.execute("SELECT tenant,account,currency FROM accounts"):
                context = tuple(account)
                opens = db.execute("""SELECT DISTINCT group_id FROM postings
                    WHERE tenant=? AND account=? AND currency=? AND bucket='opening'""", context).fetchall()
                if len(opens) != 1:
                    mismatches += 1
                for opening in opens:
                    group = opening[0]
                    entries = db.execute("SELECT bucket,delta,tenant,account,currency FROM postings WHERE group_id=?", (group,)).fetchall()
                    pair = sorted(tuple(x) for x in entries)
                    positive = next((x[1] for x in pair if x[0] == "available"), 0)
                    if positive <= 0 or pair != sorted([("opening", -positive, *context), ("available", positive, *context)]):
                        mismatches += 1
                    expected_groups.add(group)
            for op in db.execute("SELECT * FROM operations"):
                base = op["provider_key"]
                def pair(group):
                    rows = db.execute("""SELECT bucket,delta,tenant,account,currency
                       FROM postings WHERE group_id=?""", (group,)).fetchall()
                    return sorted(tuple(r) for r in rows)
                context = (op["tenant"], op["account"], op["currency"])
                qty = op["amount"]
                expected_groups.add(base + "-reserve")
                if op["state"] in ("settled","released"):
                    expected_groups.add(base + "-terminal")
                expected_reserve = sorted([("available", -qty, *context),
                                           ("reserved", qty, *context)])
                expected_terminal = []
                if op["state"] == "settled":
                    expected_terminal = sorted([("reserved", -qty, *context),
                                                ("external", qty, *context)])
                elif op["state"] == "released":
                    expected_terminal = sorted([("reserved", -qty, *context),
                                                ("available", qty, *context)])
                if pair(base + "-reserve") != expected_reserve or pair(base + "-terminal") != expected_terminal:
                    mismatches += 1
            actual_groups = {r[0] for r in db.execute("SELECT DISTINCT group_id FROM postings")}
            if expected_groups != actual_groups:
                mismatches += 1
            return {"balanced": not bad_groups, "nonnegative": not bad_balances,
                    "operation_consistent": mismatches == 0,
                    "posting_count": db.execute("SELECT COUNT(*) FROM postings").fetchone()[0]}
