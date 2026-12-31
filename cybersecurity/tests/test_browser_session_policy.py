import itertools
import unittest
from dataclasses import replace
from examples.browser_session_policy import (
    CookieSettings, Route, FrameworkDecision, SessionBoundary, canonical_origin,
    InvalidPolicy, Denied,
)

ORIGIN="https://app.example.test"
class BrowserSessionPolicyTests(unittest.TestCase):
    def setUp(self):
        self.policy=SessionBoundary(ORIGIN,CookieSettings())
        self.good=FrameworkDecision(True,True,True,True,True)

    def test_cookie_attributes(self):
        self.assertEqual(dict(self.policy.cookie),{"name":"__Host-session","secure":True,
            "httponly":True,"samesite":"Lax","path":"/","domain":None})
    def test_strict_cookie_supported(self):
        self.assertEqual(SessionBoundary(ORIGIN,CookieSettings(same_site="Strict")).cookie["samesite"],"Strict")
    def test_invalid_cookie_settings(self):
        for options in ({"secure":False},{"secure":1},{"http_only":False},{"same_site":"None"},
                        {"same_site":[]},{"domain":"example.test"},{"path":"/admin"},
                        {"name":"session"},{"name":"__Host-session "},{"name":None}):
            with self.subTest(options=options),self.assertRaises(InvalidPolicy):
                SessionBoundary(ORIGIN,replace(CookieSettings(),**options))
    def test_cookie_metadata_immutable(self):
        with self.assertRaises(TypeError):self.policy.cookie["secure"]=False
    def test_origin_config_canonical_only(self):
        self.assertEqual(canonical_origin(ORIGIN),ORIGIN)
        for o in ("http://app.example.test","https://APP.example.test",ORIGIN+"/",
                  ORIGIN+":443",ORIGIN+"?mode=test",ORIGIN+"#fragment","https://localhost",
                  "https://127.0.0.1","https://app..example.test","https://é.example.test",
                  "https://app.example.test.",None):
            with self.subTest(o=o),self.assertRaises(InvalidPolicy):canonical_origin(o)
    def test_authenticated_safe_read(self):
        self.assertTrue(self.policy.allow(Route("GET",False),None,replace(self.good,csrf_validated=False)))
    def test_head_is_non_mutating(self):
        self.assertTrue(self.policy.allow(Route("HEAD",False),ORIGIN,self.good))
    def test_mutating_get_never_admitted(self):
        for method in ("GET","HEAD"):
            with self.assertRaises(Denied):self.policy.allow(Route(method,True),ORIGIN,self.good)
    def test_invalid_method(self):
        for method in ("OPTIONS","TRACE","get","",None,[]):
            with self.assertRaises(Denied):self.policy.allow(Route(method,False),ORIGIN,self.good)
    def test_mutation_requires_same_origin_and_framework_validation(self):
        for method in ("POST","PUT","PATCH","DELETE"):
            self.assertTrue(self.policy.allow(Route(method,True),ORIGIN,self.good))
            for origin in (None,"null","https://other.example.test",ORIGIN+"/",[],ORIGIN+" "):
                with self.assertRaises(Denied):self.policy.allow(Route(method,True),origin,self.good)
            with self.assertRaises(Denied):self.policy.allow(Route(method,True),ORIGIN,replace(self.good,csrf_validated=False))
    def test_unsafe_method_requires_csrf_even_if_route_declared_read(self):
        with self.assertRaises(Denied):self.policy.allow(Route("POST",False),ORIGIN,replace(self.good,csrf_validated=False))
    def test_read_origin_explicit_wrong_denied(self):
        with self.assertRaises(Denied):self.policy.allow(Route("GET",False),"https://other.example.test",self.good)
    def test_step_up_and_session_revocation(self):
        for field in ("authenticated","authorized","session_current","step_up_current"):
            with self.subTest(field=field),self.assertRaises(Denied):
                self.policy.allow(Route("POST",True,True),ORIGIN,replace(self.good,**{field:False}))
    def test_rejects_non_boolean_trust_metadata(self):
        for field in ("authenticated","authorized","session_current","csrf_validated","step_up_current"):
            with self.assertRaises(Denied):
                self.policy.allow(Route("POST",True),ORIGIN,replace(self.good,**{field:1}))
    def test_invalid_route_shape(self):
        for r in (Route("GET",0),Route("GET",False,1),{"method":"GET","mutates":False}):
            with self.assertRaises(Denied):self.policy.allow(r,ORIGIN,self.good)
    def test_full_truth_table_sensitive_mutation(self):
        for flags in itertools.product((False,True),repeat=5):
            result=FrameworkDecision(*flags)
            if all(flags):
                self.assertTrue(self.policy.allow(Route("POST",True,True),ORIGIN,result))
            else:
                with self.assertRaises(Denied):self.policy.allow(Route("POST",True,True),ORIGIN,result)
