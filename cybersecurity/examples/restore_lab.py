#!/usr/bin/env python3
"""Exercício de recuperação e retenção sintético. Python 3.10+, stdlib.

Não recebe caminhos/dados externos, não usa rede e não altera projetos.
Todo arquivo criado fica no diretório temporário privado do exercício.
"""
from __future__ import annotations

from contextlib import closing
from dataclasses import dataclass
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import sqlite3
import stat
import sys
import tempfile
import time

MAX_DB = 2 * 1024 * 1024
MAX_MANIFEST = 8 * 1024
SCHEMA_VERSION = 1
SCHEMA = """
PRAGMA user_version=1;
CREATE TABLE accounts (
    id INTEGER PRIMARY KEY CHECK (id > 0),
    label TEXT NOT NULL CHECK (length(label) BETWEEN 1 AND 40)
);
CREATE TABLE records (
    id INTEGER PRIMARY KEY CHECK (id > 0),
    account_id INTEGER NOT NULL REFERENCES accounts(id),
    payload TEXT NOT NULL CHECK (length(payload) BETWEEN 1 AND 80),
    keep_until_day INTEGER NOT NULL CHECK (keep_until_day >= 0),
    hold INTEGER NOT NULL CHECK (hold IN (0,1))
);
CREATE TABLE checkpoint (
    id INTEGER PRIMARY KEY CHECK (id=1),
    last_insert_seq INTEGER NOT NULL CHECK (last_insert_seq >= 0)
);
"""
MANIFEST_KEYS = {
    "schema", "captured_at", "size", "sha256", "schema_sha256",
    "logical_sha256", "record_count", "last_insert_seq",
}


class LabError(Exception):
    """Falha de validação; mensagem fixa, sem conteúdo de banco/arquivo."""


@dataclass(frozen=True)
class RetentionState:
    """Decisão sintética atual obtida fora do backup antigo.

    Dias são inteiros fictícios. IDs não identificam pessoas reais.
    O modelo só adiciona legal holds; remoção exige política fora do lab.
    """
    day: int
    erased_ids: frozenset[int] = frozenset()
    hold_ids: frozenset[int] = frozenset()

    def validate(self):
        if type(self.day) is not int or self.day < 0:
            raise LabError("retention_state_invalid")
        for values in (self.erased_ids, self.hold_ids):
            if type(values) is not frozenset:
                raise LabError("retention_state_invalid")
            if any(type(x) is not int or x <= 0 or x > 2**63 - 1 for x in values):
                raise LabError("retention_state_invalid")
        if self.erased_ids & self.hold_ids:
            raise LabError("retention_conflict")


def _digest(value):
    data = json.dumps(value, ensure_ascii=True, separators=(",", ":")).encode()
    return hashlib.sha256(data).hexdigest()


def _read_regular(path: Path, limit: int):
    # Path sempre criado pelo lab em diretório privado, não fornecido pelo usuário.
    try:
        st = path.lstat()
        if not stat.S_ISREG(st.st_mode) or st.st_size > limit or st.st_size <= 0:
            raise LabError("file_invalid")
        flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
        flags |= getattr(os, "O_BINARY", 0)
        fd = os.open(path, flags)
        with os.fdopen(fd, "rb") as f:
            actual = os.fstat(f.fileno())
            if (not stat.S_ISREG(actual.st_mode)
                    or (st.st_dev, st.st_ino) != (actual.st_dev, actual.st_ino)
                    or actual.st_size > limit):
                raise LabError("file_invalid")
            data = f.read(limit + 1)
        if len(data) != actual.st_size or len(data) > limit or not data:
            raise LabError("file_invalid")
        return data
    except OSError:
        raise LabError("file_missing_or_unreadable") from None


def _file_digest(path: Path):
    data = _read_regular(path, MAX_DB)
    return len(data), hashlib.sha256(data).hexdigest()


def _exclusive_file(path: Path):
    try:
        fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        os.close(fd)
    except OSError:
        raise LabError("destination_unavailable") from None


