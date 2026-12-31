"""Laboratório local de autorização e sessões, Python 3.10+, somente stdlib.

Não implementa login, MFA, OIDC, servidor HTTP, cookies, CSRF ou persistência.
A identidade verificada precisa vir de um autenticador/IdP confiável; o objeto
VerifiedIdentity NÃO é uma prova nem pode ser desserializado de entrada externa.
Os métodos _* são fronteiras internas do laboratório, não uma barreira Python.
Dados sintéticos em memória, nenhuma rede, nenhuma credencial real.
"""
from dataclasses import dataclass, replace
from hashlib import sha256
from secrets import token_urlsafe
from threading import RLock
from time import monotonic
from typing import Callable


class Denied(Exception):
    """Erro deliberadamente uniforme para decisões de acesso."""


class InvalidInput(Exception):
    """Entrada inválida, sem ecoar valores."""


@dataclass(frozen=True)
class VerifiedIdentity:
    # Somente produzido pelo adaptador confiável depois de autenticação.
    subject: str
    mfa_performed: bool


@dataclass(frozen=True)
class Session:
    subject: str
    tenant: str
    issued: float
    last_activity: float
    mfa_at: float | None


@dataclass(frozen=True)
class Document:
    tenant: str
    id: str
    owner: str
    title: str
    internal_note: str = "privado-sintetico"


@dataclass(frozen=True)
class Job:
    session_key: str
    document_id: str
    title: str


