import tempfile,unittest,json
from pathlib import Path
from examples.webhook_boundary import Boundary,VerifiedContext,IntentBinding,AdmissionDenied,MAX_BODY
from examples.ledger import Ledger

class WebhookBoundaryTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.ledger=Ledger.initialize(Path(self.tmp.name)/"ledger.sqlite")
        self.ledger.add_merchant("merchant-a");self.ledger.add_merchant("merchant-b")
        self.ledger.create_charge("merchant-a","intent-a","mock",100)
        self.ledger.create_charge("merchant-b","intent-b","mock",100)
        self.context=VerifiedContext("mock","account-a","test",True)
        self.calls=[]
        def verifier(raw):
            self.calls.append(raw);return self.context
        self.b=Boundary(self.ledger,verifier,{
            "intent-a":IntentBinding("account-a","merchant-a",100,"BRL","mock"),
            "intent-b":IntentBinding("account-b","merchant-b",100,"BRL","mock")})
    def body(self,**changes):
        d={"event_id":"evt-1","intent":"intent-a","amount":100,"currency":"BRL","state":"paid"};d.update(changes)
        return json.dumps(d).encode()
    def denied(self,raw):
        with self.assertRaises(AdmissionDenied):self.b.accept(raw)
        self.assertEqual(self.ledger.balances("merchant-a"),(0,0))
        self.assertEqual(self.ledger.balances("merchant-b"),(0,0))
    def test_exact_raw_bytes_verified_before_parsing(self):
        raw=self.body();self.assertEqual(self.b.accept(raw),"paid")
        self.assertEqual(self.calls,[raw]);self.assertEqual(self.ledger.balances("merchant-a"),(100,0))
    def test_duplicate_effect_one_credit(self):
        raw=self.body();self.b.accept(raw);self.b.accept(raw)
        self.assertEqual(self.ledger.balances("merchant-a"),(100,0))
    def test_bad_verified_context(self):
        for ctx in (VerifiedContext("mock","account-a","test",False),VerifiedContext("mock","account-a","production",True),None):
            self.context=ctx;self.denied(self.body())
    def test_unknown_account_context(self):
        self.context=VerifiedContext("mock","unknown","test",True);self.denied(self.body())
    def test_cross_merchant_event_not_accepted(self):
        self.denied(self.body(intent="intent-b"))
    def test_untrusted_amount_currency(self):
        self.denied(self.body(amount=101));self.denied(self.body(currency="USD"))
    def test_invalid_verifier_result_not_authenticated(self):
        self.b.verify=lambda _:True
        self.denied(self.body())
    def test_unavailable_verifier(self):
        def fail(_):raise RuntimeError("fixture")
        self.b.verify=fail;self.denied(self.body())
    def test_limit_before_verifier(self):
        self.denied(b"x"*(MAX_BODY+1));self.assertEqual(self.calls,[])
    def test_pending_never_credits(self):
        self.assertEqual(self.b.accept(self.body(state="pending")),"pending")
        self.assertEqual(self.ledger.balances("merchant-a"),(0,0))
    def test_unknown_fields_and_wrong_types(self):
        for d in (self.body(paid=True),self.body(amount=True),self.body(state="unknown")):
            self.denied(d)
    def test_duplicate_json_keys_rejected(self):
        self.denied(b'{"event_id":"evt-1","event_id":"evt-2","intent":"intent-a","amount":100,"currency":"BRL","state":"paid"}')

    def test_same_provider_account_cannot_bind_two_merchants(self):
        with self.assertRaises(AdmissionDenied):
            Boundary(self.ledger,lambda _:self.context,{"intent-a":IntentBinding("same","merchant-a",100,"BRL","mock"),
                    "intent-b":IntentBinding("same","merchant-b",100,"BRL","mock")})
    def test_same_provider_merchant_cannot_bind_two_accounts(self):
        with self.assertRaises(AdmissionDenied):
            Boundary(self.ledger,lambda _:self.context,{"intent-a":IntentBinding("account-a","merchant-a",100,"BRL","mock"),
                    "intent-b":IntentBinding("account-b","merchant-a",100,"BRL","mock")})
    def test_invalid_empty_binding_and_account(self):
        with self.assertRaises(AdmissionDenied):
            Boundary(self.ledger,lambda _:self.context,{"intent-a":IntentBinding("","merchant-a",100,"BRL","mock")})
        self.context=VerifiedContext("mock","","test",True)
        self.denied(self.body())
