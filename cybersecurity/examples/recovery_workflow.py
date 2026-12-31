"""Laboratório SQLite de ciclo de recuperação (Python 3.10+, stdlib).

Somente dados sintéticos. Não há senha, MFA real, e-mail, SMS, HTTP ou IdP.
RecoveryProof significa que o adaptador de identidade confiável JÁ verificou
a recuperação. NÃO aceitar esse objeto desserializado do cliente. O token
emitido aqui é exclusivamente um bearer sintético retornado ao teste local.
"""
from contextlib import closing, contextmanager
from dataclasses import dataclass, field
from hashlib import sha256
from pathlib import Path
from secrets import token_urlsafe
import sqlite3
from time import time
from typing import Callable, Iterator


class RecoveryDenied(Exception):
    """Negativa uniforme; não revela se uma conta ou intenção existe."""


GENERIC_RESPONSE = "Se a recuperação for elegível, siga as instruções do canal cadastrado."
PURPOSES = frozenset({"password-recovery", "authenticator-recovery"})
ROLES = frozenset({"member", "admin"})


@dataclass(frozen=True)
class RecoveryProof:
    """Fixture de prova interna, NÃO uma autenticação ou tipo de entrada HTTP."""
    account_id: str
    purpose: str
    stage: str
    assurance: str
    verified: bool
    verified_at: int


@dataclass(frozen=True)
class RecoveryIntent:
    """Retorno exclusivamente para o harness sintético (não é resposta pública)."""
    token: str = field(repr=False)
    expires_at: int


@dataclass(frozen=True)
class SessionGeneration:
    """Snapshot interno de geração, NÃO token de autenticação nem prova de identidade."""
    account_id: str
    generation: int


def _deny() -> RecoveryDenied:
    return RecoveryDenied("solicitação inválida ou expirada")


def public_request(_synthetic_identifier: object) -> str:
    """Simula só o contrato de resposta pública; sem lookup ou envio real.

    Uma implementação real faria limitação, auditoria e despacho protegidos,
    evitando exposição de existência por conteúdo, tempo ou mensagens laterais.
    Este laboratório não implementa essa infraestrutura.
    """
    return GENERIC_RESPONSE


