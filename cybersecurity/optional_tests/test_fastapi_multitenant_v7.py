"""In-process HTTP requests + actual local SQLite/cache/queue/private files."""
import tempfile,unittest
from pathlib import Path
from fastapi.testclient import TestClient
from examples.lumen_books_v7 import Books,Actor
from examples.lumen_books_asgi_v7 import create_app,verified_actor
N=Actor("north","jules");S=Actor("south","jules");NA=Actor("north","owner");NV=Actor("north","reader");NS=Actor("north","sam")
class MultiTenantASGITests(unittest.TestCase):
 def setUp(self):
  t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup)
  p=Path(t.name);self.books=Books(p/"local.sqlite",p/"private");self.books.seed()
 def client(self,actor=None):
  app=create_app(self.books)
  if actor is not None:app.dependency_overrides[verified_actor]=lambda:actor
  cli=TestClient(app);self.addCleanup(cli.close);return cli
 def artifact(self,actor=N):
  c=self.client(actor);response=c.post("/exports");self.assertEqual(response.status_code,200)
  job=response.json()["job"];self.books.process_next()
  result=c.get(f"/exports/{job}").json();self.assertEqual(result["status"],"done")
  return job,result["artifact"]
 def test_default_identity_denied(self):self.assertEqual(self.client().get("/balance").status_code,401)
 def test_two_tenants_same_invoice_cache(self):
  a=self.client(N);b=self.client(S)
  x=a.get("/invoices/1").json();y=b.get("/invoices/1").json()
  self.assertNotEqual(x,y);self.assertEqual(a.get("/invoices/1").json(),x);self.assertEqual(b.get("/invoices/1").json(),y)
 def test_cache_hit_after_revocation_denied(self):
  a=self.client(N);self.assertEqual(a.get("/invoices/1").status_code,200)
  self.assertEqual(self.client(NA).patch("/members/jules",json={"role":"finance","active":False}).status_code,200)
  self.assertEqual(a.get("/invoices/1").status_code,403)
 def test_overview_db_scope(self):
  a=self.client(N).get("/overview").json();b=self.client(S).get("/overview").json()
  self.assertNotEqual(a["invoice_credits"],b["invoice_credits"])
 def test_nonfinancial_member_denied(self):
  v=self.client(NV);self.assertEqual(v.get("/balance").status_code,403)
  self.assertEqual(v.post("/payouts",json={"request_key":"demo","credits":10}).status_code,403)
 def test_payout_repeat_and_conflicting_intent(self):
  a=self.client(N);before=a.get("/balance").json()
  p={"request_key":"demo","credits":10}
  self.assertEqual(a.post("/payouts",json=p).json(),a.post("/payouts",json=p).json())
  self.assertEqual(a.post("/payouts",json={**p,"credits":11}).status_code,409)
  self.assertEqual(a.get("/balance").json()["available"],before["available"]-10)
 def test_payment_extra_tenant_cannot_override_context(self):
  a=self.client(N);r=a.post("/payouts",json={"request_key":"demo","credits":10,"tenant":"south"})
  self.assertEqual(r.status_code,422)
 def test_provider_repeat_and_other_tenant_isolated(self):
  a=self.client(N);b=self.client(S);p={"request_key":"same","credits":20}
  x=a.post("/payouts",json=p).json();y=b.post("/payouts",json=p).json();self.assertEqual(x["provider_ref"],y["provider_ref"])
  before=b.get("/balance").json()
  self.books.provider_notice("north",x["provider_ref"],"settled");self.books.provider_notice("north",x["provider_ref"],"settled")
  self.assertEqual(b.get("/balance").json(),before)
  self.assertTrue(all(x["net"]==0 and x["lines"]==2 for x in a.get("/transfers").json()))
 def test_export_scope_and_file_delivery(self):
  job,artifact=self.artifact();a=self.client(N)
  r=a.get(f"/artifacts/{artifact}");self.assertEqual(r.status_code,200);self.assertEqual(r.headers["cache-control"],"private, no-store")
  self.assertEqual(self.client(S).get(f"/exports/{job}").status_code,404)
  self.assertEqual(self.client(S).get(f"/artifacts/{artifact}").status_code,404)
  self.assertEqual(self.client(NS).get(f"/artifacts/{artifact}").status_code,404)
 def test_export_current_role_at_delivery(self):
  job,artifact=self.artifact();a=self.client(N)
  self.assertEqual(self.client(NA).patch("/members/jules",json={"role":"viewer"}).status_code,200)
  self.assertEqual(a.get(f"/artifacts/{artifact}").status_code,403)
 def test_worker_rechecks_role_after_enqueue(self):
  a=self.client(N);job=a.post("/exports").json()["job"]
  self.client(NA).patch("/members/jules",json={"role":"viewer"});self.books.process_next()
  self.client(NA).patch("/members/jules",json={"role":"finance"})
  r=a.get(f"/exports/{job}").json();self.assertEqual(r["status"],"failed");self.assertIsNone(r["artifact"])
 def test_no_public_worker_or_provider_endpoint(self):
  a=self.client(N);self.assertEqual(a.post("/worker").status_code,404)
  self.assertEqual(a.post("/provider_notice").status_code,404)
 def test_two_tenant_queued_exports_keep_delivery_isolated(self):
  a=self.client(N);b=self.client(S)
  aj=a.post("/exports").json()["job"];bj=b.post("/exports").json()["job"]
  self.books.process_next();self.books.process_next()
  aa=a.get(f"/exports/{aj}").json()["artifact"];ba=b.get(f"/exports/{bj}").json()["artifact"]
  self.assertNotEqual(aa,ba)
  x=a.get(f"/artifacts/{aa}");y=b.get(f"/artifacts/{ba}")
  self.assertEqual((x.status_code,y.status_code),(200,200));self.assertNotEqual(x.content,y.content)
  self.assertEqual(a.get(f"/artifacts/{ba}").status_code,404);self.assertEqual(b.get(f"/artifacts/{aa}").status_code,404)
 def test_parallel_http_retries_same_intent(self):
  from concurrent.futures import ThreadPoolExecutor
  from threading import Barrier
  a=self.client(N);b=self.client(N);initial=a.get("/balance").json()["available"];gate=Barrier(2)
  def submit(c):
   gate.wait(timeout=5)
   return c.post("/payouts",json={"request_key":"concurrent","credits":20})
  with ThreadPoolExecutor(max_workers=2) as pool:
   f=pool.submit(submit,a);g=pool.submit(submit,b);x=f.result(timeout=10);y=g.result(timeout=10)
  self.assertEqual((x.status_code,y.status_code),(200,200));self.assertEqual(x.json(),y.json())
  self.assertEqual(a.get("/balance").json()["available"],initial-20)
 def test_export_api_rejects_foreign_queue_context(self):
  a=self.client(N)
  r=a.post("/exports",json={"tenant":"south","member":"owner"})
  self.assertEqual(r.status_code,422)
  self.assertIsNone(self.books.process_next())
 def test_sensitive_gets_and_errors_not_shareable(self):
  a=self.client(N)
  for r in (a.get("/invoices/1"),a.get("/balance"),a.get("/overview"),self.client().get("/balance")):
   self.assertEqual(r.headers["cache-control"],"private, no-store")
 def test_missing_private_artifact_controlled_error(self):
  job,artifact=self.artifact()
  with self.books.db() as conn:
   row=conn.execute("SELECT filename FROM artifact WHERE id=?",(artifact,)).fetchone()
  (self.books.private_root/row["filename"]).unlink()
  r=self.client(N).get(f"/artifacts/{artifact}")
  self.assertEqual(r.status_code,503);self.assertEqual(r.json(),{"detail":"service unavailable"})
 def test_db_unavailable_maps_to_sanitized_noncacheable_error(self):
  import sqlite3
  from unittest.mock import patch
  with patch.object(self.books,"balance",side_effect=sqlite3.OperationalError("synthetic-private-diagnostic")):
   r=self.client(N).get("/balance")
  self.assertEqual(r.status_code,503)
  self.assertEqual(r.json(),{"detail":"service unavailable"})
  self.assertEqual(r.headers["cache-control"],"private, no-store")
