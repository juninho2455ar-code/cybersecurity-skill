#!/usr/bin/env python3
"""Pré-revisão offline de um manifesto SANITIZADO de evidências declaradas.

Python 3.10+, biblioteca padrão. Não inspeciona um host ou repo; não usa
rede, ambiente, shell ou dados reais. Não passa valores/caminhos à saída.
"""
from __future__ import annotations

import json
import os
import stat
import sys

MAX_BYTES = 64 * 1024
SCOPES = ("host", "containers", "ci")
# IDs da política e mensagens fixas: nunca interpolar conteúdo do manifesto.
# None significa que o item sempre precisa de uma declaração.
RULES = {
    "INF-01": (None, "Inventário e serviços necessários"),
    "INF-02": (None, "Entradas e exposição restritas"),
    "INF-03": (None, "Administração individual de privilégio mínimo"),
    "INF-04": ("host", "Identidade de processo e permissões mínimas"),
    "INF-05": ("host", "Manutenção e suporte de versões do host"),
    "INF-06": (None, "Separação de ambientes"),
    "INF-07": (None, "Limites de workloads efetivos"),
    "INF-08": (None, "Logs protegidos, relógio, retenção"),
    "INF-09": (None, "Backup e restauração exercitada"),
    "INF-10": ("containers", "Container sem privilégios excessivos"),
    "INF-11": ("containers", "Filesystem, volumes e saída de rede"),
    "INF-12": ("containers", "Perfis de isolamento apropriados"),
    "INF-13": ("containers", "Autoridade da plataforma segregada"),
    "INF-14": (None, "Comportamento seguro em falhas"),
    "SEC-01": (None, "Segredos ausentes de código e artefatos"),
    "SEC-02": (None, "Segredos mínimos segregados"),
    "SEC-03": (None, "Armazenamento e distribuição protegidos"),
    "SEC-04": (None, "Rotação e revogação de credenciais de máquina"),
    "SEC-05": (None, "Criptografia e chaves estabelecidas"),
    "SEC-06": (None, "Minimização e retenção de dados"),
    "SEC-07": (None, "Auditoria sem valores de segredos"),
    "SEC-08": ("ci", "CI sem credenciais reais para código não revisado"),
    "SUP-01": (None, "Manifesto e resolução de dependências"),
    "SUP-02": (None, "Inventário de componentes"),
    "SUP-03": (None, "Triagem datada de avisos"),
    "SUP-04": (None, "Revisão do código executado no build"),
    "SUP-05": ("ci", "Separação de jobs e confiança"),
    "SUP-06": ("ci", "Permissões de pipeline mínimas"),
    "SUP-07": (None, "Revisão obrigatória e regras de integração"),
    "SUP-08": ("ci", "Dependências de workflow imutáveis quando cabível"),
    "SUP-09": (None, "Gates adequados e não ignorados"),
    "SUP-10": (None, "Origem de artefatos rastreável"),
    "SUP-11": (None, "Plano de migração e reversão"),
    "SUP-12": (None, "Exceções com prazo e revisão"),
}


class InvalidManifest(ValueError):
    pass


def _object_pairs(items):
    obj = {}
    for key, value in items:
        if key in obj:
            raise InvalidManifest
        obj[key] = value
    return obj


def _invalid_constant(_value):
    raise InvalidManifest


def _tri_state(val):
    return val is None or type(val) is bool


def _exact_keys(obj, expected):
    return type(obj) is dict and set(obj) == set(expected)


def template():
    """Todos os campos são desconhecidos; deliberadamente não marca aprovado."""
    return {
        "schema": 1,
        "scope": {key: None for key in SCOPES},
        "facts": {rid: None for rid in RULES},
    }


def parse(data: bytes):
    if len(data) > MAX_BYTES:
        raise InvalidManifest
    try:
        obj = json.loads(
            data.decode("utf-8"),
            object_pairs_hook=_object_pairs,
            parse_constant=_invalid_constant,
        )
    except (ValueError, UnicodeError, RecursionError):
        raise InvalidManifest from None
    return validate(obj)


