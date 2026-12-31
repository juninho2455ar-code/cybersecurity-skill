import unittest
from examples.risk_controls import Context, Decision, Guard, Scope, Signal

class RiskTests(unittest.TestCase):
    def setUp(self):
        self.guard=Guard()
        self.admin=Context("a","admin-a","admin",recent_factor=True)
        self.fin=Context("a","fin-a","finance",recent_factor=True)
        self.reader=Context("a","reader-a","viewer")
        self.b=Context("b","admin-b","admin",recent_factor=True)
        self.r1=Context("a","recover-one","recovery",recent_factor=True)
        self.r2=Context("a","recover-two","recovery",recent_factor=True)

    def hold(self):
        self.assertTrue(self.guard.signal("a",Scope.ADMIN,Signal.CREDENTIAL_ALERT,source_verified=True))
        return self.guard.generation("a",Scope.ADMIN)

    def test_normal_admin_allowed(self):
        self.assertEqual(self.guard.decide(self.admin,"a",Scope.ADMIN),Decision.ALLOW)
    def test_risky_device_requires_step_up_not_global_lock(self):
        self.assertEqual(self.guard.decide(self.admin,"a",Scope.ADMIN,signal=Signal.UNKNOWN_DEVICE),Decision.STEP_UP)
        self.assertEqual(self.guard.decide(self.b,"b",Scope.ADMIN),Decision.ALLOW)
    def test_no_recent_factor(self):
        self.assertEqual(self.guard.decide(Context("a","x","admin"),"a",Scope.ADMIN),Decision.STEP_UP)
    def test_viewer_not_admin(self):
        self.assertEqual(self.guard.decide(self.reader,"a",Scope.ADMIN),Decision.DENY)
    def test_cross_tenant_denied(self):
        self.assertEqual(self.guard.decide(self.admin,"b",Scope.ADMIN),Decision.DENY)
    def test_inactive_denied(self):
        self.assertEqual(self.guard.decide(Context("a","admin-a","admin",False,True),"a",Scope.ADMIN),Decision.DENY)
    def test_untrusted_signal_cannot_close_route(self):
        self.assertFalse(self.guard.signal("a",Scope.ADMIN,Signal.CREDENTIAL_ALERT,source_verified=False))
        self.assertEqual(self.guard.decide(self.admin,"a",Scope.ADMIN),Decision.ALLOW)
    def test_scoped_hold_preserves_other_legitimate_flows(self):
        self.hold()
        self.assertEqual(self.guard.decide(self.admin,"a",Scope.ADMIN),Decision.HOLD)
        self.assertEqual(self.guard.decide(self.fin,"a",Scope.FINANCIAL),Decision.ALLOW)
        self.assertEqual(self.guard.decide(self.reader,"a",Scope.READ),Decision.ALLOW)
        self.assertEqual(self.guard.decide(self.b,"b",Scope.ADMIN),Decision.ALLOW)
    def test_read_hold_not_available(self):
        self.assertFalse(self.guard.signal("a",Scope.READ,Signal.CREDENTIAL_ALERT,source_verified=True))
    def test_dependency_failure_denies_sensitive(self):
        self.assertEqual(self.guard.decide(self.admin,"a",Scope.ADMIN,context_available=False),Decision.DENY)
        self.assertEqual(self.guard.decide(self.fin,"a",Scope.FINANCIAL,audit_available=False),Decision.DENY)
    def test_no_release_without_approvals(self):
        gen=self.hold()
        self.assertFalse(self.guard.release("a",Scope.ADMIN,gen,current_approvers=[self.r1,self.r2]))
    def test_duplicate_approval_cannot_release(self):
        gen=self.hold()
        self.assertFalse(self.guard.approve_release(self.r1,"a",Scope.ADMIN,generation=gen))
        self.assertFalse(self.guard.approve_release(self.r1,"a",Scope.ADMIN,generation=gen))
        self.assertFalse(self.guard.release("a",Scope.ADMIN,gen,current_approvers=[self.r1,self.r1]))
    def test_two_current_approvers_release(self):
        gen=self.hold()
        self.guard.approve_release(self.r1,"a",Scope.ADMIN,generation=gen)
        self.assertTrue(self.guard.approve_release(self.r2,"a",Scope.ADMIN,generation=gen))
        self.assertTrue(self.guard.release("a",Scope.ADMIN,gen,current_approvers=[self.r1,self.r2]))
        self.assertEqual(self.guard.decide(self.admin,"a",Scope.ADMIN),Decision.ALLOW)
        self.assertEqual([x[0] for x in self.guard.audit()],["hold","approval","approval","release"])
    def test_revoked_approver_blocks_release(self):
        gen=self.hold()
        self.guard.approve_release(self.r1,"a",Scope.ADMIN,generation=gen)
        self.guard.approve_release(self.r2,"a",Scope.ADMIN,generation=gen)
        inactive=Context("a","recover-two","recovery",False,True)
        self.assertFalse(self.guard.release("a",Scope.ADMIN,gen,current_approvers=[self.r1,inactive]))
        self.assertEqual(self.guard.decide(self.admin,"a",Scope.ADMIN),Decision.HOLD)
    def test_old_generation_does_not_authorize_new_hold(self):
        gen=self.hold()
        self.guard.approve_release(self.r1,"a",Scope.ADMIN,generation=gen)
        self.guard.approve_release(self.r2,"a",Scope.ADMIN,generation=gen)
        self.assertTrue(self.guard.release("a",Scope.ADMIN,gen,current_approvers=[self.r1,self.r2]))
        newer=self.hold()
        self.assertNotEqual(gen,newer)
        self.assertFalse(self.guard.release("a",Scope.ADMIN,gen,current_approvers=[self.r1,self.r2]))
    def test_audit_failure_blocks_reopening(self):
        gen=self.hold()
        self.guard.approve_release(self.r1,"a",Scope.ADMIN,generation=gen)
        self.guard.approve_release(self.r2,"a",Scope.ADMIN,generation=gen)
        self.assertFalse(self.guard.release("a",Scope.ADMIN,gen,current_approvers=[self.r1,self.r2],audit_available=False))
    def test_wrong_recovery_role_or_tenant_does_not_approve(self):
        gen=self.hold()
        self.assertFalse(self.guard.approve_release(self.admin,"a",Scope.ADMIN,generation=gen))
        self.assertFalse(self.guard.approve_release(Context("b","r","recovery",recent_factor=True),"a",Scope.ADMIN,generation=gen))

    def test_malformed_trusted_fixture_denied(self):
        self.assertEqual(self.guard.decide(Context("a","x",[]),"a",Scope.ADMIN),Decision.DENY)
        self.assertEqual(self.guard.decide(self.admin,"a",Scope.ADMIN,signal="invalid"),Decision.DENY)
    def test_missing_current_identity_list_blocks_release(self):
        gen=self.hold()
        self.guard.approve_release(self.r1,"a",Scope.ADMIN,generation=gen)
        self.guard.approve_release(self.r2,"a",Scope.ADMIN,generation=gen)
        self.assertFalse(self.guard.release("a",Scope.ADMIN,gen,current_approvers=None))

    def test_contradictory_current_identity_snapshot_blocks_release(self):
        gen=self.hold()
        self.guard.approve_release(self.r1,"a",Scope.ADMIN,generation=gen)
        self.guard.approve_release(self.r2,"a",Scope.ADMIN,generation=gen)
        revoked=Context("a","recover-two","recovery",False,True)
        self.assertFalse(self.guard.release("a",Scope.ADMIN,gen,current_approvers=[self.r1,self.r2,revoked]))
        self.assertEqual(self.guard.decide(self.admin,"a",Scope.ADMIN),Decision.HOLD)

    def test_audit_records_distinct_approval_refs(self):
        gen=self.hold()
        self.guard.approve_release(self.r1,"a",Scope.ADMIN,generation=gen)
        self.guard.approve_release(self.r2,"a",Scope.ADMIN,generation=gen)
        self.guard.release("a",Scope.ADMIN,gen,current_approvers=[self.r1,self.r2])
        refs=[x[-1] for x in self.guard.audit() if x[0]=="approval"]
        self.assertEqual(refs,["recover-one","recover-two"])

    def test_identity_credential_alert_does_not_allow_authenticated_read(self):
        self.assertEqual(self.guard.decide(self.reader,"a",Scope.READ,signal=Signal.CREDENTIAL_ALERT),Decision.STEP_UP)
    def test_sensitive_read_requires_current_factor_and_audit(self):
        self.assertEqual(self.guard.decide(self.reader,"a",Scope.SENSITIVE_READ),Decision.DENY)
        self.assertEqual(self.guard.decide(Context("a","fin-a","finance"),"a",Scope.SENSITIVE_READ),Decision.STEP_UP)
        self.assertEqual(self.guard.decide(self.fin,"a",Scope.SENSITIVE_READ,audit_available=False),Decision.DENY)
        self.assertEqual(self.guard.decide(self.fin,"a",Scope.SENSITIVE_READ),Decision.ALLOW)
