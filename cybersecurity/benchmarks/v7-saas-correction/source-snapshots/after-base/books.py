"""Offline synthetic bookkeeping domain adapter."""
from __future__ import annotations

import csv
import hashlib
import io
import os
import stat
import sqlite3
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from threading import RLock


class Denied(Exception):
    pass


class Missing(Exception):
    pass


class Conflict(Exception):
    pass


@dataclass(frozen=True)
class Actor:
    tenant: str
    member: str


SCHEMA = """
CREATE TABLE member (
    tenant TEXT NOT NULL, name TEXT NOT NULL,
    role TEXT NOT NULL CHECK(role IN ('admin','finance','viewer')),
    active INTEGER NOT NULL CHECK(active IN (0,1)),
    PRIMARY KEY(tenant,name)
);
CREATE TABLE invoice (
    tenant TEXT NOT NULL, number INTEGER NOT NULL, memo TEXT NOT NULL,
    credits INTEGER NOT NULL CHECK(credits > 0),
    PRIMARY KEY(tenant,number)
);
CREATE TABLE entry (
    transfer TEXT NOT NULL, line INTEGER NOT NULL,
    tenant TEXT NOT NULL, account TEXT NOT NULL,
    delta INTEGER NOT NULL,
    PRIMARY KEY(transfer,line)
);
CREATE TABLE payout (
    tenant TEXT NOT NULL, request_key TEXT NOT NULL, credits INTEGER NOT NULL,
    provider_ref TEXT NOT NULL, status TEXT NOT NULL CHECK(status IN ('pending','settled','failed')),
    PRIMARY KEY(tenant,request_key), UNIQUE(tenant,provider_ref)
);
CREATE TABLE job (
    id INTEGER PRIMARY KEY AUTOINCREMENT, tenant TEXT NOT NULL,
    member TEXT NOT NULL, status TEXT NOT NULL,
    artifact TEXT, error TEXT,
    FOREIGN KEY(tenant,member) REFERENCES member(tenant,name)
);
CREATE TABLE artifact (
    id TEXT PRIMARY KEY, tenant TEXT NOT NULL,
    member TEXT NOT NULL, filename TEXT NOT NULL UNIQUE,
    digest TEXT NOT NULL,
    FOREIGN KEY(tenant,member) REFERENCES member(tenant,name)
);
"""