def _connect(path: Path, readonly=False):
    mode = "ro" if readonly else "rw"
    db = sqlite3.connect(f"{path.as_uri()}?mode={mode}", uri=True, timeout=1.0)
    try:
        db.execute("PRAGMA foreign_keys=ON")
        db.execute("PRAGMA trusted_schema=OFF")
        if readonly:
            db.execute("PRAGMA query_only=ON")
        return db
    except Exception:
        db.close()
        raise


def _schema_digest(conn):
    rows = conn.execute(
        """SELECT type,name,tbl_name,sql FROM sqlite_schema
           WHERE substr(name,1,7) <> 'sqlite_' ORDER BY type,name"""
    ).fetchall()
    return _digest(rows)


def _expected_schema():
    with closing(sqlite3.connect(":memory:")) as conn:
        conn.executescript(SCHEMA)
        return _schema_digest(conn)


def _snapshot(conn):
    """Identidade lógica da cópia e invariantes do modelo, sem retornar conteúdo."""
    if conn.execute("PRAGMA user_version").fetchone()[0] != SCHEMA_VERSION:
        raise LabError("schema_version_mismatch")
    schema_hash = _schema_digest(conn)
    if schema_hash != _expected_schema():
        raise LabError("schema_mismatch")
    if conn.execute("PRAGMA integrity_check").fetchall() != [("ok",)]:
        raise LabError("integrity_mismatch")
    if conn.execute("PRAGMA foreign_key_check").fetchone() is not None:
        raise LabError("foreign_key_invalid")
    accounts = conn.execute("SELECT id,label FROM accounts ORDER BY id").fetchall()
    records = conn.execute(
        "SELECT id,account_id,payload,keep_until_day,hold FROM records ORDER BY id"
    ).fetchall()
    state = conn.execute("SELECT id,last_insert_seq FROM checkpoint").fetchall()
    if (len(state) != 1 or state[0][0] != 1 or type(state[0][1]) is not int
            or state[0][1] < len(records)
            or any(type(r[0]) is not int or not 0 < r[0] <= state[0][1] for r in records)):
        raise LabError("checkpoint_invalid")
    if any(type(a[0]) is not int or a[0] <= 0 or type(a[1]) is not str
           or not 1 <= len(a[1]) <= 40 for a in accounts):
        raise LabError("record_type_invalid")
    if any(type(r[1]) is not int or r[1] <= 0 or type(r[2]) is not str
           or not 1 <= len(r[2]) <= 80 or type(r[3]) is not int or r[3] < 0
           or type(r[4]) is not int or r[4] not in (0, 1) for r in records):
        # SQLite possui afinidade de tipos; constraints não substituem invariantes.
        raise LabError("record_type_invalid")
    return {
        "schema_sha256": schema_hash,
        "logical_sha256": _digest([accounts, records, state]),
        "record_count": len(records),
        "last_insert_seq": state[0][1],
    }


def _copy_database(source: Path, target: Path):
    """Copia consistente via API oficial, dentro de uma janela limitada no lab."""
    deadline = time.perf_counter() + 3.0

    def progress(_status, _remaining, _total):
        if time.perf_counter() > deadline:
            raise LabError("backup_time_limit")

    with closing(_connect(source, readonly=True)) as src, closing(_connect(target)) as dst:
        src.backup(dst, pages=32, progress=progress, sleep=0.025)


def _reject_duplicates(pairs):
    result = {}
    for key, val in pairs:
        if key in result:
            raise LabError("manifest_invalid")
        result[key] = val
    return result


