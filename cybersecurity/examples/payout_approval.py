"""cybersecurity: laboratório local de alçadas de saque fictício.

Não movimenta valores, não usa rede, não autentica pessoas e não emite token.
O máximo efeito é marcar intenção local READY. Nunca é confirmação de saque.
Python 3.11+ (stdlib); executar somente em arquivo temporário sintético.
"""
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
import re
import sqlite3
from tempfile import TemporaryDirectory
from typing import Callable

MFA_MAX_AGE = 300
APPROVAL_MAX_AGE = 900
REQUEST_MAX_AGE = 1800
MAX_CENTS = 10**9
ROLES = {"maker", "approver", "dispatcher"}
ID = re.compile(r"[A-Za-z0-9_-]{1,100}\Z")


class Denied(Exception):
    """Decisão negativa: não indica sucesso nem efeito financeiro."""


@dataclass(frozen=True)
class AuthContext:
    """Fixture que representa contexto INTERNO já autenticado.
    
    NÃO é credencial, prova de MFA ou esquema de request HTTP. Não construa
    com dados vindos de JSON ou cabeçalhos escolhidos pelo navegador.
    """
    actor: str
    tenant: str
    membership_epoch: int
    mfa_at: int


def ident(value: str) -> str:
    if not isinstance(value, str) or not ID.fullmatch(value):
        raise Denied("identificador inválido")
    return value


def _amount(value: int):
    if type(value) is not int or not 1 <= value <= MAX_CENTS:
        raise Denied("valor em centavos fora da política")


SCHEMA = f"""
CREATE TABLE memberships(
    tenant TEXT NOT NULL, actor TEXT NOT NULL,
    role TEXT NOT NULL CHECK(role IN ('maker','approver','dispatcher')),
    epoch INTEGER NOT NULL CHECK(epoch>0),
    enabled INTEGER NOT NULL CHECK(enabled IN (0,1)),
    PRIMARY KEY(tenant,actor)
);
CREATE TABLE destinations(
    tenant TEXT NOT NULL, destination TEXT NOT NULL,
    epoch INTEGER NOT NULL CHECK(epoch>0),
    enabled INTEGER NOT NULL CHECK(enabled IN (0,1)),
    PRIMARY KEY(tenant,destination)
);
CREATE TABLE requests(
    tenant TEXT NOT NULL, request_id TEXT NOT NULL, maker TEXT NOT NULL,
    maker_epoch INTEGER NOT NULL, amount INTEGER NOT NULL
        CHECK(typeof(amount)='integer' AND amount BETWEEN 1 AND {MAX_CENTS}),
    currency TEXT NOT NULL CHECK(currency='BRL'),
    destination TEXT NOT NULL, destination_epoch INTEGER NOT NULL,
    created_at INTEGER NOT NULL, state TEXT NOT NULL CHECK(state IN ('pending','ready')),
    PRIMARY KEY(tenant,request_id),
    FOREIGN KEY(tenant,maker) REFERENCES memberships(tenant,actor),
    FOREIGN KEY(tenant,destination) REFERENCES destinations(tenant,destination)
);
CREATE TABLE approvals(
    tenant TEXT NOT NULL, request_id TEXT NOT NULL,
    approver TEXT NOT NULL, approver_epoch INTEGER NOT NULL,
    amount INTEGER NOT NULL, currency TEXT NOT NULL,
    destination TEXT NOT NULL, destination_epoch INTEGER NOT NULL,
    approved_at INTEGER NOT NULL,
    PRIMARY KEY(tenant,request_id,approver),
    FOREIGN KEY(tenant,request_id) REFERENCES requests(tenant,request_id),
    FOREIGN KEY(tenant,approver) REFERENCES memberships(tenant,actor)
);
CREATE TABLE audit(
    sequence INTEGER PRIMARY KEY AUTOINCREMENT,
    tenant TEXT NOT NULL, actor TEXT NOT NULL, action TEXT NOT NULL,
    resource TEXT NOT NULL, at INTEGER NOT NULL,
    old_state TEXT, new_state TEXT
);
"""


