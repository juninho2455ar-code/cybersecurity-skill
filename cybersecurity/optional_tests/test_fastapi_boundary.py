"""Somente ASGI in-process, sem tráfego, identidades sintéticas."""
import unittest
import importlib.util

OPTIONAL = all(importlib.util.find_spec(p) is not None for p in ("fastapi", "starlette", "pydantic", "httpx"))
if OPTIONAL:
    from fastapi.testclient import TestClient
    from examples.fastapi_boundary import create_app, Document, Principal, ScopedStore

ORIGIN = "https://cybersecurity.example.test"
READ_A = "/v1/organizations/org-a/documents/doc-1"
READ_B = "/v1/organizations/org-b/documents/doc-1"

def principals():
    return {
        "fixture-viewer": Principal("actor-a", True, (("org-a", "viewer"),)),
        "fixture-reviewer": Principal("actor-review", True, (("org-a", "reviewer"),)),
        "fixture-b": Principal("actor-b", True, (("org-b", "owner"),)),
        "fixture-revoked": Principal("actor-revoked", False, (("org-a", "owner"),)),
    }

def documents():
    return (
        Document("org-a", "doc-1", "Documento A", "draft", "CANARIO-INTERNO-A"),
        Document("org-b", "doc-1", "Documento B", "draft", "CANARIO-INTERNO-B"),
    )

def hdr(ref="fixture-viewer", origin=None, **extra):
    result = {"X-Lab-Session": ref, **extra}
    if origin is not None:
        result["Origin"] = origin
    return result

