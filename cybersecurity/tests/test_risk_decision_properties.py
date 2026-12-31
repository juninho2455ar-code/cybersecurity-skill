"""Finite decision-domain checks of synthetic role/risk policy; no traffic."""
import itertools,unittest
from examples.risk_controls import Guard,Context,Scope,Signal,Decision

class RiskDecisionProperties(unittest.TestCase):
    def test_policy_cross_product(self):
        roles=("viewer","admin","finance","recovery","unknown")
        permissions={
            "viewer":{Scope.READ},"recovery":{Scope.READ},
            "admin":{Scope.READ,Scope.ADMIN,Scope.SENSITIVE_READ},
            "finance":{Scope.READ,Scope.FINANCIAL,Scope.SENSITIVE_READ},"unknown":set()}
        signals=(None,*Signal)
        checked=0
        for role,scope,active,own,mfa,directory,audit,held,signal in itertools.product(
            roles,list(Scope),(True,False),(True,False),(True,False),(True,False),(True,False),(True,False),signals):
            guard=Guard()
            effective_hold=held and scope!=Scope.READ
            if effective_hold:guard.signal("a",scope,Signal.CREDENTIAL_ALERT,source_verified=True)
            ctx=Context("a" if own else "b","fixture",role,active,mfa)
            result=guard.decide(ctx,"a",scope,signal=signal,context_available=directory,audit_available=audit)
            # Independent policy priority: authorization first, then scope-specific controls.
            if not all((active,own,directory,scope in permissions[role])) or signal==Signal.DIRECTORY_UNAVAILABLE:
                expected=Decision.DENY
            elif scope==Scope.READ:
                expected=Decision.STEP_UP if signal==Signal.CREDENTIAL_ALERT else Decision.ALLOW
            elif effective_hold:
                expected=Decision.HOLD
            elif not audit or signal==Signal.AUDIT_UNAVAILABLE:
                expected=Decision.DENY
            elif signal==Signal.CREDENTIAL_ALERT:
                expected=Decision.HOLD
            elif not mfa or signal==Signal.UNKNOWN_DEVICE:
                expected=Decision.STEP_UP
            else:
                expected=Decision.ALLOW
            self.assertEqual(result,expected, (role,scope,active,own,mfa,directory,audit,held,signal))
            checked+=1
        self.assertEqual(checked,6400)
