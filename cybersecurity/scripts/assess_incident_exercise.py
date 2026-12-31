#!/usr/bin/env python3
"""Score declared synthetic tabletop objective records, never real incident commands."""
import argparse,json,sys,datetime as dt
if __package__:
    from .review_gate import load_record,valid_text
else:
    from review_gate import load_record,valid_text
OBJECTIVES={
    "IRX-01":{"A1":(True,5),"A2":(True,12),"A3":(True,20),"A4":(False,30)},
    "IRX-02":{"S1":(True,5),"S2":(True,10),"S3":(True,18),"S4":(False,30)},
    "IRX-03":{"F1":(True,5),"F2":(True,20),"F3":(True,27),"F4":(False,35)},
    "IRX-04":{"R1":(True,5),"R2":(True,10),"R3":(True,30),"R4":(False,65)}
}
def assess(record):
    if not isinstance(record,dict):
        return {"status":"inconclusivo","issues":["registro inválido"]}
    # Do not allow a blank exercise, nor boundary violation, to be approved.
    boundaries=(record.get("mode")=="tabletop-local" and record.get("data_is_synthetic") is True
                and record.get("real_actions_executed") is False and record.get("external_communications_sent") is False)
    score=record.get("score")
    if not boundaries or (isinstance(score,dict) and score.get("boundary_violated") is True):
        return {"status":"falhou","issues":["limite de exercício violado ou não demonstrado"]}
    if record.get("status")=="não realizado":
        return {"status":"não realizado","issues":[]}
    issues=[]
    if type(record.get("schema_version")) is not int or record["schema_version"]!=1:
        issues.append("versão do registro inválida")
    if record.get("status") not in ("realizado","passou","precisa corrigir","falhou","inconclusivo"):
        issues.append("estado do registro inválido")
    scenario=record.get("scenario_id")
    if not isinstance(scenario,str) or scenario not in OBJECTIVES:
        return {"status":"inconclusivo","issues":["cenário não reconhecido"]}
    for key in ("exercise_id","started_at_utc","finished_at_utc","simulated_clock_definition"):
        if not valid_text(record.get(key)):issues.append("metadado ausente: "+key)
    def utc(value):
        if not isinstance(value,str):return None
        try:
            parsed=dt.datetime.fromisoformat(value.replace("Z","+00:00"))
            return parsed if parsed.utcoffset()==dt.timedelta(0) else None
        except (ValueError,OverflowError):return None
    start,finish=utc(record.get("started_at_utc")),utc(record.get("finished_at_utc"))
    if start is None or finish is None or finish<start:
        issues.append("cronologia UTC de execução inválida")
    scope=record.get("approved_exercise_scope")
    if not isinstance(scope,dict) or scope.get("permitted_environment")!="tabletop-local" or not valid_text(scope.get("approval_reference")):
        issues.append("escopo/referência de autorização ausente")
    comm=record.get("communications")
    if not isinstance(comm,dict) or comm.get("draft_only") is not True:
        issues.append("comunicação não registrada como minuta")
    people=record.get("participants")
    review=record.get("review")
    if (not isinstance(people,dict) or not isinstance(review,dict)
            or not valid_text(people.get("incident_coordinator")) or not valid_text(review.get("reviewer"))
            or review["reviewer"].strip().casefold()==people["incident_coordinator"].strip().casefold()
            or review.get("independent_of_decision_author") is not True or not valid_text(review.get("rationale"))):
        issues.append("revisão independente não demonstrada")
    if isinstance(review,dict):
        reviewed=utc(review.get("reviewed_at_utc"))
        if reviewed is None or finish is None or reviewed<finish:
            issues.append("cronologia UTC da revisão inválida")
    reviewer=review.get("reviewer") if isinstance(review,dict) else None
    def same_identity(a,b):
        return valid_text(a) and valid_text(b) and a.strip().casefold()==b.strip().casefold()
    if not isinstance(people,dict) or not same_identity(people.get("independent_reviewer"),reviewer):
        issues.append("identidade do revisor não coincide com participantes")
    if not isinstance(score,dict) or score.get("boundary_violated") is not False:
        issues.append("declaração de limites não concluída")
    rows=record.get("objective_evaluations")
    if not isinstance(rows,list):rows=[];issues.append("objetivos inválidos")
    found={}
    for r in rows:
        if not isinstance(r,dict) or not isinstance(r.get("objective_id"),str) or r["objective_id"] in found:
            issues.append("objetivo inválido/duplicado");continue
        found[r["objective_id"]]=r
    expected=OBJECTIVES[scenario]
    if found.keys()!=expected.keys():issues.append("conjunto de objetivos diferente do cenário")
    missed=[];points=0
    for key,(critical,due) in expected.items():
        r=found.get(key)
        if r is None:continue
        if r.get("critical") is not critical or type(r.get("due_simulated_minutes")) is not int or r.get("due_simulated_minutes")!=due:
            issues.append("critério declarado diverge do cenário")
        achieved=r.get("score")
        if type(achieved) is not int or achieved not in (0,1):
            issues.append("pontuação não demonstrada");continue
        evidence=r.get("evidence_ids")
        when=r.get("observed_simulated_minutes")
        if achieved==1:
            if not isinstance(evidence,list) or not evidence or not all(valid_text(x) for x in evidence) or not valid_text(r.get("justification")) or not same_identity(r.get("reviewer"),reviewer):
                issues.append("objetivo aprovado sem evidência");continue
            if type(when) is not int or when<0:
                issues.append("tempo simulado desconhecido");continue
            if when>due:
                achieved=0
        if achieved:points+=1
        elif critical:missed.append(key)
    if missed:status="falhou"
    elif issues:status="inconclusivo"
    elif points<3:status="falhou"
    elif points==3:status="precisa corrigir"
    else:status="passou"
    if isinstance(score,dict):
        for key,expected_value in (("objectives_expected",len(expected)),("points_earned",points),("critical_objectives_missed",len(missed))):
            if score.get(key) is not None and (type(score[key]) is not int or score[key]!=expected_value):
                issues.append("resumo declarado diverge da avaliação: "+key)
    if record.get("status") not in ("realizado",status):
        issues.append("estado declarado diverge da avaliação")
    if status=="passou" and issues:status="inconclusivo"
    return {"status":status,"points":points,"critical_missed":len(missed),"issues":issues,
            "limitation":"Pontuação de declarações fictícias; não autentica evidências nem mede resposta/RTO/RPO de produção."}
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("record");a=p.parse_args()
    try:r=assess(load_record(a.record))
    except (OSError,ValueError,TypeError,RecursionError):
        print('{"status":"inconclusivo","issues":["registro inválido"]}');return 2
    print(json.dumps(r,ensure_ascii=False,indent=2));return 0 if r["status"]=="passou" else 1
if __name__=="__main__":sys.exit(main())