@unittest.skipUnless(OPTIONAL, "dependências opcionais ausentes")
class FastAPIBoundaryTests(unittest.TestCase):
    def setUp(self):
        self.sessions = principals()
        self.break_session = False
        self.store = ScopedStore(documents())
        self.client = TestClient(create_app(self.store, self.resolve))

    def tearDown(self):
        self.client.close()

    def resolve(self, request):
        if self.break_session:
            raise RuntimeError("CANARIO-INTERNO-SESSAO")
        refs = request.headers.getlist("x-lab-session")
        return self.sessions.get(refs[0]) if len(refs) == 1 else None

    def private(self, response):
        self.assertEqual(response.headers["cache-control"], "private, no-store")
        self.assertNotIn("CANARIO-INTERNO", response.text)

    def patch(self, ref="fixture-reviewer", path=READ_A, body=None, origin=ORIGIN, client=None):
        return (client or self.client).patch(path + "/review",
            headers=hdr(ref, origin), json=body if body is not None else {"state": "reviewed"})

    def test_default_app_denies_without_real_adapter(self):
        with TestClient(create_app()) as c:
            for path, method in [(READ_A, "GET"), (READ_A+"/review", "PATCH")]:
                res = c.request(method, path, headers=hdr("fixture-reviewer", ORIGIN), json={"state": "reviewed"})
                self.assertEqual(res.status_code, 401); self.private(res)

    def test_actual_http_routing_and_projection(self):
        a = self.client.get(READ_A, headers=hdr())
        b = self.client.get(READ_B, headers=hdr("fixture-b"))
        self.assertEqual((a.status_code,b.status_code),(200,200))
        self.assertEqual(a.json(), {"tenant":"org-a","document_id":"doc-1","title":"Documento A","state":"draft"})
        self.assertEqual(b.json()["title"], "Documento B")
        self.private(a); self.private(b)

    def test_same_document_id_different_tenants(self):
        a = self.client.get(READ_B, headers=hdr("fixture-viewer"))
        b = self.client.get(READ_A, headers=hdr("fixture-b"))
        self.assertEqual((a.status_code,b.status_code),(403,403))
        self.private(a); self.private(b)

    def test_no_claims_from_headers_grant_access(self):
        response = self.client.get(READ_B, headers=hdr("fixture-viewer", **{"X-Role":"owner","X-Tenant":"org-b"}))
        self.assertEqual(response.status_code, 403); self.private(response)

    def test_missing_or_unknown_or_revoked_session(self):
        for header in [{}, hdr("fixture-unknown"), hdr("fixture-revoked")]:
            with self.subTest(header=header):
                response = self.client.get(READ_A, headers=header)
                self.assertEqual(response.status_code,401); self.private(response)
        response = self.patch(ref="fixture-revoked")
        self.assertEqual(response.status_code,401); self.assertEqual(self.store.commits,0)

    def test_roles_and_tenants_prevent_mutation(self):
        for ref,path in [("fixture-viewer", READ_A),("fixture-reviewer", READ_B),("fixture-b", READ_A)]:
            with self.subTest(ref=ref,path=path):
                response = self.patch(ref,path)
                self.assertEqual(response.status_code,403); self.private(response)
        self.assertEqual(self.store.commits,0)
        self.assertEqual(self.store.read("org-b","doc-1").state,"draft")

    def test_valid_workflow_state_transition(self):
        first = self.patch()
        self.assertEqual(first.status_code,200); self.assertEqual(first.json()["state"],"reviewed")
        self.assertEqual(self.store.read("org-b","doc-1").state,"draft")
        self.assertEqual(self.store.read("org-a","doc-1").internal_note,"CANARIO-INTERNO-A")
        self.private(first)
        repeated = self.patch()
        self.assertEqual(repeated.status_code,409); self.private(repeated)
        self.assertEqual(self.store.commits,1)

    def test_ambiguous_membership_and_unknown_role(self):
        for memberships in [(("org-a","owner"),("org-a","reviewer")), (("org-a","unknown"),)]:
            self.sessions["fixture-reviewer"] = Principal("actor-review",True,memberships)
            response = self.patch()
            self.assertEqual(response.status_code,403); self.private(response)
        self.assertEqual(self.store.commits,0)

    def test_origin_absent_different_and_duplicate(self):
        for origin in [None,"null","https://other.example.test",ORIGIN+"/"]:
            response = self.patch(origin=origin)
            self.assertEqual(response.status_code,403); self.private(response)
        response = self.client.patch(READ_A+"/review", headers=[
            ("X-Lab-Session","fixture-reviewer"), ("Origin",ORIGIN),("Origin",ORIGIN)],
            json={"state":"reviewed"})
        self.assertEqual(response.status_code,403); self.private(response)
        self.assertEqual(self.store.commits,0)

    def test_strict_schema_and_error_not_reflected(self):
        for body in [{},{"state":"draft"},{"state":3},{"state":"reviewed","role":"CANARIO-INTERNO-PAPEIS"},
                     {"state":"reviewed","tenant":"org-b"},["reviewed"]]:
            with self.subTest(body_type=type(body)):
                response = self.patch(body=body)
                self.assertEqual(response.status_code,422)
                self.assertEqual(response.json(),{"error":"INVALID_INPUT"}); self.private(response)
        malformed = self.client.patch(READ_A+"/review", headers=hdr("fixture-reviewer",ORIGIN,**{"Content-Type":"application/json"}),
            content='{"state":"CANARIO-INTERNO-JSON"')
        self.assertEqual(malformed.status_code,422); self.private(malformed)
        self.assertEqual(self.store.commits,0)

    def test_method_and_path_and_unknown_resource(self):
        wrong = self.client.post(READ_A, headers=hdr(), json={})
        self.assertEqual(wrong.status_code,405); self.private(wrong)
        self.assertIn("GET",wrong.headers["allow"])
        for path,expected in [("/unknown",404), (READ_A.replace("doc-1","Doc_1"),422),
                              (READ_A.replace("doc-1","doc-2"),404), ("/docs",404), ("/openapi.json",404)]:
            response = self.client.get(path,headers=hdr())
            self.assertEqual(response.status_code,expected); self.private(response)
        self.assertEqual(self.store.commits,0)

    def test_identity_dependency_failure(self):
        self.break_session = True
        response = self.patch()
        self.assertEqual(response.status_code,503); self.private(response)
        self.assertEqual(self.store.commits,0)

    def test_read_dependency_failure_and_tenant_mismatch(self):
        class FailingStore(ScopedStore):
            def read(self, tenant, document_id):
                raise RuntimeError("CANARIO-INTERNO-READ")
        class WrongTenantStore(ScopedStore):
            def read(self, tenant, document_id):
                return super().read("org-b", document_id)
        for store_type in [FailingStore, WrongTenantStore]:
            with TestClient(create_app(store_type(documents()), self.resolve)) as c:
                response = c.get(READ_A,headers=hdr())
                self.assertEqual(response.status_code,503); self.private(response)

    def test_revocation_during_read(self):
        owner=self
        class RevokingStore(ScopedStore):
            def read(self, tenant, document_id):
                owner.sessions.pop("fixture-viewer",None)
                return super().read(tenant,document_id)
        with TestClient(create_app(RevokingStore(documents()),self.resolve)) as c:
            response = c.get(READ_A,headers=hdr())
            self.assertEqual(response.status_code,401); self.private(response)

    def test_revoked_context_has_same_response_for_existing_and_missing_document(self):
        owner=self
        class RevokingStore(ScopedStore):
            def read(self, tenant, document_id):
                owner.sessions.pop("fixture-viewer",None)
                return super().read(tenant,document_id)
        observed=[]
        for path in [READ_A, READ_A.replace("doc-1","doc-2")]:
            self.sessions=principals()
            with TestClient(create_app(RevokingStore(documents()),self.resolve)) as c:
                response=c.get(path,headers=hdr())
                self.private(response)
                observed.append((response.status_code,response.json()))
        self.assertEqual(observed,[(401,{"error":"AUTH_REQUIRED"})]*2)

    def test_revocation_before_commit(self):
        owner=self
        class RevokingStore(ScopedStore):
            def review(self,tenant,document_id,reauthorize):
                owner.sessions.pop("fixture-reviewer",None)
                return super().review(tenant,document_id,reauthorize)
        store=RevokingStore(documents())
        with TestClient(create_app(store,self.resolve)) as c:
            response=self.patch(client=c)
            self.assertEqual(response.status_code,403); self.private(response)
        self.assertEqual(store.commits,0)
        self.assertEqual(store.read("org-a","doc-1").state,"draft")

    def test_write_failure_before_and_after_commit(self):
        class FailingStore(ScopedStore):
            def review(self,tenant,document_id,reauthorize):
                raise RuntimeError("CANARIO-INTERNO-BEFORE")
        class UnknownStore(ScopedStore):
            def review(self,tenant,document_id,reauthorize):
                super().review(tenant,document_id,reauthorize)
                raise RuntimeError("CANARIO-INTERNO-AFTER")
        for store_type,expected in [(FailingStore,0),(UnknownStore,1)]:
            store=store_type(documents())
            with TestClient(create_app(store,self.resolve)) as c:
                response=self.patch(client=c)
                self.assertEqual(response.status_code,503); self.private(response)
                self.assertEqual(response.json(),{"error":"UNAVAILABLE","outcome":"unknown"})
            self.assertEqual(store.commits,expected)
            self.assertEqual(store.read("org-a","doc-1").state,"reviewed" if expected else "draft")

    def test_invalid_server_origin_configuration(self):
        for origin in ["*", "http://example.test", "https://example.test/", "https://example.test:", "https://example.test:0"]:
            with self.assertRaises(ValueError):
                create_app(trusted_origin=origin)

if __name__ == "__main__":
    unittest.main()