def _parse_manifest(raw):
    try:
        obj = json.loads(raw.decode("utf-8"), object_pairs_hook=_reject_duplicates)
        if type(obj) is not dict or set(obj) != MANIFEST_KEYS:
            raise LabError("manifest_invalid")
        for field in ("schema", "size", "record_count", "last_insert_seq"):
            if type(obj[field]) is not int:
                raise LabError("manifest_invalid")
        if (obj["schema"] != 1 or not 0 < obj["size"] <= MAX_DB
                or not 0 <= obj["record_count"] <= obj["last_insert_seq"] <= 2**63 - 1):
            raise LabError("manifest_invalid")
        for field in ("sha256", "logical_sha256", "schema_sha256"):
            if type(obj[field]) is not str or not re.fullmatch(r"[0-9a-f]{64}", obj[field]):
                raise LabError("manifest_invalid")
        if type(obj["captured_at"]) is not str:
            raise LabError("manifest_invalid")
        timestamp = datetime.fromisoformat(obj["captured_at"])
        if timestamp.tzinfo is None or timestamp.utcoffset() != timezone.utc.utcoffset(None):
            raise LabError("manifest_invalid")
        return obj
    except (ValueError, TypeError, UnicodeError, RecursionError, OverflowError):
        raise LabError("manifest_invalid") from None


def _apply_current_retention(conn, current: RetentionState):
    current.validate()
    before_accounts = conn.execute("SELECT id,label FROM accounts ORDER BY id").fetchall()
    before = conn.execute(
        "SELECT id,account_id,payload,keep_until_day,hold FROM records ORDER BY id"
    ).fetchall()
    previous_state = conn.execute("SELECT id,last_insert_seq FROM checkpoint").fetchall()
    records = {row[0]: row for row in before}
    if current.hold_ids - records.keys():
        raise LabError("required_hold_not_in_snapshot")
    all_holds = {row[0] for row in records.values() if row[4]} | current.hold_ids
    if all_holds & current.erased_ids:
        raise LabError("retention_conflict")
    removed = {
        rid for rid, row in records.items()
        if rid in current.erased_ids
        or (row[3] <= current.day and rid not in all_holds)
    }
    expected = [
        (row[0], row[1], row[2], row[3], int(row[0] in all_holds))
        for row in before if row[0] not in removed
    ]

    # Apenas cópia restaurada, jamais o banco-fonte durante a recuperação.
    with conn:
        conn.executemany("UPDATE records SET hold=1 WHERE id=?", ((x,) for x in current.hold_ids))
        conn.executemany("DELETE FROM records WHERE id=?", ((x,) for x in sorted(removed)))
        after = conn.execute(
            "SELECT id,account_id,payload,keep_until_day,hold FROM records ORDER BY id"
        ).fetchall()
        if (after != expected
                or before_accounts != conn.execute(
                    "SELECT id,label FROM accounts ORDER BY id"
                ).fetchall()
                or previous_state != conn.execute(
                    "SELECT id,last_insert_seq FROM checkpoint"
                ).fetchall()):
            raise LabError("retention_invariant_invalid")
        _snapshot(conn)
    return len(removed), len(all_holds)


