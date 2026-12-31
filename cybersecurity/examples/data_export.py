"""Laboratório offline; a identidade passada pelo adaptador já deve estar autenticada."""
from contextlib import contextmanager
import json
import math
import sqlite3
import threading
import time
import uuid


class Unavailable(Exception):
    """Mesmo resultado para objeto inexistente, vencido, alheio ou já retirado."""


class InvalidRequest(Exception):
    pass


class ExportLab:
    # O mapeamento é o único lugar de onde podem vir identificadores SQL da projeção.
    COLUMNS = {"ref": "ref", "estado": "estado", "centavos": "centavos"}
    RULES = {
        ("leitura", "resumo"): frozenset(("ref", "estado")),
        ("financeiro", "resumo"): frozenset(("ref", "estado")),
        ("financeiro", "conciliacao"): frozenset(("ref", "estado", "centavos")),
    }
    ROW_LIMIT = 50
    STAGE_LIMIT = 4  # por usuário/empresa; vencer não libera espaço até expurgo.
    TTL = 120
    AUDIT_RETENTION = 3600  # segundos didáticos; NÃO é prazo legal ou recomendação.

    def __init__(self, clock=time.monotonic):
        self.clock = clock
        self._lock = threading.RLock()
        self._highwater = float("-inf")
        self._db = sqlite3.connect(":memory:", check_same_thread=False)
        self._db.execute("PRAGMA temp_store = MEMORY")
        self._db.executescript("""
        CREATE TABLE membership(tenant TEXT, actor TEXT, role TEXT, epoch INTEGER NOT NULL,
                                PRIMARY KEY(tenant,actor));
        CREATE TABLE records(tenant TEXT, ref TEXT, estado TEXT, centavos INTEGER,
                             nota_interna TEXT, PRIMARY KEY(tenant,ref));
        CREATE TEMP TABLE staged(id TEXT PRIMARY KEY, tenant TEXT, actor TEXT, epoch INTEGER,
                                 purpose TEXT, fields TEXT, until REAL, body BLOB);
        CREATE TABLE audit(seq INTEGER PRIMARY KEY, at REAL, event TEXT, tenant TEXT,
                           actor TEXT, object_id TEXT);
        """)
        with self._db:
            self._db.executemany("INSERT INTO records VALUES(?,?,?,?,?)", (
                ("empresa-a", "a01", "liquidado", 1250, "MARCADOR_INTERNO_A"),
                ("empresa-a", "a02", "pendente", 350, "MARCADOR_INTERNO_A"),
                ("empresa-b", "b01", "liquidado", 2500, "MARCADOR_INTERNO_B"),
            ))

    @contextmanager
    def _transaction(self):
        with self._lock, self._db:
            observed = self.clock()
            if type(observed) not in (int,float) or not 0 <= observed <= 10**12 or not math.isfinite(observed):
                raise Unavailable()
            self._db.execute("BEGIN IMMEDIATE")
            self._highwater = max(self._highwater, observed)
            yield self._highwater

    def _event(self, now, event, tenant, actor, obj=None):
        self._db.execute("INSERT INTO audit(at,event,tenant,actor,object_id) VALUES(?,?,?,?,?)",
                         (now, event, tenant, actor, obj))

    def set_role(self, tenant, actor, role):
        """Adaptador administrativo de teste. None revoga; sem endpoint público."""
        if role not in {None, "leitura", "financeiro"}:
            raise InvalidRequest()
        with self._transaction() as now:
            self._db.execute("""INSERT INTO membership VALUES(?,?,?,1)
                            ON CONFLICT(tenant,actor) DO UPDATE SET
                            role=excluded.role, epoch=membership.epoch+1""", (tenant, actor, role))
            self._db.execute("DELETE FROM staged WHERE tenant=? AND actor=?", (tenant, actor))
            self._event(now, "permissao_reemitida" if role else "permissao_revogada", tenant, actor)

    def _authorized(self, tenant, actor, purpose, fields):
        member = self._db.execute("SELECT role,epoch FROM membership WHERE tenant=? AND actor=?",
                                  (tenant, actor)).fetchone()
        if not member or not set(fields) <= self.RULES.get((member[0], purpose), frozenset()):
            raise Unavailable()
        return member[1]

    def stage(self, tenant, actor, purpose, fields):
        """Projeção solicitada, nunca SELECT *; nenhum argumento de rota/arquivo/URL."""
        if (type(fields) not in (list, tuple) or not 1 <= len(fields) <= len(self.COLUMNS)
                or any(type(field) is not str or field not in self.COLUMNS for field in fields)
                or len(set(fields)) != len(fields) or type(purpose) is not str):
            raise InvalidRequest()
        fields = tuple(fields)
        with self._transaction() as now:
            epoch = self._authorized(tenant, actor, purpose, fields)
            count, = self._db.execute("SELECT COUNT(*) FROM staged WHERE tenant=? AND actor=?",
                                      (tenant, actor)).fetchone()
            if count >= self.STAGE_LIMIT:
                raise InvalidRequest("Limite de preparações simultâneas")
            cols = ", ".join(self.COLUMNS[field] for field in fields)
            rows = self._db.execute("SELECT " + cols + " FROM records WHERE tenant=? ORDER BY ref LIMIT ?",
                                    (tenant, self.ROW_LIMIT + 1)).fetchall()
            if len(rows) > self.ROW_LIMIT:
                raise InvalidRequest("Seleção grande demais; nenhum resultado parcial")
            data = json.dumps([dict(zip(fields, row)) for row in rows], separators=(",", ":")).encode()
            oid = uuid.uuid4().hex
            self._db.execute("INSERT INTO staged VALUES(?,?,?,?,?,?,?,?)",
                             (oid, tenant, actor, epoch, purpose, json.dumps(fields), now+self.TTL, data))
            self._event(now, "preparada", tenant, actor, oid)
        return oid

    def claim(self, tenant, actor, oid):
        with self._transaction() as now:
            meta = self._db.execute("""SELECT epoch,purpose,fields FROM staged
                WHERE tenant=? AND actor=? AND id=? AND until>?""", (tenant, actor, oid, now)).fetchone()
            if not meta or self._authorized(tenant, actor, meta[1], json.loads(meta[2])) != meta[0]:
                raise Unavailable()
            body, = self._db.execute("SELECT body FROM staged WHERE id=?", (oid,)).fetchone()
            self._db.execute("DELETE FROM staged WHERE id=?", (oid,))
            self._event(now, "liberada_localmente", tenant, actor, oid)
        return body  # somente depois do COMMIT; não equivale a entrega ao usuário final

    def sweep(self):
        """Separar a expiração lógica da remoção. Não agenda nem se executa sozinho."""
        with self._transaction() as now:
            n = self._db.execute("DELETE FROM staged WHERE until<=?", (now,)).rowcount
            a = self._db.execute("DELETE FROM audit WHERE at<=?", (now-self.AUDIT_RETENTION,)).rowcount
            if n or a:
                self._event(now, "expurgo", None, None)
        return n, a

    def close(self):
        with self._lock:
            self._db.close()
