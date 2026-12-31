import unittest
import importlib.util
OPTIONAL=all(importlib.util.find_spec(p) is not None for p in ("fastapi","starlette","pydantic","httpx"))
if OPTIONAL:
    from fastapi.testclient import TestClient
    from examples.fastapi_risk_boundary import Lab,create_app
    from examples.risk_controls import Context,Scope,Signal

@unittest.skipUnless(OPTIONAL,"dependências opcionais ausentes")
class AsgiRiskTests(unittest.TestCase):
    def setUp(self):
        self.lab=Lab()
        self.identity=Context("a","a-admin","admin",recent_factor=True)
        self.signal=None
        self.available=True
        self.client=TestClient(create_app(resolve=lambda request:(self.identity,self.signal,self.available),guard_lab=self.lab))
        self.addCleanup(self.client.close)
    def post(self,tenant="a"):
        return self.client.post(f"/company/{tenant}/admin/maintenance")
    def test_default_no_resolver_denies(self):
        with TestClient(create_app()) as c:
            self.assertEqual(c.post("/company/a/admin/maintenance").status_code,403)
    def test_legitimate_admin_effect(self):
        self.assertEqual(self.post().status_code,200)
        self.assertEqual(self.lab.observe_count("a"),1)
    def test_hold_blocks_only_targeted_operation(self):
        self.lab.signal("a",Scope.ADMIN,Signal.CREDENTIAL_ALERT,True)
        self.assertEqual(self.post().status_code,423)
        self.assertEqual(self.lab.observe_count("a"),0)
        self.assertEqual(self.client.get("/company/a/overview").status_code,200)
    def test_other_tenant_remains_available(self):
        self.lab.signal("a",Scope.ADMIN,Signal.CREDENTIAL_ALERT,True)
        self.identity=Context("b","b-admin","admin",recent_factor=True)
        self.assertEqual(self.post("b").status_code,200)
        self.assertEqual(self.lab.observe_count("b"),1)
    def test_client_input_does_not_control_signal(self):
        r=self.client.post("/company/a/admin/maintenance",json={"signal":"credential_alert","trusted":True})
        self.assertEqual(r.status_code,200);self.assertEqual(self.lab.observe_count("a"),1)
    def test_unknown_device_requires_step_up(self):
        self.signal=Signal.UNKNOWN_DEVICE
        r=self.post()
        self.assertEqual((r.status_code,r.json()["status"]),(403,"step_up"))
        self.assertEqual(self.lab.observe_count("a"),0)
    def test_dependency_unavailable_no_effect(self):
        self.available=False
        self.assertEqual(self.post().status_code,403)
        self.assertEqual(self.lab.observe_count("a"),0)
    def test_current_role_and_tenant(self):
        self.identity=Context("a","a-view","viewer")
        self.assertEqual(self.post().status_code,403)
        self.identity=Context("b","b-admin","admin",recent_factor=True)
        self.assertEqual(self.post("a").status_code,403)
        self.assertEqual(self.lab.observe_count("a"),0)
    def test_error_and_hold_no_cache(self):
        self.lab.signal("a",Scope.ADMIN,Signal.CREDENTIAL_ALERT,True)
        r=self.post()
        self.assertEqual(r.headers["Cache-Control"],"private, no-store")

    def test_revocation_between_resolution_and_effect(self):
        calls=[0]
        def resolve(_req):
            calls[0]+=1
            return (self.identity if calls[0]==1 else Context("a","a-admin","admin",False,True),None,True)
        with TestClient(create_app(resolve=resolve,guard_lab=self.lab)) as c:
            self.assertEqual(c.post("/company/a/admin/maintenance").status_code,403)
            self.assertEqual(self.lab.observe_count("a"),0)