class RestoreLab:
    def __enter__(self):
        self._tmp = tempfile.TemporaryDirectory(prefix="cybersecurity-restore-")
        self.root = Path(self._tmp.name).resolve()
        self.source = self.root / "source.sqlite3"
        self.backup = self.root / "backup.sqlite3"
        self.manifest = self.root / "manifest.json"
        self.stage = self.root / "restored.sqlite3"
        try:
            _exclusive_file(self.source)
            with closing(_connect(self.source)) as conn:
                conn.executescript(SCHEMA)
                with conn:
                    conn.executemany("INSERT INTO accounts VALUES (?,?)",
                                     [(1, "Conta fictícia A"), (2, "Conta fictícia B")])
                    conn.executemany("INSERT INTO records VALUES (?,?,?,?,?)", [
                        (1, 1, "synthetic-expired", 10, 0),
                        (2, 1, "synthetic-hold", 10, 1),
                        (3, 2, "synthetic-fresh", 100, 0),
                        (4, 2, "synthetic-erasure", 100, 0),
                    ])
                    conn.execute("INSERT INTO checkpoint VALUES (1,4)")
        except Exception:
            self._tmp.cleanup()
            raise
        return self

    def __exit__(self, *_):
        self._tmp.cleanup()

    def create_backup(self):
        # Não sobrescrever backups existentes. O manifesto só aparece após validação.
        if self.manifest.exists() or self.manifest.is_symlink():
            raise LabError("destination_unavailable")
        _exclusive_file(self.backup)
        manifest_created = False
        try:
            _copy_database(self.source, self.backup)
            captured_at = datetime.now(timezone.utc)
            with closing(_connect(self.backup, readonly=True)) as conn:
                snapshot = _snapshot(conn)
            size, digest = _file_digest(self.backup)
            manifest = dict(schema=1, captured_at=captured_at.isoformat(),
                            size=size, sha256=digest, **snapshot)
            _exclusive_file(self.manifest)
            manifest_created = True
            self.manifest.write_text(json.dumps(manifest), encoding="utf-8")
            return manifest
        except Exception as exc:
            self.backup.unlink(missing_ok=True)
            if manifest_created:
                self.manifest.unlink(missing_ok=True)
            if isinstance(exc, LabError):
                raise
            raise LabError("backup_failed") from None

    def simulate_post_backup(self):
        """Mudança exclusivamente sintética para revelar a janela perdida."""
        with closing(_connect(self.source)) as conn, conn:
            current = conn.execute("SELECT last_insert_seq FROM checkpoint WHERE id=1").fetchone()[0]
            if current != 4:
                raise LabError("exercise_already_advanced")
            conn.execute("INSERT INTO records VALUES (5,2,'synthetic-later',100,0)")
            conn.execute("UPDATE checkpoint SET last_insert_seq=5 WHERE id=1")
        return datetime.now(timezone.utc), 5

    def restore(self, current: RetentionState, incident_at: datetime, incident_seq: int):
        """Restaura estágio separado. Não lê nem depende do banco-fonte."""
        started = time.perf_counter()
        current.validate()
        manifest = _parse_manifest(_read_regular(self.manifest, MAX_MANIFEST))
        captured = datetime.fromisoformat(manifest["captured_at"])
        if (not isinstance(incident_at, datetime) or incident_at.tzinfo is None
                or incident_at.utcoffset() is None or incident_at < captured
                or type(incident_seq) is not int
                or not manifest["last_insert_seq"] <= incident_seq <= 2**63 - 1):
            raise LabError("incident_marker_invalid")
        if _file_digest(self.backup) != (manifest["size"], manifest["sha256"]):
            raise LabError("backup_digest_mismatch")
        _exclusive_file(self.stage)
        try:
            _copy_database(self.backup, self.stage)
            with closing(_connect(self.stage)) as conn:
                before = _snapshot(conn)
                if any(before[key] != manifest[key] for key in before):
                    raise LabError("snapshot_mismatch")
                removed, holds = _apply_current_retention(conn, current)
                after = _snapshot(conn)
            return {
                "result": "synthetic_restore_verified",
                "backup_hash_and_size_match": True,
                "snapshot_schema_and_integrity_match": True,
                "snapshot_records": before["record_count"],
                "restored_records_after_retention": after["record_count"],
                "removed_by_retention": removed,
                "holds_preserved_or_applied": holds,
                "synthetic_insertions_after_snapshot": incident_seq - before["last_insert_seq"],
                "observed_snapshot_age_seconds": (incident_at - captured).total_seconds(),
                "observed_stage_restore_seconds": time.perf_counter() - started,
                "production_objectives_verified": False,
            }
        except Exception as exc:
            self.stage.unlink(missing_ok=True)
            if isinstance(exc, LabError):
                raise
            raise LabError("restore_failed") from None


def run_lab():
    with RestoreLab() as lab:
        lab.create_backup()
        incident_at, seq = lab.simulate_post_backup()
        source_before = _file_digest(lab.source)
        result = lab.restore(RetentionState(20, frozenset({4}), frozenset({3})),
                             incident_at, seq)
        if _file_digest(lab.source) != source_before:
            raise LabError("source_changed")
        result["source_file_unchanged_by_restore"] = True
        return result


if __name__ == "__main__":
    if len(sys.argv) != 1:
        print("Uso: python3 examples/restore_lab.py (sem entradas externas)")
        raise SystemExit(2)
    try:
        print(json.dumps(run_lab(), indent=2))
    except (LabError, OSError, sqlite3.Error):
        print('{"result":"synthetic_restore_failed"}')
        raise SystemExit(1)
