import unittest,subprocess
from types import SimpleNamespace
from scripts.inspect_systemd_runtime import collect,parse,PROPERTIES
def payload(**kw):
    fields=dict(LoadState="loaded",ActiveState="active",User="demo",DynamicUser="no",NoNewPrivileges="yes",PrivateTmp="yes",ProtectSystem="strict")
    fields.update(kw);return "\n".join(k+"="+v for k,v in fields.items()).encode()
class SystemdRuntimeTests(unittest.TestCase):
    def test_effective_metadata(self):
        r=parse(payload());self.assertEqual(r["status"],"observed");self.assertTrue(r["service_active"]);self.assertTrue(all(x["status"]=="pass" for x in r["results"]))
    def test_empty_user_policy_gap(self):
        self.assertEqual(parse(payload(User=""))["results"][0]["status"],"gap")
    def test_dynamic_user_ambiguous(self):
        self.assertEqual(parse(payload(User="",DynamicUser="yes"))["results"][0]["status"],"inconclusive")
    def test_disabled_values(self):
        r=parse(payload(User="root",NoNewPrivileges="no",PrivateTmp="no",ProtectSystem="no"))
        self.assertTrue(all(x["status"]=="gap" for x in r["results"]))
    def test_inactive_not_running(self):
        self.assertFalse(parse(payload(ActiveState="inactive"))["service_active"])
    def test_not_loaded_is_inconclusive(self):
        self.assertEqual(parse(payload(LoadState="not-found"))["status"],"inconclusive")
    def test_duplicate_property_rejected(self):
        self.assertEqual(parse(payload()+b"\nUser=other")["status"],"inconclusive")
    def test_unknown_property_rejected_without_echo(self):
        r=parse(payload()+b"\nEnvironment=DEMO_NOT_OUTPUT")
        self.assertNotIn("DEMO_NOT_OUTPUT",str(r));self.assertEqual(r["status"],"inconclusive")
    def test_missing_property(self):
        self.assertEqual(parse(b"LoadState=loaded")["status"],"inconclusive")
    def test_no_authorization_no_command(self):
        def forbidden(*a,**k):self.fail("runner called")
        self.assertEqual(collect("demo.service",False,forbidden)["status"],"inconclusive")
    def test_invalid_unit_no_command(self):
        def forbidden(*a,**k):self.fail("runner called")
        for unit in ("--help","*.service","../demo.service","demo.timer","demo.service extra"):
            self.assertEqual(collect(unit,True,forbidden)["status"],"inconclusive")
    def test_fixed_readonly_arguments(self):
        def run(args,**kwargs):
            self.assertEqual(args,["/usr/bin/systemctl","--system","--no-pager","--no-ask-password","show","--property="+",".join(PROPERTIES),"--","demo.service"])
            self.assertEqual(kwargs["timeout"],5);self.assertEqual(kwargs["stderr"],subprocess.DEVNULL)
            self.assertNotIn("shell",kwargs)
            return SimpleNamespace(returncode=0,stdout=payload())
        self.assertEqual(collect("demo.service",True,run)["status"],"observed")
    def test_manager_unavailable_not_approved(self):
        def fake(*a,**k):return SimpleNamespace(returncode=1,stdout=payload())
        self.assertEqual(collect("demo.service",True,fake)["status"],"inconclusive")
    def test_timeout_not_approved(self):
        def fake(*a,**k):raise subprocess.TimeoutExpired("systemctl",5)
        self.assertEqual(collect("demo.service",True,fake)["status"],"inconclusive")
    def test_malformed_active_status_not_approved(self):
        self.assertEqual(parse(payload(ActiveState="unknown-state"))["status"],"inconclusive")
    def test_malformed_dynamic_user_not_approved(self):
        self.assertEqual(parse(payload(DynamicUser="MALFORMED"))["status"],"inconclusive")
    def test_control_characters_refused(self):
        self.assertEqual(parse(payload(User="demo\x00"))["status"],"inconclusive")