class ApprovalLab:
    """Exemplo de alçada maker + dois aprovadores independentes + despacho local.

    Não é sistema de pagamentos; não se conecta a ledger.py automaticamente.
    O relógio injetável tem origem exclusivamente interna, para testes.
    """

    def __init__(self, path: Path, clock: Callable[[], int]):
        self.path = Path(path)
        self._clock = clock
        if not self.path.is_file():
            raise FileNotFoundError("inicialize um arquivo sintético")

    @classmethod
    def initialize(cls, path: Path, clock: Callable[[], int]):
        path = Path(path)
        with path.open("xb"):
            pass
        conn = sqlite3.connect(path, isolation_level=None, timeout=2)
        try:
            conn.executescript(SCHEMA)
        finally:
            conn.close()
        return cls(path, clock)

    @contextmanager
    def _tx(self, write=True):
        conn = sqlite3.connect(self.path, isolation_level=None, timeout=2)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys=ON")
        try:
            conn.execute("BEGIN IMMEDIATE" if write else "BEGIN")
            yield conn
            conn.execute("COMMIT")
        except BaseException:
            if conn.in_transaction:
                conn.execute("ROLLBACK")
            raise
        finally:
            conn.close()

    def _now(self):
        now = self._clock()
        if type(now) is not int or not 0 <= now < 2**62:
            raise Denied("relógio indisponível")
        return now

    def _audit(self, conn, tenant, actor, action, resource, at, old=None, new=None):
        conn.execute(
            "INSERT INTO audit(tenant,actor,action,resource,at,old_state,new_state) VALUES(?,?,?,?,?,?,?)",
            (tenant, actor, action, resource, at, old, new),
        )

    def fixture_set_member(self, tenant, actor, role, enabled=True):
        """SOMENTE provisionamento de fixtures, nunca rota administrativa.

        Toda mudança de membro incrementa a versão, revogando contextos antigos
        e decisões que dependiam da versão anterior. O exemplo não administra
        identidades reais. Em produção as mudanças exigem outra política.
        """
        ident(tenant); ident(actor)
        if role not in ROLES or type(enabled) is not bool:
            raise Denied("membro inválido")
        with self._tx() as conn:
            now = self._now()
            conn.execute(
                "INSERT INTO memberships VALUES (?,?,?,1,?) "
                "ON CONFLICT(tenant,actor) DO UPDATE SET role=excluded.role,"
                "enabled=excluded.enabled, epoch=memberships.epoch+1",
                (tenant, actor, role, int(enabled)),
            )
            epoch = conn.execute(
                "SELECT epoch FROM memberships WHERE tenant=? AND actor=?", (tenant, actor)
            ).fetchone()[0]
            self._audit(conn, tenant, "fixture_admin", "fixture_member", actor, now,
                        new=f"{role}:{'enabled' if enabled else 'disabled'}:{epoch}")
            return epoch

    def fixture_set_destination(self, tenant, destination, enabled=True):
        """SOMENTE catálogo de referências fictícias; nenhum dado bancário."""
        ident(tenant); ident(destination)
        if type(enabled) is not bool:
            raise Denied("destino inválido")
        with self._tx() as conn:
            now = self._now()
            conn.execute(
                "INSERT INTO destinations VALUES(?,?,1,?) ON CONFLICT(tenant,destination) "
                "DO UPDATE SET enabled=excluded.enabled, epoch=destinations.epoch+1",
                (tenant, destination, int(enabled)),
            )
            epoch = conn.execute(
                "SELECT epoch FROM destinations WHERE tenant=? AND destination=?", (tenant, destination)
            ).fetchone()[0]
            self._audit(conn, tenant, "fixture_admin", "fixture_destination", destination, now,
                        new=f"{'enabled' if enabled else 'disabled'}:{epoch}")
            return epoch

    @staticmethod
    def _check_membership(conn, tenant, actor, role, epoch):
        row = conn.execute(
            "SELECT role,epoch,enabled FROM memberships WHERE tenant=? AND actor=?",
            (tenant, actor),
        ).fetchone()
        if row is None or tuple(row) != (role, epoch, 1):
            raise Denied("identidade ou autorização atual não atende à política")

    def _auth(self, conn, ctx, role, now):
        if not isinstance(ctx, AuthContext):
            raise Denied("contexto interno exigido")
        ident(ctx.actor); ident(ctx.tenant)
        if type(ctx.membership_epoch) is not int or ctx.membership_epoch < 1:
            raise Denied("contexto inválido")
        if type(ctx.mfa_at) is not int or not 0 <= ctx.mfa_at <= now or now - ctx.mfa_at > MFA_MAX_AGE:
            raise Denied("reautenticação recente exigida")
        self._check_membership(conn, ctx.tenant, ctx.actor, role, ctx.membership_epoch)

    @staticmethod
    def _destination(conn, tenant, destination):
        row = conn.execute(
            "SELECT epoch,enabled FROM destinations WHERE tenant=? AND destination=?", (tenant, destination)
        ).fetchone()
        if row is None or not row["enabled"]:
            raise Denied("destino não autorizado")
        return row["epoch"]

    @staticmethod
    def _get(conn, tenant, request_id):
        row = conn.execute(
            "SELECT * FROM requests WHERE tenant=? AND request_id=?", (tenant, request_id)
        ).fetchone()
        if row is None:
            raise Denied("intenção não disponível")
        return row

    @staticmethod
    def _binding(row):
        return (row["amount"], row["currency"], row["destination"], row["destination_epoch"])

    def _check_request_current(self, conn, row, now):
        if not 0 <= now - row["created_at"] <= REQUEST_MAX_AGE:
            raise Denied("intenção expirada")
        self._check_membership(conn, row["tenant"], row["maker"], "maker", row["maker_epoch"])
        if self._destination(conn, row["tenant"], row["destination"]) != row["destination_epoch"]:
            raise Denied("destino alterado; nova intenção exigida")

    def create(self, ctx, request_id, amount, currency, destination):
        """Intenção imutável e vinculada ao tenant do contexto confiável."""
        ident(request_id); ident(destination); _amount(amount)
        if currency != "BRL":
            raise Denied("moeda não suportada")
        with self._tx() as conn:
            now = self._now()
            self._auth(conn, ctx, "maker", now)
            version = self._destination(conn, ctx.tenant, destination)
            old = conn.execute(
                "SELECT * FROM requests WHERE tenant=? AND request_id=?", (ctx.tenant, request_id)
            ).fetchone()
            if old:
                if old["maker"] != ctx.actor or old["maker_epoch"] != ctx.membership_epoch or self._binding(old) != (
                    amount, currency, destination, version
                ):
                    raise Denied("identificador já vinculado a outra intenção")
                self._check_request_current(conn, old, now)
                return old["state"]
            conn.execute(
                "INSERT INTO requests VALUES(?,?,?,?,?,?,?,?,?,'pending')",
                (ctx.tenant, request_id, ctx.actor, ctx.membership_epoch,
                 amount, currency, destination, version, now),
            )
            self._audit(conn, ctx.tenant, ctx.actor, "create", request_id, now, new="pending")
            return "pending"

    def approve(self, ctx, request_id, amount, currency, destination):
        """Aprovação explícita dos mesmos campos apresentados ao aprovador."""
        ident(request_id); ident(destination); _amount(amount)
        if currency != "BRL":
            raise Denied("moeda não suportada")
        with self._tx() as conn:
            now = self._now()
            self._auth(conn, ctx, "approver", now)
            row = self._get(conn, ctx.tenant, request_id)
            self._check_request_current(conn, row, now)
            if row["state"] != "pending" or row["maker"] == ctx.actor:
                raise Denied("intenção não admite esta aprovação")
            if (amount, currency, destination) != self._binding(row)[:3]:
                raise Denied("dados da intenção divergentes")
            existing = conn.execute(
                "SELECT * FROM approvals WHERE tenant=? AND request_id=? AND approver=?",
                (ctx.tenant, request_id, ctx.actor),
            ).fetchone()
            if existing:
                if (existing["approver_epoch"] != ctx.membership_epoch
                    or not 0 <= now - existing["approved_at"] <= APPROVAL_MAX_AGE
                    or self._binding(existing) != self._binding(row)):
                    raise Denied("aprovação antiga inconsistente; nova intenção exigida")
                return "pending"
            # O laboratório admite duas aprovações, ambas independentes do
            # solicitante e da identidade de despacho.
            count = conn.execute(
                "SELECT count(*) FROM approvals WHERE tenant=? AND request_id=?", (ctx.tenant, request_id)
            ).fetchone()[0]
            if count >= 2:
                raise Denied("alçada preenchida")
            conn.execute(
                "INSERT INTO approvals VALUES(?,?,?,?,?,?,?,?,?)",
                (ctx.tenant, request_id, ctx.actor, ctx.membership_epoch,
                 amount, currency, destination, row["destination_epoch"], now),
            )
            self._audit(conn, ctx.tenant, ctx.actor, "approve", request_id, now, "pending", "pending")
            return "pending"

    def mark_ready(self, ctx, request_id):
        """Marca READY localmente; sem PSP, sem outbox e sem pagamento.

        A autorização de todos os participantes e os vínculos são novamente
        verificados dentro da mesma transação que muda o estado.
        """
        ident(request_id)
        with self._tx() as conn:
            now = self._now()
            self._auth(conn, ctx, "dispatcher", now)
            row = self._get(conn, ctx.tenant, request_id)
            self._check_request_current(conn, row, now)
            approvals = conn.execute(
                "SELECT * FROM approvals WHERE tenant=? AND request_id=?",
                (ctx.tenant, request_id),
            ).fetchall()
            actors = {a["approver"] for a in approvals}
            if len(approvals) != 2 or len(actors) != 2 or row["maker"] in actors or ctx.actor in actors | {row["maker"]}:
                raise Denied("alçada independente não satisfeita")
            for approval in approvals:
                self._check_membership(conn, ctx.tenant, approval["approver"], "approver", approval["approver_epoch"])
                if (self._binding(approval) != self._binding(row)
                    or not row["created_at"] <= approval["approved_at"] <= now
                    or now - approval["approved_at"] > APPROVAL_MAX_AGE):
                    raise Denied("aprovação inválida ou expirada")
            if row["state"] == "ready":
                return "ready"
            cur = conn.execute(
                "UPDATE requests SET state='ready' WHERE tenant=? AND request_id=? AND state='pending'",
                (ctx.tenant, request_id),
            )
            if cur.rowcount != 1:
                raise Denied("transição não permitida")
            self._audit(conn, ctx.tenant, ctx.actor, "ready_local", request_id, now, "pending", "ready")
            return "ready"

    def fixture_snapshot(self, tenant, request_id):
        """Inspeção somente de fixture nos testes, não rota de consulta real."""
        ident(tenant); ident(request_id)
        with self._tx(False) as conn:
            request = self._get(conn, tenant, request_id)
            approvals = conn.execute(
                "SELECT approver FROM approvals WHERE tenant=? AND request_id=? ORDER BY approver",
                (tenant, request_id),
            ).fetchall()
            events = conn.execute(
                "SELECT action,actor FROM audit WHERE tenant=? AND resource=? "
                "AND action IN ('create','approve','ready_local') ORDER BY sequence",
                (tenant, request_id),
            ).fetchall()
            return request["state"], tuple(a[0] for a in approvals), tuple(tuple(e) for e in events)


if __name__ == "__main__":
    with TemporaryDirectory(prefix="cybersecurity-approval-") as tmp:
        now = 1000  # relógio completamente sintético
        lab = ApprovalLab.initialize(Path(tmp) / "fixture.sqlite", lambda: now)
        users = {}
        for actor, role in (("m", "maker"), ("a1", "approver"), ("a2", "approver"), ("d", "dispatcher")):
            epoch = lab.fixture_set_member("tenant_demo", actor, role)
            users[actor] = AuthContext(actor, "tenant_demo", epoch, now)
        lab.fixture_set_destination("tenant_demo", "dest_demo")
        lab.create(users["m"], "op1", 1000, "BRL", "dest_demo")
        for approver in ("a1", "a2"):
            lab.approve(users[approver], "op1", 1000, "BRL", "dest_demo")
        print("Resultado local:", lab.mark_ready(users["d"], "op1"), "— nenhum saque realizado")
        print(lab.fixture_snapshot("tenant_demo", "op1"))
