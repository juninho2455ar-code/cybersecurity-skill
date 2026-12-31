"""cybersecurity: laboratório FastAPI/ASGI in-process. Não usar como auth real."""
from __future__ import annotations

from dataclasses import dataclass, replace
import re
from threading import RLock
from typing import Annotated, Callable, Literal

from fastapi import Depends, FastAPI, HTTPException, Path, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict
from starlette.exceptions import HTTPException as StarletteHTTPException

from urllib.parse import urlsplit

_IDENTIFIER = r"^[a-z0-9][a-z0-9-]{0,31}$"
_ORIGIN = "https://cybersecurity.example.test"
_PRIVATE_HEADERS = {"Cache-Control": "private, no-store"}
_ACTIONS = {
    "viewer": frozenset({"document.read"}),
    "reviewer": frozenset({"document.read", "document.review"}),
    "owner": frozenset({"document.read", "document.review"}),
}


@dataclass(frozen=True)
class Principal:
    actor_id: str
    active: bool
    memberships: tuple[tuple[str, str], ...]


@dataclass(frozen=True)
class Document:
    tenant: str
    document_id: str
    title: str
    state: Literal["draft", "reviewed"]
    internal_note: str  # nunca projetado ao usuário


class ReviewPatch(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    state: Literal["reviewed"]


class DocumentView(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    tenant: str
    document_id: str
    title: str
    state: Literal["draft", "reviewed"]


def _valid_principal(value: object) -> bool:
    return (
        isinstance(value, Principal)
        and value.active is True
        and isinstance(value.actor_id, str)
        and 0 < len(value.actor_id) <= 64
    )


def allowed(principal: object, tenant: str, action: str) -> bool:
    if not _valid_principal(principal) or not isinstance(principal.memberships, tuple):
        return False
    roles = []
    for membership in principal.memberships:
        if (
            not isinstance(membership, tuple)
            or len(membership) != 2
            or not all(isinstance(x, str) for x in membership)
        ):
            return False
        if membership[0] == tenant:
            roles.append(membership[1])
    return len(roles) == 1 and action in _ACTIONS.get(roles[0], frozenset())


class ScopedStore:
    """Fixture em memória; lock não equivale a transação distribuída."""

    def __init__(self, documents: tuple[Document, ...] = ()):
        self._lock = RLock()
        self._documents = {(doc.tenant, doc.document_id): doc for doc in documents}
        self.commits = 0

    def read(self, tenant: str, document_id: str) -> Document | None:
        with self._lock:
            return self._documents.get((tenant, document_id))

    def review(
        self, tenant: str, document_id: str,
        reauthorize: Callable[[], bool],
    ) -> tuple[str, Document | None]:
        with self._lock:
            # Na fixture não há espera entre decisão e commit dentro do lock.
            # Outro processo/serviço real exigirá seu próprio controle consistente.
            if reauthorize() is not True:
                return "denied", None
            key = (tenant, document_id)
            doc = self._documents.get(key)
            if doc is None:
                return "missing", None
            if doc.tenant != tenant or doc.document_id != document_id:
                return "denied", None
            if doc.state != "draft":
                return "conflict", None
            changed = replace(doc, state="reviewed")
            self._documents[key] = changed
            self.commits += 1
            return "updated", changed


def _project(doc: Document, tenant: str, document_id: str) -> DocumentView:
    if doc.tenant != tenant or doc.document_id != document_id:
        raise ValueError("inconsistent_adapter_result")
    return DocumentView(
        tenant=doc.tenant, document_id=doc.document_id,
        title=doc.title, state=doc.state,
    )


def _origin_valid(value: str) -> bool:
    if not isinstance(value, str) or not value.isascii():
        return False
    try:
        parsed = urlsplit(value)
        _ = parsed.port  # validar faixa/forma
    except ValueError:
        return False
    if parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password:
        return False
    if parsed.path or parsed.query or parsed.fragment:
        return False
    # Política deliberadamente restrita a hosts DNS ASCII canônicos no lab.
    labels = parsed.hostname.split(".")
    if any(not re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?", x) for x in labels):
        return False
    port = parsed.port
    if port == 0:
        return False
    expected = f"https://{parsed.hostname}"
    if port is not None and port != 443:
        expected += f":{port}"
    return value == expected


def create_app(
    store: ScopedStore | None = None,
    resolver: Callable[[Request], Principal | None] | None = None,
    *, trusted_origin: str = _ORIGIN,
) -> FastAPI:
    """Resolver confiável injetado pelo servidor; sem resolver, negar tudo.

    Não implementar parser de cookie, token, identidade ou login. As fixtures
    fornecem uma identidade já validada. O request do cliente não é autoridade.
    """
    if not _origin_valid(trusted_origin):
        raise ValueError("invalid_server_origin")
    repository = store if store is not None else ScopedStore()
    resolve = resolver if resolver is not None else (lambda _req: None)

    app = FastAPI(
        title="cybersecurity synthetic ASGI lab", docs_url=None,
        redoc_url=None, openapi_url=None, debug=False,
    )

    @app.middleware("http")
    async def apply_private_headers(request: Request, call_next):
        # Captura de exceção na fronteira demonstrativa: sem detalhes ao cliente.
        # Produto requer log estruturado redigido e mecanismo de observabilidade.
        try:
            response = await call_next(request)
        except Exception:
            response = JSONResponse({"error": "UNAVAILABLE"}, status_code=503)
        response.headers.update(_PRIVATE_HEADERS)
        return response

    @app.exception_handler(RequestValidationError)
    async def validation_error(_request: Request, _exc: RequestValidationError):
        # O payload inválido não deve ser refletido.
        return JSONResponse({"error": "INVALID_INPUT"}, status_code=422)

    @app.exception_handler(StarletteHTTPException)
    async def http_error(_request: Request, exc: StarletteHTTPException):
        codes = {401: "AUTH_REQUIRED", 403: "FORBIDDEN", 404: "NOT_FOUND",
                 405: "METHOD_NOT_ALLOWED", 409: "CONFLICT", 503: "UNAVAILABLE"}
        headers = {"Allow": exc.headers["Allow"]} if exc.status_code == 405 and exc.headers and "Allow" in exc.headers else {}
        return JSONResponse({"error": codes.get(exc.status_code, "REQUEST_FAILED")},
                            status_code=exc.status_code, headers=headers)

    def current(request: Request) -> Principal:
        try:
            principal = resolve(request)
        except Exception:
            raise HTTPException(503) from None
        if not _valid_principal(principal):
            raise HTTPException(401)
        return principal

    # Dependência declarada explicitamente em cada ação. A autorização final
    # depende também de tenant e documento, não só de obter uma identidade.
    @app.get("/v1/organizations/{tenant}/documents/{document_id}", response_model=DocumentView)
    def read_document(
        request: Request,
        tenant: Annotated[str, Path(pattern=_IDENTIFIER, min_length=1, max_length=32)],
        document_id: Annotated[str, Path(pattern=_IDENTIFIER, min_length=1, max_length=32)],
        principal: Principal = Depends(current),
    ):
        if not allowed(principal, tenant, "document.read"):
            raise HTTPException(403)
        try:
            document = repository.read(tenant, document_id)
        except Exception:
            raise HTTPException(503) from None
        # Revalidar ANTES de expor até o estado de existência do recurso.
        new = current(request)
        if new.actor_id != principal.actor_id or not allowed(new, tenant, "document.read"):
            raise HTTPException(403)
        if document is None:
            raise HTTPException(404)
        try:
            return _project(document, tenant, document_id)
        except Exception:
            raise HTTPException(503) from None

    @app.patch("/v1/organizations/{tenant}/documents/{document_id}/review", response_model=DocumentView)
    def review_document(
        request: Request,
        tenant: Annotated[str, Path(pattern=_IDENTIFIER, min_length=1, max_length=32)],
        document_id: Annotated[str, Path(pattern=_IDENTIFIER, min_length=1, max_length=32)],
        patch: ReviewPatch,
        principal: Principal = Depends(current),
    ):
        if not allowed(principal, tenant, "document.review"):
            raise HTTPException(403)
        # Proteção complementar, não substitui CSRF real.
        if request.headers.getlist("origin") != [trusted_origin]:
            raise HTTPException(403)
        if patch.state != "reviewed":
            raise HTTPException(409)

        def reauthorize() -> bool:
            new = resolve(request)
            return (
                _valid_principal(new)
                and new.actor_id == principal.actor_id
                and allowed(new, tenant, "document.review")
            )

        try:
            outcome, document = repository.review(tenant, document_id, reauthorize)
            if outcome == "updated" and document is not None:
                return _project(document, tenant, document_id)
        except Exception:
            # Não presumir ausência de efeito apenas porque houve falha.
            return JSONResponse({"error": "UNAVAILABLE", "outcome": "unknown"}, status_code=503)
        if outcome == "denied":
            raise HTTPException(403)
        if outcome == "missing":
            raise HTTPException(404)
        if outcome == "conflict":
            raise HTTPException(409)
        return JSONResponse({"error": "UNAVAILABLE", "outcome": "unknown"}, status_code=503)

    return app
