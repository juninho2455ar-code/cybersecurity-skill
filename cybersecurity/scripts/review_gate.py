#!/usr/bin/env python3
"""Evaluate a sanitized review record. Local JSON only; no proof of actual evidence."""
import argparse
import datetime as dt
import json
import os
import stat
import sys
from pathlib import Path

MAX_BYTES = 512 * 1024
SEVERITY = {"critica", "alta", "media", "baixa", "informativa"}
FINDING_STATES = {"hipotese", "confirmado", "corrigido", "verificado", "pendente", "nao_aplicavel"}

def valid_text(value):
    return isinstance(value, str) and bool(value.strip()) and value.lower().strip() not in {
        "preencher", "unknown", "n/a", "todo", "tbd", "pendente"
    }

def load_record(path):
    # Explicitly selected regular local file; don't follow a final symlink or block on FIFO.
    # Ancestor directories must be trusted and not modified concurrently.
    if not hasattr(os, "O_NOFOLLOW") or not hasattr(os, "O_NONBLOCK"):
        raise ValueError("plataforma sem verificação local suportada")
    before = os.lstat(path)
    if not stat.S_ISREG(before.st_mode) or before.st_size > MAX_BYTES:
        raise ValueError("arquivo inválido ou grande")
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | getattr(os, "O_CLOEXEC", 0))
    with os.fdopen(fd, "rb") as stream:
        info = os.fstat(stream.fileno())
        if (not stat.S_ISREG(info.st_mode) or info.st_size > MAX_BYTES
                or (before.st_dev, before.st_ino) != (info.st_dev, info.st_ino)):
            raise ValueError("arquivo mudou")
        raw = stream.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        raise ValueError("limite de arquivo")
    def unique(pairs):
        result = {}
        for k, v in pairs:
            if k in result:
                raise ValueError("chave JSON duplicada")
            result[k] = v
        return result
    return json.loads(raw, object_pairs_hook=unique, parse_constant=lambda _: (_ for _ in ()).throw(ValueError("constante inválida")))

