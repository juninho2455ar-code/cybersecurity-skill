"""Finite-state arithmetic regression for synthetic ledger; no providers."""
import itertools,tempfile,unittest
from pathlib import Path
from examples.ledger import Ledger,ChargeFact,WithdrawalFact,Conflict

class LedgerSequenceProperties(unittest.TestCase):
    def test_all_length_three_charge_orders(self):
        # Independent rule: first terminal decision wins; pending does not alter it.
        paths=tuple(itertools.product(("pending","paid","void"),repeat=3))
        for seq in paths:
            with self.subTest(seq=seq),tempfile.TemporaryDirectory() as tmp:
                p=Path(tmp)/"ledger.sqlite";ledger=Ledger.initialize(p);ledger.add_merchant("a");ledger.add_merchant("b")
                ledger.create_charge("a","c","fixture",17)
                ledger.create_charge("b","c","fixture",99)
                terminal=None
                for idx,state in enumerate(seq):
                    fact=ChargeFact("fixture","a",f"event-{idx}","c",17,"BRL",state)
                    conflicting=terminal is not None and state not in ("pending",terminal)
                    if conflicting:
                        with self.assertRaises(Conflict):ledger.apply_charge_fact(fact)
                    else:
                        if state in ("paid","void") and terminal is None:terminal=state
                        self.assertEqual(ledger.apply_charge_fact(fact),terminal or "pending")
                        self.assertEqual(ledger.apply_charge_fact(fact),terminal or "pending")
                    self.assertEqual(ledger.balances("a"),(17 if terminal=="paid" else 0,0))
                    self.assertEqual(ledger.balances("b"),(0,0))
                    self.assertEqual(ledger.reconcile("a"),())
                self.assertEqual(Ledger(p).balances("a"),(17 if terminal=="paid" else 0,0))
        self.assertEqual(len(paths),27)

    def test_all_length_three_withdrawal_orders(self):
        # A 40-unit reservation from gross 90: reserved=40, liquid=50.
        # First terminal settlement or release wins, unknown retains reserve.
        paths=tuple(itertools.product(("unknown","settled","released"),repeat=3))
        for seq in paths:
            with self.subTest(seq=seq),tempfile.TemporaryDirectory() as tmp:
                p=Path(tmp)/"ledger.sqlite";ledger=Ledger.initialize(p);ledger.add_merchant("a")
                ledger.create_charge("a","c","fixture",90)
                ledger.apply_charge_fact(ChargeFact("fixture","a","pay","c",90,"BRL","paid"))
                ledger.reserve_withdrawal("a","w","fixture",40,"destination")
                terminal=None
                for idx,state in enumerate(seq):
                    if state=="unknown":
                        self.assertEqual(ledger.mark_unknown("a","w"),terminal or "unknown")
                    else:
                        fact=WithdrawalFact("fixture","a",f"evt-{idx}","w",40,"BRL","destination",state)
                        if terminal and state!=terminal:
                            with self.assertRaises(Conflict):ledger.apply_withdrawal_fact(fact)
                        else:
                            terminal=state
                            self.assertEqual(ledger.apply_withdrawal_fact(fact),terminal)
                            self.assertEqual(ledger.apply_withdrawal_fact(fact),terminal)
                    expected={None:(50,40),"settled":(50,0),"released":(90,0)}[terminal]
                    self.assertEqual(ledger.balances("a"),expected)
                    self.assertEqual(ledger.reconcile("a"),())
                self.assertEqual(Ledger(p).balances("a"),expected)
        self.assertEqual(len(paths),27)