class IdentityAccess:
    """Modelo de regras para um único processo; não implantar como produto."""

    ROLES = frozenset({"viewer", "member", "admin"})

    def __init__(
        self,
        *,
        clock: Callable[[], float] = monotonic,
        absolute_seconds: int = 900,
        idle_seconds: int = 120,
        stepup_seconds: int = 60,
    ) -> None:
        if not (0 < idle_seconds <= absolute_seconds and
                0 < stepup_seconds <= absolute_seconds):
            raise ValueError("política de tempo inválida")
        self._clock = clock
        self._absolute = absolute_seconds
        self._idle = idle_seconds
        self._stepup = stepup_seconds
        self._lock = RLock()
        self._sessions: dict[str, Session] = {}
        self._members: dict[tuple[str, str], str] = {}
        self._disabled: set[str] = set()
        self._documents: dict[tuple[str, str], Document] = {}
        self._jobs: dict[str, Job] = {}

    @staticmethod
    def _digest(token: str) -> str:
        # Limite antes do hash; token_urlsafe(32) tem 43 caracteres ASCII.
        if type(token) is not str or len(token) != 43 or not token.isascii():
            raise Denied("acesso negado")
        return sha256(token.encode("ascii")).hexdigest()

    def _new_token(self, session: Session) -> str:
        # Nunca persistir o bearer cru ou registrá-lo em logs.
        while True:
            token = token_urlsafe(32)
            key = self._digest(token)
            if key not in self._sessions:
                self._sessions[key] = session
                return token

    def _provision_membership(self, subject: str, tenant: str, role: str | None) -> None:
        """Provisionamento interno confiável; não é um endpoint administrativo."""
        if role is not None and role not in self.ROLES:
            raise InvalidInput("papel inválido")
        with self._lock:
            key = (subject, tenant)
            previous = self._members.get(key)
            if role is None:
                self._members.pop(key, None)
            else:
                self._members[key] = role
            # Mudança efetiva de privilégio exige nova autenticação nesta organização.
            if previous != role:
                for session_key, s in tuple(self._sessions.items()):
                    if (s.subject, s.tenant) == key:
                        del self._sessions[session_key]

    def _disable_account(self, subject: str) -> None:
        """Chamado por ciclo de vida administrativo confiável e auditado."""
        with self._lock:
            self._disabled.add(subject)
            for key, s in tuple(self._sessions.items()):
                if s.subject == subject:
                    del self._sessions[key]

    def _seed_document(self, doc: Document) -> None:
        """Somente fixture de laboratório; não expor ao cliente."""
        with self._lock:
            key = (doc.tenant, doc.id)
            if key in self._documents:
                raise InvalidInput("documento duplicado")
            if (doc.owner, doc.tenant) not in self._members:
                raise InvalidInput("proprietário sem associação")
            self._documents[key] = doc

    def _role(self, subject: str, tenant: str) -> str:
        role = self._members.get((subject, tenant))
        if subject in self._disabled or role not in self.ROLES:
            raise Denied("acesso negado")
        return role

    def _issue_after_verified_login(self, identity: VerifiedIdentity, tenant: str) -> str:
        """O IdP deve ter autenticado identity; nunca chamar com campos do cliente."""
        with self._lock:
            role = self._role(identity.subject, tenant)
            if role == "admin" and identity.mfa_performed is not True:
                raise Denied("acesso negado")
            now = self._clock()
            return self._new_token(
                Session(identity.subject, tenant, now, now,
                        now if identity.mfa_performed is True else None)
            )

    def _live_session(self, key: str) -> tuple[Session, str]:
        # Não usa snapshot de papel inscrito no token; consulta o estado atual.
        s = self._sessions.get(key)
        now = self._clock()
        if (s is None or now < s.last_activity or
                now - s.issued >= self._absolute or
                now - s.last_activity >= self._idle):
            self._sessions.pop(key, None)
            raise Denied("acesso negado")
        try:
            return s, self._role(s.subject, s.tenant)
        except Denied:
            self._sessions.pop(key, None)
            raise

    def _touch(self, key: str, s: Session) -> None:
        # Só operações autorizadas renovam inatividade, nunca o limite absoluto.
        self._sessions[key] = replace(s, last_activity=self._clock())

    def logout(self, token: str) -> None:
        key = self._digest(token)
        with self._lock:
            self._sessions.pop(key, None)

    def _rotate_after_verified_reauthentication(
        self, token: str, identity: VerifiedIdentity,
    ) -> str:
        """O adaptador chama apenas após reautenticação real, vinculada à sessão."""
        key = self._digest(token)
        with self._lock:
            s, _ = self._live_session(key)
            if identity.subject != s.subject or identity.mfa_performed is not True:
                raise Denied("acesso negado")
            now = self._clock()
            # A nova sessão guarda o mesmo limite absoluto deste laboratório.
            fresh = self._new_token(replace(s, last_activity=now, mfa_at=now))
            del self._sessions[key]
            return fresh

    def _document(self, s: Session, role: str, document_id: str, action: str) -> Document:
        if type(document_id) is not str or not 0 < len(document_id) <= 100:
            raise Denied("acesso negado")
        # Tenant escolhido na sessão já verificada. ID do cliente nunca define tenant.
        doc = self._documents.get((s.tenant, document_id))
        if doc is None or (doc.owner != s.subject and role != "admin"):
            raise Denied("acesso negado")
        if action == "read" and role in self.ROLES:
            return doc
        if action == "update" and role in ("member", "admin"):
            return doc
        raise Denied("acesso negado")

    @staticmethod
    def _dto(doc: Document) -> dict[str, str]:
        # Projeção explícita; internal_note e outros atributos não são retornados.
        return {"id": doc.id, "title": doc.title}

    @staticmethod
    def _title(fields: dict[str, str]) -> str:
        if type(fields) is not dict or set(fields) != {"title"}:
            raise InvalidInput("campos inválidos")
        title = fields["title"]
        if type(title) is not str or not 0 < len(title.strip()) <= 100 or len(title) > 100:
            raise InvalidInput("título inválido")
        return title.strip()

    def read_document(self, token: str, document_id: str) -> dict[str, str]:
        key = self._digest(token)
        with self._lock:
            s, role = self._live_session(key)
            result = self._dto(self._document(s, role, document_id, "read"))
            self._touch(key, s)
            return result

    def read_bulk(self, token: str, ids: list[str]) -> list[dict[str, str]]:
        key = self._digest(token)
        if type(ids) is not list or not 1 <= len(ids) <= 20:
            raise InvalidInput("lote inválido")
        with self._lock:
            s, role = self._live_session(key)
            # Sem respostas parciais se algum item não for autorizado.
            result = [self._dto(self._document(s, role, i, "read")) for i in ids]
            self._touch(key, s)
            return result

    def list_documents(self, token: str, *, limit: int = 20) -> list[dict[str, str]]:
        key = self._digest(token)
        if type(limit) is not int or not 1 <= limit <= 100:
            raise InvalidInput("limite inválido")
        with self._lock:
            s, role = self._live_session(key)
            allowed = [d for d in self._documents.values()
                       if d.tenant == s.tenant and (d.owner == s.subject or role == "admin")]
            result = [self._dto(d) for d in sorted(allowed, key=lambda d: d.id)[:limit]]
            self._touch(key, s)
            return result

    def export_documents(self, token: str, *, limit: int = 20) -> list[dict[str, str]]:
        key = self._digest(token)
        with self._lock:
            s, role = self._live_session(key)
            now = self._clock()
            if (role != "admin" or s.mfa_at is None or
                    now - s.mfa_at >= self._stepup):
                raise Denied("acesso negado")
            # Mesma regra de visibilidade da listagem; não exporta nota interna.
            return self.list_documents(token, limit=limit)

    def update_document(self, token: str, document_id: str, fields: dict[str, str]) -> dict[str, str]:
        key = self._digest(token)
        with self._lock:
            s, role = self._live_session(key)
            doc = self._document(s, role, document_id, "update")
            title = self._title(fields)
            changed = replace(doc, title=title)
            self._documents[(s.tenant, doc.id)] = changed
            self._touch(key, s)
            return self._dto(changed)

    def enqueue_update(self, token: str, document_id: str, fields: dict[str, str]) -> str:
        key = self._digest(token)
        with self._lock:
            s, role = self._live_session(key)
            doc = self._document(s, role, document_id, "update")
            title = self._title(fields)
            job_id = token_urlsafe(24)
            while job_id in self._jobs:
                job_id = token_urlsafe(24)
            # Job guarda referência interna, não bearer. Logout/rotação cancela a
            # autorização delegada deste tipo de tarefa, por política explícita.
            self._jobs[job_id] = Job(key, doc.id, title)
            self._touch(key, s)
            return job_id

    def _run_job(self, job_id: str) -> dict[str, str]:
        """Worker interno sem privilégios globais; tarefa é consumida uma vez."""
        with self._lock:
            job = self._jobs.pop(job_id, None)
            if job is None:
                raise Denied("acesso negado")
            s, role = self._live_session(job.session_key)
            doc = self._document(s, role, job.document_id, "update")
            changed = replace(doc, title=job.title)
            self._documents[(s.tenant, doc.id)] = changed
            # Trabalho em background não simula atividade humana.
            return self._dto(changed)
