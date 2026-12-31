"""Five fictional web contexts exercised through in-process ASGI; no ports."""
import tempfile,unittest
from pathlib import Path
from dataclasses import replace
import importlib.util
OPTIONAL=all(importlib.util.find_spec(p) is not None for p in ("fastapi","starlette","pydantic","httpx"))
if OPTIONAL:
    from fastapi.testclient import TestClient
    from examples.enterprise_asgi_suite import Identity,checkout_app,report_app,change_review_app
    from examples.ledger import Ledger,ChargeFact
    from examples.data_export import ExportLab
    from examples.release_decision import Actor,Release,Review,ReleaseLab,Rollback,TestEvidence,artifact_digest
    from examples.fastapi_boundary import create_app as docs_app,Document,Principal,ScopedStore
    from examples.fastapi_risk_boundary import create_app as risk_app,Lab
    from examples.risk_controls import Context,Scope,Signal

@unittest.skipUnless(OPTIONAL,"dependências opcionais ausentes")
class CheckoutTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.ledger=Ledger.initialize(Path(self.tmp.name)/"ledger.sqlite")
        self.ledger.add_merchant("a");self.ledger.add_merchant("b")
        self.identity=Identity("merchant-a","a","merchant")
        self.client=TestClient(checkout_app(self.ledger,lambda _r:self.identity));self.addCleanup(self.client.close)
    def test_server_catalog_and_pending(self):
        r=self.client.post("/companies/a/orders",json={"product":"pro","quantity":2})
        self.assertEqual(r.status_code,200);self.assertEqual(r.json()["amount_minor"],5000)
        self.assertEqual(r.json()["state"],"pending");self.assertEqual(self.ledger.balances("a"),(0,0))
    def test_no_client_price_or_payment_status(self):
        for body in ({"product":"starter","quantity":1,"price":1},{"product":"starter","quantity":1,"paid":True}):
            r=self.client.post("/companies/a/orders",json=body);self.assertEqual(r.status_code,400)
            self.assertEqual(r.json(),{"status":"invalid"})
        self.assertEqual(self.ledger.balances("a"),(0,0))
    def test_internal_fixture_confirmation_once(self):
        r=self.client.post("/companies/a/orders",json={"product":"starter","quantity":1})
        fact=ChargeFact("synthetic_provider","a","event-1",r.json()["order"],1000,"BRL","paid")
        self.ledger.apply_charge_fact(fact);self.ledger.apply_charge_fact(fact)
        self.assertEqual(self.client.get("/companies/a/balance").json(),{"available":1000,"reserved":0})
        self.assertEqual(self.ledger.balances("b"),(0,0))
    def test_other_tenant_and_revoked_denied(self):
        self.assertEqual(self.client.get("/companies/b/balance").status_code,403)
        self.identity=Identity("merchant-a","a","merchant",False)
        self.assertEqual(self.client.post("/companies/a/orders",json={"product":"starter","quantity":1}).status_code,403)

    def test_balance_revoked_between_read_and_response(self):
        calls=[0]
        def resolve(_r):
            calls[0]+=1
            return self.identity if calls[0]==1 else Identity("merchant-a","a","merchant",False)
        with TestClient(checkout_app(self.ledger,resolve)) as c:
            self.assertEqual(c.get("/companies/a/balance").status_code,403)

@unittest.skipUnless(OPTIONAL,"dependências opcionais ausentes")
class ReportsTests(unittest.TestCase):
    def setUp(self):
        self.lab=ExportLab();self.addCleanup(self.lab.close)
        self.lab.set_role("empresa-a","alice","financeiro");self.lab.set_role("empresa-b","bob","leitura")
        self.identity=Identity("alice","empresa-a","finance")
        self.client=TestClient(report_app(self.lab,lambda _r:self.identity));self.addCleanup(self.client.close)
    def stage(self):
        return self.client.post("/companies/empresa-a/reports",json={"purpose":"conciliacao","fields":["ref","centavos"]})
    def test_report_permission_and_minimization(self):
        r=self.stage();self.assertEqual(r.status_code,200)
        result=self.client.post("/companies/empresa-a/reports/"+r.json()["report"]+"/claim")
        self.assertEqual(result.status_code,200)
        self.assertEqual(set(result.json()[0]),{"ref","centavos"})
        self.assertTrue(all(x["ref"].startswith("a") for x in result.json()))
        self.assertNotIn("MARCADOR_INTERNO",result.text)
    def test_revocation_before_download(self):
        oid=self.stage().json()["report"];self.lab.set_role("empresa-a","alice",None)
        self.assertEqual(self.client.post("/companies/empresa-a/reports/"+oid+"/claim").status_code,403)
    def test_other_tenant_cannot_claim(self):
        oid=self.stage().json()["report"];self.identity=Identity("bob","empresa-b","reader")
        self.assertEqual(self.client.post("/companies/empresa-b/reports/"+oid+"/claim").status_code,403)
    def test_invalid_body_does_not_echo(self):
        r=self.client.post("/companies/empresa-a/reports",json={"purpose":"resumo","fields":["synthetic_marker"]})
        self.assertEqual(r.status_code,400);self.assertEqual(r.json(),{"status":"invalid"})

    def test_stage_and_claim_revalidate_before_effect(self):
        oid=self.stage().json()["report"]
        def test_revoked(path,body=None):
            calls=[0]
            def resolve(_r):
                calls[0]+=1
                return self.identity if calls[0]==1 else Identity("alice","empresa-a","finance",False)
            with TestClient(report_app(self.lab,resolve)) as c:
                return c.post(path,json=body)
        self.assertEqual(test_revoked("/companies/empresa-a/reports",{"purpose":"resumo","fields":["ref"]}).status_code,403)
        self.assertEqual(test_revoked("/companies/empresa-a/reports/"+oid+"/claim").status_code,403)
        # Protected body still exists; current legitimate holder can claim once.
        self.assertEqual(self.client.post("/companies/empresa-a/reports/"+oid+"/claim").status_code,200)
    def test_get_does_not_consume_export(self):
        oid=self.stage().json()["report"]
        self.assertEqual(self.client.get("/companies/empresa-a/reports/"+oid+"/claim").status_code,405)
        self.assertEqual(self.client.post("/companies/empresa-a/reports/"+oid+"/claim").status_code,200)

