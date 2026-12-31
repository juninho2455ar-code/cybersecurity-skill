"""Intersection regression: cookie decision + scoped risk + synthetic ledger.

The small orchestrator is a fixture only, not a production adapter. Inputs
represent verified server context. No HTTP service, network, provider or funds.
"""
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path
from uuid import UUID
from examples.browser_session_policy import CookieSettings, SessionBoundary, Route, FrameworkDecision, Denied
from examples.risk_controls import Context, Guard, Scope, Signal, Decision
from examples.ledger import Ledger, ChargeFact, LedgerError
from examples.security_alert_window import AuditSignal, AlertWindow, Signal as AuditKind

ORIGIN="https://app.example.test"
class CrossLayerTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.ledger=Ledger.initialize(Path(self.tmp.name)/"ledger.sqlite")
        for merchant in ("a","b"):
            self.ledger.add_merchant(merchant)
            self.ledger.create_charge(merchant,"c","fixture",100)
            self.ledger.apply_charge_fact(ChargeFact("fixture",merchant,"charge-"+merchant,"c",100,"BRL","paid"))
        self.browser=SessionBoundary(ORIGIN,CookieSettings())
        self.guard=Guard()
        self.identity=Context("a","actor","finance",True,True)
        self.proof=FrameworkDecision(True,True,True,True,True)

    def request(self, tenant="a", ctx=None, proof=None, origin=ORIGIN, *, operation="w", amount=40,
                context_available=True,audit_available=True,signal=None):
        ctx=self.identity if ctx is None else ctx
        proof=self.proof if proof is None else proof
        # The effect has to pass both independent decisions. Neither a successful
        # browser admission nor a risk "allow" creates a financial effect alone.
        self.browser.allow(Route("POST",True,True),origin,proof)
        result=self.guard.decide(ctx,tenant,Scope.FINANCIAL,context_available=context_available,
                                 audit_available=audit_available,signal=signal)
        if result is not Decision.ALLOW:
            raise Denied("request denied")
        return self.ledger.reserve_withdrawal(tenant,operation,"fixture",amount,"destination")
    def unchanged(self):
        self.assertEqual(self.ledger.balances("a"),(100,0))
        self.assertEqual(self.ledger.balances("b"),(100,0))
        self.assertEqual(self.ledger.reconcile("a"),())
        self.assertEqual(self.ledger.reconcile("b"),())

    def test_positive_effect_exactly_once(self):
        self.assertEqual(self.request(),"reserved")
        self.assertEqual(self.request(),"reserved")
        self.assertEqual(self.ledger.balances("a"),(60,40))
        self.assertEqual(self.ledger.balances("b"),(100,0))
        self.assertEqual(self.ledger.reconcile("a"),())
    def test_wrong_tenant_has_no_effect(self):
        with self.assertRaises(Denied):self.request("b")
        self.unchanged()
    def test_csrf_failure_has_no_financial_effect(self):
        with self.assertRaises(Denied):self.request(proof=replace(self.proof,csrf_validated=False))
        self.unchanged()
    def test_origin_missing_has_no_financial_effect(self):
        with self.assertRaises(Denied):self.request(origin=None)
        self.unchanged()
    def test_revoked_session_has_no_effect(self):
        with self.assertRaises(Denied):self.request(proof=replace(self.proof,session_current=False))
        self.unchanged()
    def test_stale_membership_has_no_effect(self):
        with self.assertRaises(Denied):self.request(ctx=replace(self.identity,active=False))
        self.unchanged()
    def test_missing_step_up_has_no_effect(self):
        with self.assertRaises(Denied):self.request(ctx=replace(self.identity,recent_factor=False))
        self.unchanged()
    def test_directory_outage_has_no_effect(self):
        with self.assertRaises(Denied):self.request(context_available=False)
        self.unchanged()
    def test_audit_outage_has_no_effect(self):
        with self.assertRaises(Denied):self.request(audit_available=False)
        self.unchanged()
    def test_hold_preserves_other_tenant(self):
        self.guard.signal("a",Scope.FINANCIAL,Signal.CREDENTIAL_ALERT,source_verified=True)
        with self.assertRaises(Denied):self.request()
        self.request("b",ctx=Context("b","actor","finance",True,True))
        self.assertEqual(self.ledger.balances("a"),(100,0))
        self.assertEqual(self.ledger.balances("b"),(60,40))
    def test_insufficient_balance_no_partial_effect(self):
        with self.assertRaises(LedgerError):self.request(amount=101)
        self.unchanged()
    def test_timeout_reconciliation_respects_previous_reservation(self):
        self.request()
        self.assertEqual(self.ledger.mark_unknown("a","w"),"unknown")
        self.assertEqual(self.request(),"unknown")
        self.assertEqual(self.ledger.balances("a"),(60,40))
        self.assertEqual(self.ledger.reconcile("a"),())
    def test_alert_only_not_automatic_money_or_session_change(self):
        detector=AlertWindow(clock=lambda:0)
        n=detector.observe(AuditSignal(UUID(int=1),UUID(int=2),AuditKind.PAYOUT_DESTINATION))
        self.assertIsNotNone(n)
        self.unchanged()
        # Notice itself is not a verified risk-control instruction.
        self.assertEqual(self.guard.decide(self.identity,"a",Scope.FINANCIAL),Decision.ALLOW)
        self.assertTrue(self.browser.allow(Route("POST",True,True),ORIGIN,self.proof))
