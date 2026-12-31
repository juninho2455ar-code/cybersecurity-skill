"""cybersecurity — armazenamento local de registros JSON sintéticos.

Python 3.11+ (POSIX), apenas biblioteca padrão. Exemplo de controles de
admissão, validação, isolamento de caminhos e publicação sem sobrescrita.
Não é servidor HTTP, autenticação, scanner de malware ou serviço de produção.
O chamador entrega a identidade APÓS autenticação e autorização da ação.
"""
from __future__ import annotations

from dataclasses import dataclass
import json
import os
from pathlib import Path
import stat
import tempfile
from typing import BinaryIO
import uuid


MAX_BYTES = 8192
FIELDS = {"title", "description"}


class UploadRejected(ValueError):
    """Falha de validação com mensagem fixa, sem conteúdo enviado."""


@dataclass(frozen=True)
class Receipt:
    file_id: uuid.UUID
    size: int


def _unique_fields(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result: dict[str, object] = {}
    for key, value in pairs:
        if key in result:
            raise UploadRejected("Campos repetidos.")
        result[key] = value
    return result


def _invalid_constant(_: str) -> None:
    raise UploadRejected("Constante JSON inválida.")


def _validate(raw: bytes) -> None:
    try:
        record = json.loads(
            raw.decode("utf-8", errors="strict"),
            object_pairs_hook=_unique_fields,
            parse_constant=_invalid_constant,
        )
    except (UnicodeError, ValueError, RecursionError):
        raise UploadRejected("Registro JSON inválido.") from None
    if not isinstance(record, dict) or record.keys() != FIELDS:
        raise UploadRejected("Esquema não permitido.")
    for key, maximum in (("title", 80), ("description", 400)):
        value = record[key]
        if not isinstance(value, str) or not value.strip() or len(value) > maximum:
            raise UploadRejected("Campo fora dos limites.")
        if any(ord(c) < 32 or 0xD800 <= ord(c) <= 0xDFFF for c in value):
            raise UploadRejected("Caractere não permitido.")


def _read_bounded(source: BinaryIO) -> bytes:
    data = bytearray()
    while len(data) <= MAX_BYTES:
        # Ler apenas até o teto + 1 distingue conteúdo exato de excesso.
        limit = min(4096, MAX_BYTES + 1 - len(data))
        chunk = source.read(limit)
        if not isinstance(chunk, bytes) or len(chunk) > limit:
            raise UploadRejected("Fluxo inválido.")
        if not chunk:
            return bytes(data)
        data.extend(chunk)
    raise UploadRejected("Arquivo acima do limite.")


def _require_private_directory(path: Path) -> None:
    info = path.lstat()
    if (
        not stat.S_ISDIR(info.st_mode)
        or info.st_uid != os.getuid()
        or stat.S_IMODE(info.st_mode) != 0o700
    ):
        raise PermissionError("Diretório de armazenamento não é privado.")


class UploadStore:
    """Raiz sob controle exclusivo do processo; nunca raiz web/compartilhada.

    owner contém UUID obtido no servidor, nunca parâmetro de requisição.
    A raiz e seus ancestrais são configurados por operador confiável.
    Pressupõe POSIX local e nenhum escritor não confiável no mesmo UID.
    Não garante durabilidade do diretório diante de perda de energia.
    """

    def __init__(self, root: Path):
        root = Path(root)
        root.mkdir(mode=0o700, exist_ok=True)
        _require_private_directory(root)
        self.root = root.resolve(strict=True)

    def _folder(self, owner: uuid.UUID, *, create: bool) -> Path:
        # Sem coerção de valores de cliente em identidade ou caminho.
        if type(owner) is not uuid.UUID:
            raise PermissionError("Identidade de armazenamento inválida.")
        _require_private_directory(self.root)
        folder = self.root / owner.hex
        if create:
            folder.mkdir(mode=0o700, exist_ok=True)
        _require_private_directory(folder)
        return folder

    def save(
        self, owner: uuid.UUID, source: BinaryIO, *, media_type: str
    ) -> Receipt:
        # Content-Type é condição preliminar, não prova de conteúdo.
        if media_type != "application/json":
            raise UploadRejected("Tipo não permitido.")
        if type(owner) is not uuid.UUID:
            raise PermissionError("Identidade de armazenamento inválida.")
        data = _read_bounded(source)
        _validate(data)
        folder = self._folder(owner, create=True)
        file_id = uuid.uuid4()  # Identificador do servidor; não é autorização.
        final = folder / (file_id.hex + ".json")
        temporary: Path | None = None
        published = False
        try:
            with tempfile.NamedTemporaryFile(
                mode="wb", prefix=".pending-", dir=folder, delete=False
            ) as handle:
                temporary = Path(handle.name)
                # Nenhuma permissão de execução, acesso restrito ao processo.
                os.fchmod(handle.fileno(), 0o600)
                handle.write(data)
                handle.flush()
                os.fsync(handle.fileno())
            # Publica completo de forma atômica e exclusiva (POSIX, mesmo volume).
            os.link(temporary, final, follow_symlinks=False)
            published = True
            temporary.unlink()
            temporary = None
        except BaseException:
            if published:
                final.unlink(missing_ok=True)
            raise
        finally:
            if temporary is not None:
                temporary.unlink(missing_ok=True)
        return Receipt(file_id, len(data))

    def read(self, owner: uuid.UUID, file_id: uuid.UUID) -> bytes:
        if type(file_id) is not uuid.UUID:
            raise ValueError("Identificador inválido.")
        path = self._folder(owner, create=False) / (file_id.hex + ".json")
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
        with os.fdopen(fd, "rb") as handle:
            info = os.fstat(handle.fileno())
            if (
                not stat.S_ISREG(info.st_mode)
                or stat.S_IMODE(info.st_mode) != 0o600
                or info.st_uid != os.getuid()
            ):
                raise PermissionError("Objeto armazenado não permitido.")
            raw = _read_bounded(handle)
            _validate(raw)
            return raw

    def delete(self, owner: uuid.UUID, file_id: uuid.UUID) -> None:
        if type(file_id) is not uuid.UUID:
            raise ValueError("Identificador inválido.")
        folder = self._folder(owner, create=False)
        (folder / (file_id.hex + ".json")).unlink()


if __name__ == "__main__":
    # Execução isolada: nunca lê arquivos do usuário, abre portas ou usa rede.
    from io import BytesIO

    with tempfile.TemporaryDirectory() as working:
        store = UploadStore(Path(working) / "records")
        identity = uuid.uuid4()
        data = b'{"title":"Demo","description":"Registro ficticio"}'
        receipt = store.save(identity, BytesIO(data), media_type="application/json")
        if store.read(identity, receipt.file_id) != data:
            raise RuntimeError("Falha de integridade no exemplo.")
        store.delete(identity, receipt.file_id)
        print("Demo local validada.")