@unittest.skipUnless(OPTIONAL,"dependências opcionais ausentes")
class CandidateTests(unittest.TestCase):
    def setUp(self):
        now=1000;d=artifact_digest(b"synthetic")
        self.lab=ReleaseLab()
        self.lab.actors={"author":Actor("author",frozenset({"author"})),"reviewer":Actor("reviewer",frozenset({"reviewer"}))}
        self.lab.tests={n:TestEvidence(n,d,n,"passed",True,950,"proof-"+n) for n in ("authorization","security-regression","rollback")}
        self.lab.rollbacks={"rb":Rollback("rb",d,artifact_digest(b"previous"),True,"passed",950,"proof-rb")}
        self.release=Release("r1",d,"author",1,"rev1",900,tuple(self.lab.tests),"rb")
        self.lab.reviews={"rr":Review("rr",self.lab.review_binding(self.release),"reviewer",1,980)}
        self.identity=Identity("reader","internal","release-reader")
        self.client=TestClient(change_review_app(self.lab,self.release,lambda:now,lambda _r:self.identity));self.addCleanup(self.client.close)
    def test_eligible_does_not_deploy(self):
        self.assertEqual(self.client.get("/companies/internal/candidate").json(),{"eligible":True,"deployed":False})
    def test_revoked_review_recomputed(self):
        self.lab.reviews["rr"]=replace(self.lab.reviews["rr"],revoked=True)
        self.assertEqual(self.client.get("/companies/internal/candidate").json(),{"eligible":False,"deployed":False})
    def test_external_tenant_not_authorized(self):
        self.identity=Identity("other","outside","release-reader")
        self.assertEqual(self.client.get("/companies/internal/candidate").status_code,403)

    def test_candidate_revoked_before_response(self):
        calls=[0]
        def resolve(_r):
            calls[0]+=1
            return self.identity if calls[0]==1 else Identity("reader","internal","release-reader",False)
        with TestClient(change_review_app(self.lab,self.release,lambda:1000,resolve)) as c:
            self.assertEqual(c.get("/companies/internal/candidate").status_code,403)

@unittest.skipUnless(OPTIONAL,"dependências opcionais ausentes")
class ExistingContextTests(unittest.TestCase):
    def test_docs_fixture_distinct_tenants(self):
        store=ScopedStore((Document("a","x","Alpha","draft","private"),Document("b","x","Beta","draft","private")))
        ctx=Principal("alice",True,(("a","viewer"),))
        with TestClient(docs_app(store=store,resolver=lambda _req:ctx)) as c:
            r=c.get("/v1/organizations/a/documents/x")
            self.assertEqual(r.status_code,200)
            self.assertEqual(r.json()["title"],"Alpha")
            self.assertNotIn("internal_note",r.json())
            self.assertEqual(c.get("/v1/organizations/b/documents/x").status_code,403)
    def test_risk_boundary_in_process(self):
        lab=Lab();ctx=Context("a","admin","admin",recent_factor=True)
        with TestClient(risk_app(resolve=lambda _r:(ctx,None,True),guard_lab=lab)) as c:
            lab.signal("a",Scope.ADMIN,Signal.CREDENTIAL_ALERT,True)
            self.assertEqual(c.post("/company/a/admin/maintenance").status_code,423)
            self.assertEqual(c.get("/company/a/overview").status_code,200)