def evaluate(record, today=None):
    """Return status, blockers and unknowns; no external access, no evidence contents echoed."""
    if not isinstance(record, dict):
        raise ValueError("registro deve ser objeto")
    today = today or dt.date.today()
    blockers, unknown, notes = [], [], []
    for k in ("scope_ref", "version", "environment", "inventory_ref", "coverage_ref", "architect"):
        if not valid_text(record.get(k)):
            unknown.append(f"campo ausente/incompleto: {k}")
    if record.get("environment") not in ("local", "staging"):
        blockers.append("ambiente fora do escopo de validação ativa")
    if record.get("synthetic_only") is not True or record.get("scope_authorized") is not True:
        blockers.append("escopo autorizado e dados sintéticos não confirmados")
    if record.get("secrets_in_artifacts") is True:
        blockers.append("segredos em artefatos")
    elif record.get("secrets_in_artifacts") is not False:
        unknown.append("inspeção de segredos não registrada")
    if record.get("sensitive_change") is True and not valid_text(record.get("rollback_ref")):
        blockers.append("mudança sensível sem referência de rollback")
    elif type(record.get("sensitive_change")) is not bool:
        unknown.append("sensibilidade da mudança não classificada")
    implementers = record.get("implementers")
    if not isinstance(implementers, list) or not implementers or not all(valid_text(x) for x in implementers):
        unknown.append("implementadores não identificados")
        implementers = []
    reviewer = record.get("reviewer")
    if not isinstance(reviewer, dict):
        unknown.append("revisão independente não registrada")
    else:
        name = reviewer.get("identity")
        if not valid_text(name) or not implementers or (
            valid_text(name) and name.casefold().strip() in {x.casefold().strip() for x in implementers}
        ):
            unknown.append("independência não demonstrada")
        if reviewer.get("version") != record.get("version") or not valid_text(reviewer.get("version")):
            unknown.append("versão revisada não coincide")
        if not valid_text(reviewer.get("evidence_ref")):
            unknown.append("evidência da revisão ausente")
        if reviewer.get("decision") == "blocked":
            blockers.append("revisor bloqueou")
        elif reviewer.get("decision") != "approved":
            unknown.append("parecer independente não concluído")
    def collection(key, required=True):
        items = record.get(key)
        if not isinstance(items, list) or (required and not items):
            unknown.append(f"coleção ausente ou inválida: {key}")
            return []
        if not all(isinstance(x, dict) for x in items):
            unknown.append(f"entrada inválida: {key}")
            return []
        return items
    controls = collection("controls")
    tests = collection("tests")
    findings = collection("findings", required=False)
    def index(items, kind):
        result = {}
        for i, v in enumerate(items):
            identifier = v.get("id")
            if not valid_text(identifier):
                unknown.append(f"{kind}[{i}]: ID ausente")
            elif identifier in result:
                blockers.append(f"{kind}[{i}]: ID duplicado")
            else:
                result[identifier] = v
        return result
    test_by_id = index(tests, "teste")
    control_by_id = index(controls, "controle")
    finding_by_id = index(findings, "achado")
    linked_required = set()
    for i, t in enumerate(tests):
        if type(t.get("required")) is not bool:
            unknown.append(f"teste[{i}]: obrigatoriedade não classificada")
        if t.get("status") not in ("passed", "failed", "not_run"):
            unknown.append(f"teste[{i}]: estado inválido")
        if t.get("required") is False and t.get("status") != "passed":
            if not valid_text(t.get("reason")):
                unknown.append(f"teste[{i}]: não obrigatório sem justificativa do resultado")
            else:
                notes.append(f"teste[{i}]: resultado opcional não aprovado, justificativa declarada")
        if t.get("status") == "failed" and t.get("required") is True:
            blockers.append(f"teste[{i}]: teste obrigatório falhou")
        if t.get("status") != "passed" and t.get("required") is True:
            unknown.append(f"teste[{i}]: execução obrigatória não aprovada")
        if t.get("status") == "passed" and (
            t.get("version") != record.get("version") or not valid_text(t.get("evidence_ref"))
        ):
            unknown.append(f"teste[{i}]: prova/versão ausente")
    for i, c in enumerate(controls):
        for k in ("owner", "requirement", "implementation"):
            if not valid_text(c.get(k)):
                unknown.append(f"controle[{i}]: {k} ausente")
        if type(c.get("applicable")) is not bool:
            unknown.append(f"controle[{i}]: aplicabilidade indefinida")
        elif not c["applicable"]:
            if c.get("status") == "failed":
                blockers.append(f"controle[{i}]: falha não pode ser marcada não aplicável")
            elif c.get("status") != "not_applicable":
                unknown.append(f"controle[{i}]: estado contraditório para não aplicável")
            if not valid_text(c.get("reason")):
                unknown.append(f"controle[{i}]: não aplicável sem motivo")
            continue
        if c.get("status") == "failed":
            blockers.append(f"controle[{i}]: falhou")
        elif c.get("status") != "verified":
            unknown.append(f"controle[{i}]: não verificado")
        if not valid_text(c.get("evidence_ref")):
            unknown.append(f"controle[{i}]: referência de evidência ausente")
        refs = c.get("test_ids")
        if not isinstance(refs, list) or not refs or not all(isinstance(x, str) for x in refs):
            unknown.append(f"controle[{i}]: referência de teste ausente")
        else:
            for ref in refs:
                t = test_by_id.get(ref)
                if t and t.get("required") is True:
                    linked_required.add(ref)
                if not t or t.get("status") != "passed" or t.get("version") != record.get("version") or not valid_text(t.get("evidence_ref")):
                    unknown.append(f"controle[{i}]: teste associado não demonstrado")
    for t in tests:
        if t.get("required") is True and (not isinstance(t.get("id"), str) or t["id"] not in linked_required):
            unknown.append("teste obrigatório sem vínculo a controle aplicável")
    for i, f in enumerate(findings):
        severity, status = f.get("severity"), f.get("status")
        if not isinstance(severity, str) or not isinstance(status, str) or severity not in SEVERITY or status not in FINDING_STATES:
            unknown.append(f"achado[{i}]: gravidade ou estado inválido")
            continue
        if not valid_text(f.get("severity_justification")) or not valid_text(f.get("residual_risk")):
            unknown.append(f"achado[{i}]: justificativa/risco residual ausente")
        if not isinstance(f.get("control_id"), str) or f.get("control_id") not in control_by_id:
            unknown.append(f"achado[{i}]: controle não vinculado")
        if status == "nao_aplicavel":
            if not valid_text(f.get("reason")):
                (blockers if severity in {"alta", "critica"} else unknown).append(f"achado[{i}]: não aplicável sem justificativa")
            continue
        if status == "verificado":
            refs = f.get("test_ids")
            valid_tests = isinstance(refs, list) and bool(refs) and all(
                isinstance(ref, str) and ref in test_by_id
                and test_by_id[ref].get("status") == "passed"
                and test_by_id[ref].get("version") == record.get("version")
                and valid_text(test_by_id[ref].get("evidence_ref"))
                for ref in refs)
            if not valid_text(f.get("evidence_ref")) or f.get("version") != record.get("version") or not valid_tests:
                (blockers if severity in {"alta", "critica"} else unknown).append(f"achado[{i}]: correção não demonstrada")
            continue
        if type(f.get("non_waivable")) is not bool:
            unknown.append(f"achado[{i}]: possibilidade de exceção não classificada")
        if severity in {"alta", "critica"} or f.get("non_waivable") is True:
            blockers.append(f"achado[{i}]: risco alto/crítico ou não excepcionável em aberto")
        elif severity in {"media", "baixa"}:
            ex = f.get("exception")
            valid = isinstance(ex, dict) and all(valid_text(ex.get(k)) for k in ("owner", "reason", "compensating_control", "expires", "authorization_ref", "reassessment"))
            if valid:
                try:
                    valid = dt.date.fromisoformat(ex["expires"]) >= today
                except ValueError:
                    valid = False
            if not valid:
                unknown.append(f"achado[{i}]: risco em aberto sem aceite válido")
            else:
                notes.append(f"achado[{i}]: aceite declarado, requer verificação do responsável")
    # Categories are metadata checks, not proof of correct test semantics.
    required_kinds = {"positive", "negative", "failure"}
    kinds = {t.get("kind") for t in tests if t.get("required") is True and t.get("status") == "passed" and isinstance(t.get("kind"), str) and isinstance(t.get("id"), str) and t["id"] in linked_required}
    if not required_kinds <= kinds:
        unknown.append("faltam testes positivos, negativos ou de falha obrigatórios")
    status = "blocked" if blockers else "indeterminate" if unknown else "approved_in_scope"
    return {"status": status, "blockers": blockers, "unknowns": unknown, "notes": notes,
            "counts": {"controls": len(control_by_id), "tests": len(test_by_id), "findings": len(finding_by_id)},
            "limitation": "Validação de metadados; não autentica evidência nem comprova proteção real."}

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("record", help="arquivo JSON sanitizado local")
    args = p.parse_args()
    try:
        result = evaluate(load_record(args.record))
    except (OSError, ValueError, TypeError, RecursionError):
        print('{"status":"indeterminate","error":"registro indisponível ou inválido"}')
        return 2
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return {"approved_in_scope": 0, "blocked": 1, "indeterminate": 2}[result["status"]]

if __name__ == "__main__":
    sys.exit(main())
