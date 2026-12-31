#!/usr/bin/env python3
"""Check completeness/consistency of a declared synthetic or sanitized web inventory."""
import argparse
import json
import sys
if __package__:
    from .review_gate import load_record, valid_text
else:
    from review_gate import load_record, valid_text

KNOWN_METHODS = {"GET", "POST", "PUT", "PATCH", "DELETE", "HEAD", "OPTIONS", "EVENT", "JOB"}
CLASSES = {"public", "authenticated", "admin", "service"}
RISK = {"normal", "sensitive", "financial"}

def assess(data):
    if not isinstance(data, dict):
        return {"status":"incomplete", "issues":["inventário inválido"]}
    errors = []
    for field in ("project", "version", "environment"):
        if not valid_text(data.get(field)):
            errors.append(f"{field}: ausente")
    def indexed(key):
        seq = data.get(key)
        if not isinstance(seq, list) or (key == "components" and not seq):
            errors.append(f"{key}: lista inválida/vazia")
            return {}
        index = {}
        for i, o in enumerate(seq):
            if not isinstance(o, dict) or not valid_text(o.get("id")):
                errors.append(f"{key}[{i}]: ID inválido")
                continue
            if o["id"] in index:
                errors.append(f"{key}[{i}]: ID duplicado")
                continue
            index[o["id"]] = o
        return index
    comp = indexed("components")
    routes = indexed("operations")
    stores = indexed("stores")
    identities = indexed("identities")
    flows = indexed("flows")
    if not routes:
        errors.append("sem operações mapeadas")
    if not flows:
        errors.append("sem fronteiras mapeadas")
    def member(obj, field, options, prefix):
        v = obj.get(field)
        if not isinstance(v, str) or v not in options:
            errors.append(f"{prefix}: {field} ausente ou inválido")
            return False
        return True
    for i,c in enumerate(comp.values()):
        for key in ("type","owner","trust_zone","version"):
            if not valid_text(c.get(key)):
                errors.append(f"components[{i}]: {key} ausente")
    for i,s in enumerate(stores.values()):
        for key in ("owner","data_class","retention_ref","backup_ref"):
            if not valid_text(s.get(key)):
                errors.append(f"stores[{i}]: {key} ausente (ou não aplicável justificado)")
        if s.get("data_class") not in ("public","internal","personal","financial","sensitive"):
            errors.append(f"stores[{i}]: classificação inválida")
    for i,o in enumerate(identities.values()):
        for key in ("owner","privilege_ref","revocation_ref"):
            if not valid_text(o.get(key)):
                errors.append(f"identities[{i}]: {key} ausente")
    pairs = set()
    mapped = set()
    for i,o in enumerate(routes.values()):
        p = f"operations[{i}]"
        comp_ok = member(o,"component",comp,p)
        method_ok = member(o,"method",KNOWN_METHODS,p)
        class_ok = member(o,"access",CLASSES,p)
        risk_ok = member(o,"risk",RISK,p)
        for key in ("resource","owner","path","failure_behavior","test_ref","policy_ref"):
            if not valid_text(o.get(key)):
                errors.append(f"{p}: {key} ausente")
        if comp_ok and method_ok and isinstance(o.get("path"),str):
            pair = (o["component"],o["method"],o["path"])
            if pair in pairs:
                errors.append(f"{p}: operação duplicada")
            pairs.add(pair)
        if class_ok and o["access"] == "public":
            if not valid_text(o.get("public_reason")):
                errors.append(f"{p}: exposição pública sem justificativa")
            if risk_ok and o["risk"] == "financial":
                errors.append(f"{p}: operação financeira protegida não pode ser classificada pública")
        elif class_ok:
            if o.get("server_authorization") is not True:
                errors.append(f"{p}: autorização no servidor não declarada")
            member(o,"identity",identities,p)
        if type(o.get("tenant_scoped")) is not bool:
            errors.append(f"{p}: escopo de tenant indefinido")
        elif o["tenant_scoped"] and not valid_text(o.get("tenant_binding_ref")):
            errors.append(f"{p}: vínculo de tenant ausente")
        elif o["tenant_scoped"] is False:
            if valid_text(o.get("tenant_binding_ref")):
                errors.append(f"{p}: vínculo de tenant contraditório")
            if class_ok and o["access"] != "public" and not valid_text(o.get("non_tenant_reason")):
                errors.append(f"{p}: escopo protegido sem tenant requer justificativa")
        if class_ok and o["access"] in ("admin","service") and not valid_text(o.get("privilege_ref")):
            errors.append(f"{p}: privilégio específico não registrado")
        if risk_ok and o["risk"] in ("sensitive","financial"):
            if not valid_text(o.get("audit_ref")):
                errors.append(f"{p}: auditoria da ação crítica não registrada")
            if o["risk"] == "financial" and not valid_text(o.get("invariant_ref")):
                errors.append(f"{p}: invariante financeira não registrada")
        # If single-tenant or public genuinely has no store, [] is allowed and must be explained in inventory.
        refs = o.get("stores")
        if not isinstance(refs,list) or not all(isinstance(x,str) and x in stores for x in refs):
            errors.append(f"{p}: armazenamento não referenciado corretamente")
        elif not refs and not valid_text(o.get("no_store_reason")):
            errors.append(f"{p}: operação sem armazenamento requer justificativa")
    for i,f in enumerate(flows.values()):
        p = f"flows[{i}]"
        if member(f,"operation",routes,p):
            mapped.add(f["operation"])
            op = routes[f["operation"]]
            component_id = op.get("component")
            if isinstance(component_id, str) and component_id in comp:
                zone = comp[component_id].get("trust_zone")
                if f.get("destination_zone") != zone and not valid_text(f.get("alternate_boundary_reason")):
                    errors.append(f"{p}: destino diverge da zona do componente sem justificativa")
        for key in ("origin_zone","destination_zone","initiator","input_class","decision","failure_behavior"):
            if not valid_text(f.get(key)):
                errors.append(f"{p}: {key} ausente")
    if set(routes) - mapped:
        errors.append("operação sem fluxo de confiança correspondente")
    return {"status":"incomplete" if errors else "declaration_complete", "issues":errors,
            "counts":{"components":len(comp),"operations":len(routes),"stores":len(stores),"identities":len(identities),"flows":len(flows)},
            "limitation":"Somente inventário declarado; não deriva rotas do código nem atesta controles reais. Comparar contra registradores, proxy, workers e deploy."}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("file",help="JSON sanitizado local")
    args=p.parse_args()
    try:
        result=assess(load_record(args.file))
    except (TypeError,ValueError,OSError,RecursionError):
        print('{"status":"incomplete","issues":["arquivo indisponível ou inválido"]}')
        return 2
    print(json.dumps(result,ensure_ascii=False,indent=2))
    return 0 if result["status"]=="declaration_complete" else 1

if __name__=="__main__":
    sys.exit(main())
