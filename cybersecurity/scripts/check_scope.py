#!/usr/bin/env python3
"""Local validation of declared authorized test scope. Does not authorize or run tests."""
import argparse
import json
import sys
if __package__:
    from .review_gate import load_record, valid_text
else:
    from review_gate import load_record, valid_text

def assess(record):
    if not isinstance(record, dict):
        return {"status": "invalid", "issues": ["registro não é objeto"]}
    issues = []
    for k in ("project", "owner", "version", "authorization_reference", "recovery_procedure"):
        if not valid_text(record.get(k)):
            issues.append(f"{k} ausente")
    if record.get("environment") not in ("local", "staging"):
        issues.append("ambiente não permitido")
    if record.get("synthetic_data_only") is not True:
        issues.append("uso exclusivamente sintético não confirmado")
    for key in ("allowed_targets", "excluded_targets", "allowed_operations", "stop_conditions", "test_accounts"):
        values = record.get(key)
        if not isinstance(values, list) or not all(valid_text(v) for v in values):
            issues.append(f"{key} inválido")
        elif key in ("allowed_targets", "allowed_operations", "stop_conditions", "excluded_targets") and not values:
            issues.append(f"{key} vazio")
    active = record.get("active_tests_authorized")
    if type(active) is not bool:
        issues.append("autorização de teste ativo não classificada")
    if active is True:
        if not record.get("test_accounts"):
            issues.append("contas de teste não registradas (ou indicar explicitamente que não se aplicam)")
        limits = record.get("load_limits")
        if not isinstance(limits, dict) or any(type(limits.get(k)) is not int or limits[k] <= 0
                                               for k in ("requests", "concurrency")):
            issues.append("limites positivos de carga não definidos")
        elif limits["concurrency"] > limits["requests"]:
            issues.append("concorrência excede total de operações")
    allowed = record.get("allowed_targets")
    excluded = record.get("excluded_targets")
    if isinstance(allowed, list) and isinstance(excluded, list) and all(isinstance(x, str) for x in allowed + excluded):
        permitted = {x.casefold().strip() for x in allowed}
        denied = {x.casefold().strip() for x in excluded}
        reserved = {"production", "third-party"}
        if permitted & denied:
            issues.append("alvo aparece como permitido e excluído")
        if permitted & reserved:
            issues.append("categoria reservada e proibida consta nos alvos permitidos")
        if not reserved <= denied:
            issues.append("exclusões reservadas production e third-party devem estar presentes")
    status = "incomplete" if issues else "declared_active_scope" if active else "read_only_scope"
    return {"status": status, "issues": issues, "limitation": "Não verifica identidade, autorização real, destino de rede ou correspondência semântica; não concede permissão."}

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("file")
    args = p.parse_args()
    try:
        result = assess(load_record(args.file))
    except (OSError, ValueError, TypeError, RecursionError):
        print('{"status":"invalid","issues":["arquivo indisponível ou inválido"]}')
        return 2
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["status"] in ("declared_active_scope", "read_only_scope") else 1

if __name__ == "__main__":
    sys.exit(main())
