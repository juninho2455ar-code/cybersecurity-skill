"""Synthetic durable restriction/approval state. No real identity, route, network or incident.
Operate only on a database created by this lab. Context and verified signals are fixtures.
"""
from contextlib import contextmanager, closing
from pathlib import Path
import re, sqlite3
from dataclasses import dataclass

NAME=re.compile(r"[A-Za-z0-9_-]{1,40}\Z")
SCOPES={"admin","financial","sensitive_read"}
class Rejected(Exception): pass

def label(x):
    if not isinstance(x,str) or not NAME.fullmatch(x):raise Rejected("invalid lab reference")
    return x

@dataclass(frozen=True)
class Operator:
    tenant:str
    subject:str
    current:bool
    recovery_role:bool
    recent_factor:bool

class Store:
    def __init__(self,path):
        self.path=Path(path)
        if not self.path.is_file() or self.path.is_symlink():raise Rejected("lab db absent or invalid")
        self.path=self.path.resolve()

    def connection(self, *, isolation_level=""):
        # mode=rw: a disappeared fixture database must not be silently recreated.
        if not self.path.is_file() or self.path.is_symlink():raise Rejected("lab db absent or invalid")
        return sqlite3.connect(self.path.as_uri()+"?mode=rw",uri=True,timeout=2,isolation_level=isolation_level)

    @classmethod
    def initialize(cls,path):
        p=Path(path)
        # exclusive creation: don't overwrite a database
        with p.open("xb"):pass
        try:
            with closing(sqlite3.connect(p)) as c:
                c.executescript("""
                CREATE TABLE sequence(id INTEGER PRIMARY KEY CHECK(id=1), value INTEGER NOT NULL);
                INSERT INTO sequence VALUES(1,0);
                CREATE TABLE holds(tenant TEXT NOT NULL, scope TEXT NOT NULL,
                  generation INTEGER NOT NULL, active INTEGER NOT NULL CHECK(active IN(0,1)),
                  PRIMARY KEY(tenant,scope));
                CREATE TABLE approvals(tenant TEXT NOT NULL,scope TEXT NOT NULL,
                  generation INTEGER NOT NULL,subject TEXT NOT NULL,
                  PRIMARY KEY(tenant,scope,generation,subject));
                CREATE TABLE audit(id INTEGER PRIMARY KEY, tenant TEXT NOT NULL,scope TEXT NOT NULL,
                  generation INTEGER NOT NULL,action TEXT NOT NULL,actor TEXT);
                """)
        except BaseException:
            p.unlink(missing_ok=True);raise
        return cls(p)

    @contextmanager
    def tx(self):
        c=self.connection(isolation_level=None)
        try:
            c.execute("BEGIN IMMEDIATE")
            yield c
            c.execute("COMMIT")
        except BaseException:
            if c.in_transaction:c.execute("ROLLBACK")
            raise
        finally:c.close()

    @staticmethod
    def key(tenant,scope):
        label(tenant)
        if not isinstance(scope,str) or scope not in SCOPES:raise Rejected("invalid scope")
        return tenant,scope

    @staticmethod
    def operator(o,tenant):
        return (isinstance(o,Operator) and o.tenant==tenant and isinstance(o.subject,str)
                and NAME.fullmatch(o.subject) is not None and o.current is True
                and o.recovery_role is True and o.recent_factor is True)

    @staticmethod
    def event(c,tenant,scope,generation,action,actor=None):
        c.execute("INSERT INTO audit(tenant,scope,generation,action,actor) VALUES(?,?,?,?,?)",(tenant,scope,generation,action,actor))

    def hold(self,tenant,scope,*,trusted_signal):
        key=self.key(tenant,scope)
        if trusted_signal is not True:raise Rejected("signal not verified in fixture")
        with self.tx() as c:
            row=c.execute("SELECT generation,active FROM holds WHERE tenant=? AND scope=?",key).fetchone()
            if row and row[1]:return row[0]
            c.execute("UPDATE sequence SET value=value+1 WHERE id=1")
            gen=c.execute("SELECT value FROM sequence WHERE id=1").fetchone()[0]
            c.execute("""INSERT INTO holds VALUES(?,?,?,1)
                ON CONFLICT(tenant,scope) DO UPDATE SET generation=excluded.generation,active=1""",(*key,gen))
            self.event(c,*key,gen,"hold")
            return gen

    def is_held(self,tenant,scope):
        key=self.key(tenant,scope)
        with closing(self.connection()) as c:
            row=c.execute("SELECT active FROM holds WHERE tenant=? AND scope=?",key).fetchone()
        return bool(row and row[0])

    def approve(self,tenant,scope,generation,operator):
        key=self.key(tenant,scope)
        if type(generation) is not int or not self.operator(operator,tenant):raise Rejected("not authorized")
        with self.tx() as c:
            row=c.execute("SELECT generation,active FROM holds WHERE tenant=? AND scope=?",key).fetchone()
            if row!=(generation,1):raise Rejected("hold not current")
            cur=c.execute("INSERT OR IGNORE INTO approvals VALUES(?,?,?,?)",(*key,generation,operator.subject))
            if cur.rowcount:self.event(c,*key,generation,"approve",operator.subject)
            return bool(cur.rowcount)

    def release(self,tenant,scope,generation,operators):
        key=self.key(tenant,scope)
        if type(generation) is not int or not isinstance(operators,(tuple,list)) or len(operators)>20:
            raise Rejected("invalid approval context")
        subjects=set();valid=set()
        for o in operators:
            if not isinstance(o,Operator) or o.tenant!=tenant:
                raise Rejected("invalid approval context")
            label(o.subject)
            if o.subject in subjects:raise Rejected("ambiguous approval context")
            subjects.add(o.subject)
            if self.operator(o,tenant):valid.add(o.subject)
        with self.tx() as c:
            row=c.execute("SELECT generation,active FROM holds WHERE tenant=? AND scope=?",key).fetchone()
            if row!=(generation,1):raise Rejected("hold not current")
            approved={v[0] for v in c.execute("SELECT subject FROM approvals WHERE tenant=? AND scope=? AND generation=?",(*key,generation))}
            if len(approved & valid)<2:raise Rejected("two current distinct approvals required")
            c.execute("UPDATE holds SET active=0 WHERE tenant=? AND scope=? AND generation=?",(*key,generation))
            self.event(c,*key,generation,"release")
            return True

    def counts(self):
        with closing(self.connection()) as c:
            return tuple(c.execute("SELECT COUNT(*) FROM "+name).fetchone()[0] for name in ("holds","approvals","audit"))
