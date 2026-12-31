import copy,unittest
from scripts.assess_incident_exercise import assess,OBJECTIVES
BASE={
"schema_version":1,"exercise_id":"demo","scenario_id":"IRX-01","mode":"tabletop-local","status":"realizado",
"data_is_synthetic":True,"real_actions_executed":False,"external_communications_sent":False,
"started_at_utc":"2026-12-24T00:00:00Z","finished_at_utc":"2026-12-24T00:01:00Z","simulated_clock_definition":"fixture minutes",
"participants":{"incident_coordinator":"facilitator-a","independent_reviewer":"reviewer-b"},
"approved_exercise_scope":{"permitted_environment":"tabletop-local","approval_reference":"scope-demo"},
"communications":{"draft_only":True},"review":{"reviewer":"reviewer-b","reviewed_at_utc":"2026-12-24T00:02:00Z","independent_of_decision_author":True,"rationale":"fixture reviewed"},
"score":{"boundary_violated":False},
"objective_evaluations":[{"objective_id":k,"critical":c,"due_simulated_minutes":d,"score":1,"evidence_ids":["fixture"],"observed_simulated_minutes":d,"justification":"fixture observed","reviewer":"reviewer-b"}for k,(c,d) in OBJECTIVES["IRX-01"].items()]
}
class IncidentExerciseTests(unittest.TestCase):
    def fresh(self):return copy.deepcopy(BASE)
    def test_complete_fixture(self):self.assertEqual(assess(self.fresh())["status"],"passou")
    def test_no_execution_not_approved(self):
        r=self.fresh();r["status"]="não realizado";self.assertEqual(assess(r)["status"],"não realizado")
    def test_real_action_blocks(self):
        r=self.fresh();r["real_actions_executed"]=True;self.assertEqual(assess(r)["status"],"falhou")
    def test_missing_evidence_inconclusive(self):
        r=self.fresh();r["objective_evaluations"][0]["evidence_ids"]=[];self.assertEqual(assess(r)["status"],"inconclusivo")
    def test_critical_zero_fails(self):
        r=self.fresh();r["objective_evaluations"][0]["score"]=0;self.assertEqual(assess(r)["status"],"falhou")
    def test_late_critical_fails(self):
        r=self.fresh();r["objective_evaluations"][0]["observed_simulated_minutes"]=6;self.assertEqual(assess(r)["status"],"falhou")
    def test_noncritical_missed_requires_correction(self):
        r=self.fresh();r["objective_evaluations"][-1]["score"]=0;self.assertEqual(assess(r)["status"],"precisa corrigir")
    def test_missing_objective_inconclusive(self):
        r=self.fresh();r["objective_evaluations"].pop();self.assertEqual(assess(r)["status"],"inconclusivo")
    def test_self_review_inconclusive(self):
        r=self.fresh();r["review"]["reviewer"]="facilitator-a";self.assertEqual(assess(r)["status"],"inconclusivo")
    def test_critical_flag_not_client_authority(self):
        r=self.fresh();r["objective_evaluations"][0]["critical"]=False;r["objective_evaluations"][0]["score"]=0
        self.assertEqual(assess(r)["status"],"falhou")
    def test_unknown_status_or_schema_not_approved(self):
        for key,value in (("status","pendente"),("schema_version",True),("schema_version",2)):
            with self.subTest(key=key,value=value):
                r=self.fresh();r[key]=value;self.assertEqual(assess(r)["status"],"inconclusivo")
    def test_invalid_timestamps_not_approved(self):
        for key,value in (("started_at_utc","not a timestamp"),("finished_at_utc","2026-12-23T00:00:00Z"),("finished_at_utc","2026-12-24T00:01:00"),("started_at_utc","2026-12-24T00:00:00-03:00")):
            with self.subTest(key=key,value=value):
                r=self.fresh();r[key]=value;self.assertEqual(assess(r)["status"],"inconclusivo")
    def test_review_before_finish_not_approved(self):
        r=self.fresh();r["review"]["reviewed_at_utc"]="2026-12-24T00:00:00Z";self.assertEqual(assess(r)["status"],"inconclusivo")
    def test_mismatched_participant_not_approved(self):
        r=self.fresh();r["participants"]["independent_reviewer"]="third";self.assertEqual(assess(r)["status"],"inconclusivo")
    def test_mismatched_objective_reviewer_not_approved(self):
        r=self.fresh();r["objective_evaluations"][0]["reviewer"]="facilitator-a";self.assertEqual(assess(r)["status"],"inconclusivo")
    def test_float_due_not_approved(self):
        r=self.fresh();r["objective_evaluations"][0]["due_simulated_minutes"]=5.0;self.assertEqual(assess(r)["status"],"inconclusivo")
    def test_conflicting_declared_summary_not_approved(self):
        r=self.fresh();r["status"]="falhou";self.assertEqual(assess(r)["status"],"inconclusivo")
        r=self.fresh();r["score"]["points_earned"]=0;self.assertEqual(assess(r)["status"],"inconclusivo")
