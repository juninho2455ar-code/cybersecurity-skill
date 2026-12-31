"""Gate didático offline de pequenos lotes ZIP de texto/JSON. Não extrai arquivos."""
from dataclasses import dataclass
from io import BytesIO
import json
import re
import stat
from zipfile import BadZipFile, ZipFile, ZIP_DEFLATED, ZIP_STORED
import zlib


MAX_ARCHIVE = 64 * 1024
MAX_MEMBER = 16 * 1024
MAX_TOTAL = 48 * 1024
MAX_FILES = 12
CHUNK = 4096
MAX_DEPTH = 4
SEGMENT = r"[a-z0-9][a-z0-9_-]{0,31}"
DIRECTORY = re.compile(SEGMENT, re.ASCII)
FILE = re.compile(SEGMENT + r"\.(txt|json)", re.ASCII)
RESERVED = {"con", "prn", "aux", "nul"} | {
    f"{prefix}{n}" for prefix in ("com", "lpt") for n in range(1, 10)
}


class ArchiveRejected(Exception):
    """Motivo estável, sem nome de arquivo, conteúdo ou exceção de parser."""
    def __init__(self, reason):
        self.reason = reason
        super().__init__(reason)


@dataclass(frozen=True)
class Member:
    name: str
    data: bytes


def _name_ok(name):
    parts = name.split("/")
    return (
        1 <= len(parts) <= MAX_DEPTH
        and all(DIRECTORY.fullmatch(p) is not None for p in parts[:-1])
        and FILE.fullmatch(parts[-1]) is not None
        and all(p.split(".")[0] not in RESERVED for p in parts)
    )


def _only_unique_keys(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ArchiveRejected("json_chave_repetida")
        obj[key] = value
    return obj


def _invalid_constant(_):
    raise ArchiveRejected("json_constante_invalida")


def _validate_text(name, data):
    try:
        text = data.decode("utf-8", errors="strict")
        if any((ord(c) < 32 and c not in "\r\n\t") or 127 <= ord(c) <= 159 for c in text):
            raise ArchiveRejected("texto_controle")
        if name.endswith(".json"):
            json.loads(text, object_pairs_hook=_only_unique_keys, parse_constant=_invalid_constant)
    except (UnicodeError, ValueError, RecursionError, OverflowError):
        raise ArchiveRejected("conteudo_invalido") from None


def _check_entries(infos):
    if not 1 <= len(infos) <= MAX_FILES:
        raise ArchiveRejected("quantidade")
    expanded = compressed = 0
    names = set()
    for info in infos:
        name = info.filename
        if info.orig_filename != name or not _name_ok(name):
            raise ArchiveRejected("nome")
        if name in names:
            raise ArchiveRejected("duplicado")
        names.add(name)
        # Bits Unix de tipo: sem tipo explícito ou arquivo regular apenas.
        # No formato DOS, aceitar somente arquivo normal, archive ou somente leitura.
        mode = (info.external_attr >> 16) & 0xFFFF
        if (info.create_system not in (0, 3) or stat.S_IFMT(mode) not in (0, stat.S_IFREG)
                or info.external_attr & 0xFFFF & ~0xA1 or info.is_dir()):
            raise ArchiveRejected("tipo")
        if info.compress_type not in (ZIP_STORED, ZIP_DEFLATED) or info.flag_bits & 1:
            raise ArchiveRejected("formato")
        # Perfil restrito: metadados opcionais de terceiros não são necessários.
        if info.extra or info.comment:
            raise ArchiveRejected("metadados")
        if not 0 <= info.file_size <= MAX_MEMBER or not 0 <= info.compress_size <= MAX_ARCHIVE:
            raise ArchiveRejected("tamanho_item")
        expanded += info.file_size
        compressed += info.compress_size
        if expanded > MAX_TOTAL or compressed > MAX_ARCHIVE:
            raise ArchiveRejected("tamanho_lote")


def validate_archive(blob):
    """Recebe bytes já limitados pelo adaptador. Retorna tupla imutável após validar todo o lote."""
    if type(blob) is not bytes or not 0 < len(blob) <= MAX_ARCHIVE:
        raise ArchiveRejected("tamanho_entrada")
    staged = []
    try:
        with BytesIO(blob) as source, ZipFile(source, "r") as archive:
            if archive.comment:
                raise ArchiveRejected("metadados")
            infos = archive.infolist()
            _check_entries(infos)
            remaining = MAX_TOTAL
            for info in infos:
                pieces = bytearray()
                with archive.open(info, "r") as member:
                    while True:
                        allowance = min(MAX_MEMBER - len(pieces), remaining)
                        chunk = member.read(min(CHUNK, allowance + 1))
                        if not chunk:
                            break
                        if len(chunk) > allowance:
                            raise ArchiveRejected("expansao")
                        pieces.extend(chunk)
                        remaining -= len(chunk)
                    if len(pieces) != info.file_size:
                        raise ArchiveRejected("tamanho_inconsistente")
                data = bytes(pieces)
                _validate_text(info.filename, data)
                staged.append(Member(info.filename, data))
        return tuple(staged)
    except (BadZipFile, RuntimeError, OSError, EOFError, NotImplementedError,
            zlib.error, ValueError, OverflowError):
        raise ArchiveRejected("zip_invalido") from None
    finally:
        # Limpeza lógica da lista em todos os caminhos. Não é apagamento físico da RAM.
        staged.clear()