class RecoveryWorkflow:
    """Modelo de intenção única e invalidação de sessões via geração.

    Todas as entradas de métodos iniciados por _ devem vir de fixture/adaptador
    confiável ao aplicar o modelo. Um prefixo Python não é fronteira de segurança.
    O banco é local, novo e criado pelo laboratório; nunca aponte para produção.
    """

    def __init__(
        self, db_path: Path, *,
        clock: Callable[[], float] = time,
        ttl_seconds: int = 300,
        proof_max_age_seconds: int = 60,
    ) -> None:
        if (type(ttl_seconds) is not int or not 1 <= ttl_seconds <= 900 or
                type(proof_max_age_seconds) is not int or not 1 <= proof_max_age_seconds <= 300):
            raise ValueError("política de validade inválida")
        self._path = Path(db_path)
        self._clock = clock
        self._ttl = ttl_seconds
        self._proof_max_age = proof_max_age_seconds
        # Conexões por operação para testes reais de concorrência no SQLite.
        with closing(self._connect()) as db, db:
            db.executescript("""
                CREATE TABLE IF NOT EXISTS recovery_clock (
                    singleton INTEGER PRIMARY KEY CHECK(singleton=1),
                    last_observed INTEGER
                );
                INSERT OR IGNORE INTO recovery_clock(singleton,last_observed)
                    VALUES(1,NULL);
                CREATE TABLE IF NOT EXISTS synthetic_accounts (
                    id TEXT PRIMARY KEY,
                    role TEXT NOT NULL CHECK(role IN ('member','admin')),
                    enabled INTEGER NOT NULL CHECK(enabled IN (0,1)),
                    generation INTEGER NOT NULL CHECK(generation > 0),
                    credential_revision INTEGER NOT NULL CHECK(credential_revision >= 0)
                );
                CREATE TABLE IF NOT EXISTS recovery_intents (
                    digest TEXT PRIMARY KEY CHECK(length(digest)=64),
                    account_id TEXT NOT NULL REFERENCES synthetic_accounts(id),
                    purpose TEXT NOT NULL CHECK(purpose IN
                        ('password-recovery','authenticator-recovery')),
                    account_generation INTEGER NOT NULL,
                    assurance TEXT NOT NULL CHECK(assurance IN ('standard','high')),
                    issued_at INTEGER NOT NULL,
                    expires_at INTEGER NOT NULL CHECK(expires_at > issued_at),
                    consumed_at INTEGER,
                    revoked_at INTEGER,
                    CHECK(consumed_at IS NULL OR revoked_at IS NULL)
                );
                CREATE INDEX IF NOT EXISTS recovery_intents_account
                    ON recovery_intents(account_id,purpose);
                CREATE TABLE IF NOT EXISTS notification_events (
                    id INTEGER PRIMARY KEY,
                    account_id TEXT NOT NULL REFERENCES synthetic_accounts(id),
                    event_kind TEXT NOT NULL CHECK(event_kind IN
                        ('recovery-issued','recovery-completed')),
                    purpose TEXT NOT NULL CHECK(purpose IN
                        ('password-recovery','authenticator-recovery')),
                    occurred_at INTEGER NOT NULL
                );
            """)

    def _connect(self) -> sqlite3.Connection:
        db = sqlite3.connect(self._path, timeout=5)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys=ON")
        return db

    @contextmanager
    def _transaction(self) -> Iterator[sqlite3.Connection]:
        # IMMEDIATE serializa mudanças concorrentes no laboratório SQLite.
        # O context manager faz rollback em exceção, inclusive no evento final.
        with closing(self._connect()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            yield db

    @contextmanager
    def _timed_transaction(self) -> Iterator[tuple[sqlite3.Connection, int]]:
        """Durable high-water mark: observed future time cannot be unwound.

        Begin before sampling the clock so delayed callers do not authorize
        using a pre-lock timestamp. The outer transaction holds the watermark;
        a savepoint holds only the business changes. A logical denial or
        recoverable operation failure rolls back the savepoint but commits the
        observation. Storage failure/restore can still destroy the evidence;
        this is an offline model, not a trusted persistent time service.
        """
        with self._transaction() as db:
            now = int(self._clock())
            row = db.execute(
                "SELECT last_observed FROM recovery_clock WHERE singleton=1"
            ).fetchone()
            if row is None:
                raise _deny()
            last = row["last_observed"]
            if last is not None and now < last:
                raise _deny()
            db.execute(
                "UPDATE recovery_clock SET last_observed=? WHERE singleton=1",
                (now,),
            )
            db.execute("SAVEPOINT recovery_business")
            try:
                yield db, now
            except BaseException:
                # No credential, intent or notification changes survive.
                # Commit the time observation even though the caller is denied.
                db.execute("ROLLBACK TO SAVEPOINT recovery_business")
                db.execute("RELEASE SAVEPOINT recovery_business")
                db.commit()
                raise
            else:
                db.execute("RELEASE SAVEPOINT recovery_business")

    @staticmethod
    def _valid_account_id(account_id: str) -> bool:
        return type(account_id) is str and 0 < len(account_id) <= 80

    @staticmethod
    def _digest(token: str) -> str:
        if type(token) is not str or len(token) != 43 or not token.isascii():
            raise _deny()
        return sha256(token.encode("ascii")).hexdigest()

    def _seed_account(self, account_id: str, role: str) -> None:
        """Provisionamento exclusivo de uma identidade sintética."""
        if not self._valid_account_id(account_id) or role not in ROLES:
            raise ValueError("fixture inválida")
        with self._transaction() as db:
            db.execute(
                "INSERT INTO synthetic_accounts VALUES(?,?,1,1,0)",
                (account_id, role),
            )

    @staticmethod
    def _load_account(db: sqlite3.Connection, account_id: str) -> sqlite3.Row:
        account = db.execute(
            "SELECT role,enabled,generation,credential_revision FROM synthetic_accounts WHERE id=?",
            (account_id,),
        ).fetchone()
        if account is None or account["enabled"] != 1:
            raise _deny()
        return account

    @staticmethod
    def _metadata_event(db: sqlite3.Connection, account_id: str, purpose: str,
                        event_kind: str, now: int) -> None:
        # Este outbox só representa intenção de notificar. Nenhuma entrega real.
        db.execute(
            """INSERT INTO notification_events(account_id,event_kind,purpose,occurred_at)
            VALUES(?,?,?,?)""",
            (account_id, event_kind, purpose, now),
        )

    def _check_proof(
        self, proof: RecoveryProof, *, stage: str, role: str, now: int,
    ) -> None:
        if (not isinstance(proof, RecoveryProof) or
                not self._valid_account_id(proof.account_id) or
                type(proof.purpose) is not str or proof.purpose not in PURPOSES or
                proof.stage != stage or proof.verified is not True or
                proof.assurance not in ("standard", "high") or
                type(proof.verified_at) is not int or
                now < proof.verified_at or now - proof.verified_at >= self._proof_max_age or
                (role == "admin" and proof.assurance != "high")):
            raise _deny()

    @staticmethod
    def _revoke_intents(db: sqlite3.Connection, account_id: str, now: int,
                        purpose: str | None = None) -> None:
        if purpose is None:
            db.execute(
                """UPDATE recovery_intents SET revoked_at=?
                   WHERE account_id=? AND consumed_at IS NULL AND revoked_at IS NULL""",
                (now, account_id),
            )
        else:
            db.execute(
                """UPDATE recovery_intents SET revoked_at=?
                   WHERE account_id=? AND purpose=? AND consumed_at IS NULL AND revoked_at IS NULL""",
                (now, account_id, purpose),
            )

    def _issue_after_verified_recovery(self, proof: RecoveryProof) -> RecoveryIntent:
        """Só chamado depois da verificação confiável do estágio de emissão."""
        if not isinstance(proof, RecoveryProof) or not self._valid_account_id(proof.account_id):
            raise _deny()
        with self._timed_transaction() as (db, now):
            account = self._load_account(db, proof.account_id)
            self._check_proof(proof, stage="issue", role=account["role"], now=now)
            # A geração associa a intenção ao estado de autorização vigente.
            self._revoke_intents(db, proof.account_id, now, proof.purpose)
            while True:
                token = token_urlsafe(32)
                digest = self._digest(token)
                if not db.execute(
                    "SELECT 1 FROM recovery_intents WHERE digest=?", (digest,)
                ).fetchone():
                    break
            expires = now + self._ttl
            db.execute(
                """INSERT INTO recovery_intents
                   (digest,account_id,purpose,account_generation,assurance,issued_at,expires_at)
                   VALUES(?,?,?,?,?,?,?)""",
                (digest, proof.account_id, proof.purpose, account["generation"],
                 proof.assurance, now, expires),
            )
            self._metadata_event(db, proof.account_id, proof.purpose,
                                 "recovery-issued", now)
            # O retorno só sai se o context manager concluir o COMMIT.
            return RecoveryIntent(token, expires)

    def _consume_after_verified_recovery(self, token: str, proof: RecoveryProof) -> None:
        """Consome a intenção e incrementa revisão/geração num único commit.

        Não altera uma senha real. Não emite nova sessão; novo login é separado.
        """
        if not isinstance(proof, RecoveryProof) or not self._valid_account_id(proof.account_id):
            raise _deny()
        digest = self._digest(token)
        with self._timed_transaction() as (db, now):
            account = self._load_account(db, proof.account_id)
            self._check_proof(proof, stage="consume", role=account["role"], now=now)
            intent = db.execute(
                """SELECT * FROM recovery_intents
                   WHERE digest=? AND account_id=? AND purpose=?""",
                (digest, proof.account_id, proof.purpose),
            ).fetchone()
            if (intent is None or intent["consumed_at"] is not None or
                    intent["revoked_at"] is not None or
                    now < intent["issued_at"] or now >= intent["expires_at"] or
                    account["generation"] != intent["account_generation"] or
                    (account["role"] == "admin" and intent["assurance"] != "high")):
                raise _deny()
            changed = db.execute(
                """UPDATE recovery_intents SET consumed_at=?
                   WHERE digest=? AND consumed_at IS NULL AND revoked_at IS NULL""",
                (now, digest),
            ).rowcount
            if changed != 1:
                raise _deny()
            changed = db.execute(
                """UPDATE synthetic_accounts SET generation=generation+1,
                   credential_revision=credential_revision+1
                   WHERE id=? AND generation=? AND enabled=1""",
                (proof.account_id, account["generation"]),
            ).rowcount
            if changed != 1:
                raise _deny()
            # Toda intenção concorrente da conta fica obsoleta, mesmo outro propósito.
            self._revoke_intents(db, proof.account_id, now)
            self._metadata_event(db, proof.account_id, proof.purpose,
                                 "recovery-completed", now)

    def _snapshot_after_verified_login(self, account_id: str) -> SessionGeneration:
        """Geração de uma sessão já autenticada por fixture; não emite credencial."""
        with self._timed_transaction() as (db, _):
            account = self._load_account(db, account_id)
            return SessionGeneration(account_id, account["generation"])

    def _session_generation_current(self, session: SessionGeneration) -> bool:
        """Uma verificação que o middleware real aplicaria, além de autenticação."""
        if not isinstance(session, SessionGeneration):
            return False
        try:
            with self._timed_transaction() as (db, _):
                account = self._load_account(db, session.account_id)
                return account["generation"] == session.generation
        except RecoveryDenied:
            return False

    def _disable_account(self, account_id: str) -> None:
        """Desativação interna de fixture, atômica com revogação de intenções."""
        with self._timed_transaction() as (db, now):
            self._load_account(db, account_id)
            db.execute(
                "UPDATE synthetic_accounts SET enabled=0,generation=generation+1 WHERE id=?",
                (account_id,),
            )
            self._revoke_intents(db, account_id, now)

    def _change_role(self, account_id: str, role: str) -> None:
        """Alteração de papel interna de fixture, sem endpoint administrativo."""
        if role not in ROLES:
            raise ValueError("papel inválido")
        with self._timed_transaction() as (db, now):
            account = self._load_account(db, account_id)
            if role == account["role"]:
                return
            db.execute(
                "UPDATE synthetic_accounts SET role=?,generation=generation+1 WHERE id=?",
                (role, account_id),
            )
            self._revoke_intents(db, account_id, now)
