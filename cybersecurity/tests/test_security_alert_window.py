import concurrent.futures
import unittest
from uuid import UUID
from examples.security_alert_window import (
    AlertWindow,Policy,AuditSignal,Signal,Priority,AlertError,AlertUnavailable
)

def u(n):return UUID(int=n)
class AlertWindowTests(unittest.TestCase):
    def setUp(self):
        self.now=0
        self.gate=AlertWindow(Policy(60,3,8),lambda:self.now)
    def signal(self,n,tenant=100,kind=Signal.AUTH_DENIED):
        return AuditSignal(u(n),u(tenant),kind)
    def test_threshold_once(self):
        self.assertIsNone(self.gate.observe(self.signal(1)))
        self.assertIsNone(self.gate.observe(self.signal(2)))
        notice=self.gate.observe(self.signal(3))
        self.assertEqual((notice.count,notice.priority),(3,Priority.REVIEW))
        self.assertIsNone(self.gate.observe(self.signal(4)))
    def test_distinct_tenants_not_aggregated(self):
        self.gate.observe(self.signal(1));self.gate.observe(self.signal(2,200))
        self.assertIsNone(self.gate.observe(self.signal(3)))
        self.assertEqual(self.gate.observe(self.signal(4)).tenant,u(100))
    def test_duplicate_event_does_not_increase_count(self):
        e=self.signal(1)
        self.gate.observe(e)
        for _ in range(4):self.assertIsNone(self.gate.observe(e))
        self.assertIsNone(self.gate.observe(self.signal(2)))
        self.assertEqual(self.gate.observe(self.signal(3)).count,3)
    def test_contradictory_reference_rejected(self):
        self.gate.observe(self.signal(1))
        with self.assertRaises(AlertError):self.gate.observe(self.signal(1,200))
        with self.assertRaises(AlertError):self.gate.observe(self.signal(1,kind=Signal.MFA_CHANGE))
    def test_high_risk_event_single_notice(self):
        for k in (Signal.ADMIN_PRIVILEGE,Signal.MFA_CHANGE,Signal.PAYOUT_DESTINATION):
            n=self.gate.observe(self.signal(10+list(Signal).index(k),kind=k))
            self.assertEqual(n.priority,Priority.URGENT)
            self.assertIsNone(self.gate.observe(self.signal(20+list(Signal).index(k),kind=k)))
    def test_high_risk_tenant_isolation(self):
        k=Signal.MFA_CHANGE
        self.assertEqual(self.gate.observe(self.signal(1,100,k)).tenant,u(100))
        self.assertEqual(self.gate.observe(self.signal(2,200,k)).tenant,u(200))
    def test_expiry_resets_and_no_claim_durable_replay(self):
        self.gate.observe(self.signal(1));self.gate.observe(self.signal(2))
        self.now=60
        self.assertIsNone(self.gate.observe(self.signal(1)))
        self.assertIsNone(self.gate.observe(self.signal(3)))
        self.assertEqual(self.gate.observe(self.signal(4)).count,3)
    def test_capacity_failure_explicit_then_reset(self):
        for i in range(1,9):self.gate.observe(self.signal(i))
        self.assertIsNone(self.gate.observe(self.signal(1)))
        with self.assertRaises(AlertUnavailable):self.gate.observe(self.signal(9))
        self.now=60
        self.assertIsNone(self.gate.observe(self.signal(9)))
    def test_clock_rewind_denied(self):
        self.now=10;self.gate.observe(self.signal(1))
        self.now=9
        with self.assertRaises(AlertUnavailable):self.gate.observe(self.signal(2))
        self.now=10
        self.assertIsNone(self.gate.observe(self.signal(2)))
    def test_invalid_clock_values(self):
        for value in (-1,float("nan"),float("inf"),True,"0"):
            self.now=value
            with self.assertRaises(AlertUnavailable):self.gate.observe(self.signal(1))
    def test_invalid_input_does_not_create_notice(self):
        for e in (None,{},AuditSignal("demo",u(100),Signal.AUTH_DENIED),
                AuditSignal(u(1),u(100),"authorization.denied")):
            with self.assertRaises(AlertError):self.gate.observe(e)
    def test_policy_validation(self):
        for args in ((0,1,1),(60,2,1),(True,1,1),(60,1,False)):
            with self.assertRaises(AlertError):Policy(*args)
    def test_local_concurrency_counts_once(self):
        gate=AlertWindow(Policy(60,3,8),lambda:0)
        event=self.signal(1,kind=Signal.MFA_CHANGE)
        with concurrent.futures.ThreadPoolExecutor(max_workers=4) as p:
            notices=list(p.map(gate.observe,[event]*12))
        self.assertEqual(sum(n is not None for n in notices),1)
    def test_notice_minimal_fields(self):
        n=self.gate.observe(self.signal(1,kind=Signal.MFA_CHANGE))
        self.assertEqual(set(vars(n)),{"tenant","kind","priority","count"})
    def test_clock_provider_error_sanitized_and_state_unchanged(self):
        self.gate.observe(self.signal(1))
        old_clock=self.gate.clock
        def failing_clock():
            raise RuntimeError("synthetic internal provider diagnostic")
        self.gate.clock=failing_clock
        with self.assertRaisesRegex(AlertUnavailable,"^alert decision unavailable$"):
            self.gate.observe(self.signal(2))
        self.gate.clock=old_clock
        self.assertIsNone(self.gate.observe(self.signal(2)))
        self.assertEqual(self.gate.observe(self.signal(3)).count,3)
