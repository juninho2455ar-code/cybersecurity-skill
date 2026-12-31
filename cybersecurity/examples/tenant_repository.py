"""Synthetic read-only data access exercise: fixed SQL contracts and tenant scope.
Python stdlib SQLite, in-memory fixture; no real DB, credentials or network.
Verified subject/tenant values must come from a trusted identity adapter.
"""
from dataclasses import dataclass
import sqlite3

class InvalidQuery(ValueError): pass
class Denied(PermissionError): pass
class Unavailable(RuntimeError): pass

@dataclass(frozen=True)
class Context:
    subject: str
    tenant: str

ALLOWED_SORT = {
    "recent": "d.created DESC, d.id ASC",
    "title": "d.title COLLATE NOCASE ASC, d.id ASC",
}
ALLOWED_STATE = {"all", "open", "closed"}
ALLOWED_FIELDS = {"state", "sort", "limit", "offset"}
MAX_LIMIT = 50
MAX_OFFSET = 500

class TenantRepository:
    def __init__(self, conn: sqlite3.Connection):
        self._conn = conn

    def list_documents(self, ctx: Context, request: dict):
        """Public filters are values only; the context is never built from request."""
        if not isinstance(ctx, Context) or not all(type(x) is str and 0 < len(x) <= 100 for x in (ctx.subject, ctx.tenant)):
            raise Denied("access denied")
        if type(request) is not dict or not request.keys() <= ALLOWED_FIELDS:
            raise InvalidQuery("invalid query")
        sort = request.get("sort", "recent")
        state = request.get("state", "all")
        limit = request.get("limit", 20)
        offset = request.get("offset", 0)
        if type(sort) is not str or sort not in ALLOWED_SORT or type(state) is not str or state not in ALLOWED_STATE:
            raise InvalidQuery("invalid query")
        if type(limit) is not int or not 1 <= limit <= MAX_LIMIT or type(offset) is not int or not 0 <= offset <= MAX_OFFSET:
            raise InvalidQuery("invalid query")
        # One read snapshot: check current membership and filter before pagination.
        # Owner may read their rows; manager role in this explicit tenant may read all.
        # All user-provided values remain bound parameters. Only fixed sort fragments
        # above can select a query shape. No generic projection of internal fields.
        query = """
            SELECT m.role, d.id, d.title, d.state, d.created
            FROM membership m
            LEFT JOIN document d ON d.tenant=m.tenant
              AND (m.role='manager' OR d.owner=m.subject)
              AND (?='all' OR d.state=?)
            WHERE m.tenant=? AND m.subject=? AND m.role IN ('member','manager')
            ORDER BY """ + ALLOWED_SORT[sort] + """
            LIMIT ? OFFSET ?
        """
        # A separate current membership existence check in the same read transaction
        # distinguishes authorized empty page from absent membership.
        # Lab owns a fresh SQLite connection; nested transactions aren't supported.
        try:
            if self._conn.in_transaction:
                raise Unavailable("data unavailable")
            self._conn.execute("BEGIN")
            try:
                found = self._conn.execute(
                    "SELECT 1 FROM membership WHERE tenant=? AND subject=? AND role IN ('member','manager')",
                    (ctx.tenant, ctx.subject)).fetchone()
                if found is None:
                    raise Denied("access denied")
                rows = self._conn.execute(query, (state,state,ctx.tenant,ctx.subject,limit,offset)).fetchall()
                result = [{"id":r[1],"title":r[2],"state":r[3],"created":r[4]} for r in rows if r[1] is not None]
                self._conn.commit()
                return result
            except BaseException:
                self._conn.rollback()
                raise
        except sqlite3.Error:
            raise Unavailable("data unavailable") from None

def fixture():
    c=sqlite3.connect(":memory:")
    c.executescript("""
      CREATE TABLE membership(tenant TEXT NOT NULL, subject TEXT NOT NULL,
          role TEXT NOT NULL, PRIMARY KEY(tenant,subject));
      CREATE TABLE document(tenant TEXT NOT NULL,id TEXT NOT NULL,owner TEXT NOT NULL,
          title TEXT NOT NULL,state TEXT NOT NULL,created INTEGER NOT NULL,note TEXT NOT NULL,
          PRIMARY KEY(tenant,id));
    """)
    c.executemany("INSERT INTO membership VALUES (?,?,?)",
        [("A","u","member"),("A","v","manager"),("B","u","member")])
    c.executemany("INSERT INTO document VALUES (?,?,?,?,?,?,?)", [
        ("A","1","u","D'Ávila","open",1,"private demo"),
        ("A","2","u","Alpha","closed",2,"private demo"),
        ("A","3","v","Beta","open",3,"private demo"),
        ("B","1","u","Other tenant","open",4,"private demo")])
    c.commit()
    return c
