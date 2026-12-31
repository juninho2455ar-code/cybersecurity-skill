"""Independent arithmetic reference model for synthetic financial operations.
No external providers, no generated traffic. Fixed seed, 2 tenants, small bounded suite.
"""
from dataclasses import replace
from pathlib import Path
import random
import tempfile
import unittest
from examples.ledger import Ledger,ChargeFact,WithdrawalFact,InsufficientFunds

class ModelProperties(unittest.TestCase):
    def test_reference_model_multiple_cycles(self):
        rng=random.Random(47211)
        tenants=("tenant_a","tenant_b")
        with tempfile.TemporaryDirectory() as tmp:
            ledger=Ledger.initialize(Path(tmp)/"fixture.sqlite")
            expected={t:[0,0,0] for t in tenants} # available, reserved, settled
            total={t:0 for t in tenants}
            for t in tenants:ledger.add_merchant(t)
            for i in range(24):
                t=tenants[i%2];amount=rng.randint(10,90);charge=f"charge_{i}"
                ledger.create_charge(t,charge,"psp_demo",amount)
                fact=ChargeFact("psp_demo",t,f"charge_event_{i}",charge,amount,"BRL","paid")
                ledger.apply_charge_fact(fact);ledger.apply_charge_fact(fact)
                expected[t][0]+=amount;total[t]+=amount
                # Delayed pending event must not regress paid state.
                ledger.apply_charge_fact(replace(fact,event=f"late_{i}",state="pending"))
                reserve=rng.randint(1,expected[t][0]+1)
                ident=f"withdrawal_{i}"
                if reserve>expected[t][0]:
                    with self.assertRaises(InsufficientFunds):
                        ledger.reserve_withdrawal(t,ident,"psp_demo",reserve,"dest_demo")
                else:
                    ledger.reserve_withdrawal(t,ident,"psp_demo",reserve,"dest_demo")
                    ledger.reserve_withdrawal(t,ident,"psp_demo",reserve,"dest_demo")
                    expected[t][0]-=reserve;expected[t][1]+=reserve
                    if i%3==0:ledger.mark_unknown(t,ident)
                    state="settled" if i%2==0 else "released"
                    result=WithdrawalFact("psp_demo",t,f"withdraw_event_{i}",ident,reserve,"BRL","dest_demo",state)
                    ledger.apply_withdrawal_fact(result);ledger.apply_withdrawal_fact(result)
                    expected[t][1]-=reserve
                    if state=="settled":expected[t][2]+=reserve
                    else:expected[t][0]+=reserve
                # Both partitions checked after each cycle, including inactive tenant.
                for tenant in tenants:
                    a,r,settled=expected[tenant]
                    with self.subTest(cycle=i,tenant=tenant):
                        self.assertEqual(ledger.balances(tenant),(a,r))
                        self.assertEqual(a+r+settled,total[tenant])
                        self.assertGreaterEqual(a,0)
                        self.assertGreaterEqual(r,0)
                        self.assertEqual(ledger.reconcile(tenant),())
                if i%6==0:ledger=Ledger(Path(tmp)/"fixture.sqlite")