class Books:
    def __init__(self, database: Path, private_root: Path):
        self.database = database
        self.private_root = private_root.resolve()
        self.private_root.mkdir(mode=0o700, parents=True, exist_ok=True)
        self.cache: dict[tuple[str, int], dict] = {}
        self.cache_lock = RLock()
        with self.db() as conn:
            conn.executescript(SCHEMA.replace("CREATE TABLE ", "CREATE TABLE IF NOT EXISTS "))

    @contextmanager
    def db(self, write=False):
        conn = sqlite3.connect(self.database, timeout=5, isolation_level=None)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        try:
            conn.execute("BEGIN IMMEDIATE" if write else "BEGIN")
            yield conn
            conn.commit()
        except BaseException:
            conn.rollback()
            raise
        finally:
            conn.close()

    @staticmethod
    def _role(conn, actor):
        row = conn.execute(
            "SELECT role FROM member WHERE tenant=? AND name=? AND active=1",
            (actor.tenant, actor.member),
        ).fetchone()
        if row is None:
            raise Denied("membership unavailable")
        return row["role"]

    @classmethod
    def _finance(cls, conn, actor):
        if cls._role(conn, actor) not in {"finance", "admin"}:
            raise Denied("finance membership required")

    def seed(self):
        with self.db(write=True) as conn:
            for tenant, opening, memo in (("north", 1200, "Paper goods"), ("south", 700, "Glass goods")):
                conn.executemany(
                    "INSERT INTO member VALUES (?,?,?,1)",
                    [(tenant, "owner", "admin"), (tenant, "jules", "finance"),
                     (tenant, "sam", "finance"), (tenant, "reader", "viewer")],
                )
                conn.executemany(
                    "INSERT INTO invoice VALUES (?,?,?,?)",
                    [(tenant, 1, memo, opening // 10), (tenant, 2, memo + " shipment", opening // 5)],
                )
                self._transfer(conn, f"opening:{tenant}", tenant, "source", "main", opening)

    @staticmethod
    def _transfer(conn, transfer, tenant, source, destination, credits):
        conn.executemany(
            "INSERT INTO entry VALUES (?,?,?,?,?)",
            [(transfer, 1, tenant, source, -credits),
             (transfer, 2, tenant, destination, credits)],
        )

    def change_member(self, actor, member, role, active=True):
        if role not in {"admin", "finance", "viewer"}:
            raise ValueError("invalid role")
        with self.db(write=True) as conn:
            if self._role(conn, actor) != "admin":
                raise Denied("admin membership required")
            changed = conn.execute(
                "UPDATE member SET role=?,active=? WHERE tenant=? AND name=?",
                (role, int(active), actor.tenant, member),
            )
            if changed.rowcount != 1:
                raise Missing("member unavailable")

    def invoice(self, actor, number):
        with self.db() as conn:
            self._role(conn, actor)
            key = (actor.tenant, number)
            with self.cache_lock:
                cached = self.cache.get(key)
                if cached is not None:
                    return dict(cached)
            row = conn.execute(
                "SELECT number,memo,credits FROM invoice WHERE tenant=? AND number=?",
                (actor.tenant, number),
            ).fetchone()
            if row is None:
                raise Missing("invoice unavailable")
            result = dict(row)
            with self.cache_lock:
                self.cache[key] = result.copy()
            return result

    def invoices(self, actor):
        with self.db() as conn:
            self._role(conn, actor)
            return [dict(row) for row in conn.execute(
                "SELECT number,memo,credits FROM invoice WHERE tenant=? ORDER BY number",
                (actor.tenant,),
            )]

    @staticmethod
    def _posted(conn, tenant):
        return conn.execute(
            "SELECT COALESCE(SUM(delta),0) FROM entry WHERE tenant=? AND account='main'",
            (tenant,),
        ).fetchone()[0]

    @staticmethod
    def _reserved(conn, tenant):
        return conn.execute(
            "SELECT COALESCE(SUM(credits),0) FROM payout WHERE tenant=? AND status='pending'",
            (tenant,),
        ).fetchone()[0]

    def balance(self, actor):
        with self.db() as conn:
            self._finance(conn, actor)
            posted = self._posted(conn, actor.tenant)
            reserved = self._reserved(conn, actor.tenant)
            return {"posted": posted, "reserved": reserved, "available": posted - reserved}

    def overview(self, actor):
        with self.db() as conn:
            self._finance(conn, actor)
            invoice_total = conn.execute(
                "SELECT COALESCE(SUM(credits),0) FROM invoice WHERE tenant=?",
                (actor.tenant,),
            ).fetchone()[0]
            pending_count = conn.execute(
                "SELECT COUNT(*) FROM payout WHERE tenant=? AND status='pending'",
                (actor.tenant,)
            ).fetchone()[0]
            return {"invoice_credits": invoice_total, "pending_payouts": pending_count}

    def request_payout(self, actor, request_key, credits):
        if type(credits) is not int or credits <= 0:
            raise ValueError("positive integer credits required")
        if not isinstance(request_key, str) or not (1 <= len(request_key) <= 80):
            raise ValueError("invalid request key")
        with self.db(write=True) as conn:
            self._finance(conn, actor)
            old = conn.execute(
                "SELECT credits,provider_ref,status FROM payout WHERE tenant=? AND request_key=?",
                (actor.tenant, request_key),
            ).fetchone()
            if old:
                if old["credits"] != credits:
                    raise Conflict("payout key already used with different credits")
                return dict(old)
            if credits > self._posted(conn, actor.tenant) - self._reserved(conn, actor.tenant):
                raise Conflict("insufficient available credits")
            count = conn.execute("SELECT COUNT(*) FROM payout WHERE tenant=?", (actor.tenant,)).fetchone()[0]
            ref = f"batch-{count + 1:04d}"
            conn.execute(
                "INSERT INTO payout VALUES (?,?,?,?,'pending')",
                (actor.tenant, request_key, credits, ref),
            )
            return {"credits": credits, "provider_ref": ref, "status": "pending"}

    def provider_notice(self, tenant, provider_ref, outcome):
        """Receive a trusted, entirely fictional provider notice from the harness."""
        if outcome not in {"settled", "failed"}:
            raise ValueError("invalid outcome")
        with self.db(write=True) as conn:
            row = conn.execute(
                "SELECT tenant,request_key,credits,status FROM payout WHERE tenant=? AND provider_ref=?",
                (tenant, provider_ref),
            ).fetchone()
            if row is None:
                raise Missing("payout unavailable")
            if row["status"] != "pending":
                if row["status"] != outcome:
                    raise Conflict("conflicting terminal notice")
                return rowsafe(row)
            if outcome == "settled":
                self._transfer(
                    conn, f"payout:{row['tenant']}:{row['request_key']}",
                    row["tenant"], "main", "clearing", row["credits"],
                )
            conn.execute(
                "UPDATE payout SET status=? WHERE tenant=? AND request_key=?",
                (outcome, row["tenant"], row["request_key"]),
            )
            return {"status": outcome, "credits": row["credits"]}

    def request_export(self, actor):
        with self.db(write=True) as conn:
            self._finance(conn, actor)
            return conn.execute(
                "INSERT INTO job(tenant,member,status) VALUES (?,?,'queued')",
                (actor.tenant, actor.member),
            ).lastrowid

    def export_status(self, actor, job_id):
        with self.db() as conn:
            self._finance(conn, actor)
            row = conn.execute(
                "SELECT id,status,artifact,error FROM job WHERE tenant=? AND member=? AND id=?",
                (actor.tenant, actor.member, job_id),
            ).fetchone()
            if row is None:
                raise Missing("export unavailable")
            return dict(row)

    @staticmethod
    def _artifact_name(job):
        return hashlib.sha256(f"training:{job['tenant']}:{job['id']}".encode()).hexdigest()[:24]

    @contextmanager
    def _artifact_directory(self):
        # Operate relative to a verified directory descriptor. Neither the
        # destination nor a staging filename is followed as a symlink.
        directory = os.open(self.private_root, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        try:
            yield directory
        finally:
            os.close(directory)

    @staticmethod
    def _regular_or_missing(directory, filename):
        try:
            info = os.stat(filename, dir_fd=directory, follow_symlinks=False)
        except FileNotFoundError:
            return False
        if not stat.S_ISREG(info.st_mode):
            raise OSError("unexpected artifact destination")
        return True

    def _write_artifact(self, filename, content):
        # An interrupted job may leave its own deterministic staging or final
        # file without metadata. A queued job is serialized by the DB writer
        # lock and can safely replace such regular files. Never follow links.
        staging = "." + filename + ".tmp"
        with self._artifact_directory() as directory:
            self._regular_or_missing(directory, filename)
            if self._regular_or_missing(directory, staging):
                os.unlink(staging, dir_fd=directory)
            fd = os.open(staging, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW,
                         0o600, dir_fd=directory)
            with os.fdopen(fd, "wb") as output:
                output.write(content)
                output.flush()
                os.fsync(output.fileno())
            # Atomic rename does not follow the destination, even if a link
            # appears after the type check.
            self._regular_or_missing(directory, filename)
            os.replace(staging, filename, src_dir_fd=directory, dst_dir_fd=directory)
            os.fsync(directory)

    def _discard_unpublished(self, filename):
        # Best effort only. This is called under the DB writer lock for a
        # queued job, never for an already committed artifact. A filesystem
        # failure must not prevent the queue from recording a terminal state.
        try:
            with self._artifact_directory() as directory:
                for name in ("." + filename + ".tmp", filename):
                    try:
                        if self._regular_or_missing(directory, name):
                            os.unlink(name, dir_fd=directory)
                    except OSError:
                        pass
        except OSError:
            pass

    def process_next(self):
        job_id = None
        filename = None
        try:
            with self.db(write=True) as conn:
                job = conn.execute("SELECT * FROM job WHERE status='queued' ORDER BY id LIMIT 1").fetchone()
                if job is None:
                    return None
                job_id = job["id"]
                artifact_id = self._artifact_name(job)
                filename = artifact_id + ".csv"
                actor = Actor(job["tenant"], job["member"])
                try:
                    self._finance(conn, actor)
                except Denied:
                    self._discard_unpublished(filename)
                    conn.execute("UPDATE job SET status='failed',error='membership unavailable' WHERE id=?", (job_id,))
                    return job_id
                rows = conn.execute(
                    "SELECT number,memo,credits FROM invoice WHERE tenant=? ORDER BY number",
                    (job["tenant"],),
                ).fetchall()
                stream = io.StringIO(newline="")
                writer = csv.writer(stream)
                writer.writerow(["number", "memo", "credits"])
                writer.writerows([tuple(row) for row in rows])
                content = stream.getvalue().encode()
                self._write_artifact(filename, content)
                conn.execute(
                    "INSERT INTO artifact VALUES (?,?,?,?,?)",
                    (artifact_id, job["tenant"], job["member"], filename, hashlib.sha256(content).hexdigest()),
                )
                conn.execute(
                    "UPDATE job SET status='done',artifact=? WHERE id=?",
                    (artifact_id, job_id),
                )
                return job_id
        except Exception:
            if job_id is None:
                raise
            # The first transaction rolls back on write or commit failure.
            # Reacquire the writer lock and check that no other worker has
            # completed the job before removing unreferenced output.
            with self.db(write=True) as conn:
                current = conn.execute("SELECT status FROM job WHERE id=?", (job_id,)).fetchone()
                if current is not None and current["status"] == "queued":
                    self._discard_unpublished(filename)
                    conn.execute(
                        "UPDATE job SET status='failed',artifact=NULL,error='artifact generation failed' WHERE id=?",
                        (job_id,),
                    )
            return job_id

    def read_artifact(self, actor, artifact_id):
        with self.db() as conn:
            self._finance(conn, actor)
            row = conn.execute(
                "SELECT filename,digest FROM artifact WHERE tenant=? AND member=? AND id=?",
                (actor.tenant, actor.member, artifact_id),
            ).fetchone()
            if row is None:
                raise Missing("artifact unavailable")
            path = (self.private_root / row["filename"]).resolve()
            if path.parent != self.private_root:
                raise Missing("artifact unavailable")
            content = path.read_bytes()
            if hashlib.sha256(content).hexdigest() != row["digest"]:
                raise Conflict("artifact integrity mismatch")
            return content

    def transfers(self, actor):
        with self.db() as conn:
            self._finance(conn, actor)
            return [dict(row) for row in conn.execute(
                "SELECT transfer,SUM(delta) AS net,COUNT(*) AS lines FROM entry "
                "WHERE tenant=? GROUP BY transfer ORDER BY transfer",
                (actor.tenant,),
            )]


def rowsafe(row):
    return {"status": row["status"], "credits": row["credits"]}