def validate(obj):
    if not _exact_keys(obj, ("schema", "scope", "facts")):
        raise InvalidManifest
    if type(obj["schema"]) is not int or obj["schema"] != 1:
        raise InvalidManifest
    scope, facts = obj["scope"], obj["facts"]
    if not _exact_keys(scope, SCOPES) or not _exact_keys(facts, RULES):
        raise InvalidManifest
    if not all(_tri_state(v) for v in scope.values()):
        raise InvalidManifest
    for rid, val in facts.items():
        if not _tri_state(val):
            raise InvalidManifest
        group = RULES[rid][0]
        if group is not None and scope[group] is not True and val is not None:
            # Não aceitar afirmações incompatíveis com escopo não demonstrado.
            raise InvalidManifest
    return obj


def evaluate(obj):
    obj = validate(obj)
    summary = dict.fromkeys(
        ("declared_ok", "declared_gap", "not_assessed", "not_applicable"), 0
    )
    rows = []
    for rid, (group, description) in RULES.items():
        value = obj["facts"][rid]
        if group is not None and obj["scope"][group] is False:
            status = "not_applicable"
        elif value is None:
            status = "not_assessed"
        elif value is False:
            status = "declared_gap"
        else:
            status = "declared_ok"
        summary[status] += 1
        rows.append({"control": rid, "description": description, "status": status})
    result = "declarations_pending"
    if not summary["declared_gap"] and not summary["not_assessed"]:
        result = "declarations_complete"
    return {
        "schema": 1,
        "result": result,
        "assurance": "Declaracoes de revisao; nao verifica a infraestrutura.",
        "summary": summary,
        "controls": rows,
    }


def read_manifest(path):
    """Somente arquivo regular local selecionado, máximo 64 KiB.

    Sem seguir symlink no último componente. Diretório ancestral deve
    ser confiável e não ser modificado concorrentemente por terceiros.
    """
    if not hasattr(os, "O_NOFOLLOW") or not hasattr(os, "O_NONBLOCK"):
        raise InvalidManifest  # sem tentar um fallback com garantias inferiores
    try:
        flags = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | getattr(os, "O_CLOEXEC", 0)
        before = os.lstat(path)
        if not stat.S_ISREG(before.st_mode) or before.st_size > MAX_BYTES:
            raise InvalidManifest
        fd = os.open(path, flags)
        with os.fdopen(fd, "rb") as handle:
            info = os.fstat(handle.fileno())
            if (not stat.S_ISREG(info.st_mode) or info.st_size > MAX_BYTES
                    or (before.st_dev, before.st_ino) != (info.st_dev, info.st_ino)):
                raise InvalidManifest
            data = handle.read(MAX_BYTES + 1)
    except (OSError, ValueError):
        raise InvalidManifest from None
    return parse(data)


def emit(value):
    print(json.dumps(value, ensure_ascii=False, indent=2))


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if argv == ["--template"]:
        emit(template())
        return 0
    if argv == ["--help"]:
        print("Uso: check_config.py --template | check_config.py --input ARQUIVO")
        print("Entrada: manifesto local sanitizado; Linux/macOS com O_NOFOLLOW.")
        print("Saída: 0 declarações completas; 1 lacuna/pendência; 2 entrada inválida.")
        return 0
    if len(argv) != 2 or argv[0] != "--input":
        emit({"result": "invalid_arguments", "error": "Use --help."})
        return 2
    try:
        report = evaluate(read_manifest(argv[1]))
    except (InvalidManifest, OSError, ValueError, RecursionError):
        emit({"result": "invalid_manifest", "error": "Formato, escopo ou arquivo invalido."})
        return 2
    emit(report)
    return 0 if report["result"] == "declarations_complete" else 1


if __name__ == "__main__":
    raise SystemExit(main())
