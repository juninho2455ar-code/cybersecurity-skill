import sqlite3,tempfile,unittest
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from examples.risk_state_store import Store,Operator,Rejected

class RiskStoreTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.path=Path(self.tmp.name)/"lab.sqlite"
        self.s=Store.initialize(self.path)
        self.o1=Operator("a","r1",True,True,True)
        self.o2=Operator("a","r2",True,True,True)
    def hold(self):return self.s.hold("a","admin",trusted_signal=True)
    def approvals(self,g):
        self.s.approve("a","admin",g,self.o1);self.s.approve("a","admin",g,self.o2)
    def test_initial_no_hold(self):self.assertFalse(self.s.is_held("a","admin"))
    def test_hold_persists_on_reopen(self):
        self.hold();self.assertTrue(Store(self.path).is_held("a","admin"))
    def test_repeat_signal_deduplicated(self):
        g=self.hold();self.assertEqual(self.hold(),g);self.assertEqual(self.s.counts(),(1,0,1))
    def test_scopes_separated(self):
        self.hold();self.assertFalse(self.s.is_held("a","financial"));self.assertFalse(self.s.is_held("b","admin"))
    def test_untrusted_signal_rejected(self):
        with self.assertRaises(Rejected):self.s.hold("a","admin",trusted_signal=False)
        self.assertEqual(self.s.counts(),(0,0,0))
    def test_duplicate_approval_no_second_record(self):
        g=self.hold();self.assertTrue(self.s.approve("a","admin",g,self.o1));self.assertFalse(self.s.approve("a","admin",g,self.o1))
        self.assertEqual(self.s.counts(),(1,1,2))
    def test_release_requires_two_current(self):
        g=self.hold();self.s.approve("a","admin",g,self.o1)
        with self.assertRaises(Rejected):self.s.release("a","admin",g,[self.o1,self.o2])
        self.assertTrue(self.s.is_held("a","admin"))
    def test_revoke_before_release(self):
        g=self.hold();self.approvals(g)
        with self.assertRaises(Rejected):self.s.release("a","admin",g,[self.o1,Operator("a","r2",False,True,True)])
        self.assertTrue(self.s.is_held("a","admin"))
    def test_approved_release_and_new_generation(self):
        g=self.hold();self.approvals(g);self.assertTrue(self.s.release("a","admin",g,[self.o1,self.o2]))
        self.assertFalse(Store(self.path).is_held("a","admin"))
        newer=self.hold();self.assertGreater(newer,g)
        with self.assertRaises(Rejected):self.s.release("a","admin",g,[self.o1,self.o2])
        self.assertTrue(self.s.is_held("a","admin"))
    def test_audit_failure_rolls_back_release(self):
        g=self.hold();self.approvals(g)
        with sqlite3.connect(self.path) as c:
            c.execute("CREATE TRIGGER fixture BEFORE INSERT ON audit WHEN NEW.action='release' BEGIN SELECT RAISE(ABORT,'fixture'); END")
        with self.assertRaises(sqlite3.IntegrityError):self.s.release("a","admin",g,[self.o1,self.o2])
        self.assertTrue(self.s.is_held("a","admin"));self.assertEqual(self.s.counts(),(1,2,3))
    def test_audit_failure_rolls_back_hold(self):
        with sqlite3.connect(self.path) as c:
            c.execute("CREATE TRIGGER fixture BEFORE INSERT ON audit WHEN NEW.action='hold' BEGIN SELECT RAISE(ABORT,'fixture'); END")
        with self.assertRaises(sqlite3.IntegrityError):self.hold()
        self.assertFalse(self.s.is_held("a","admin"));self.assertEqual(self.s.counts(),(0,0,0))
    def test_concurrent_duplicate_approval_atomic(self):
        g=self.hold()
        with ThreadPoolExecutor(max_workers=2) as pool:
            futures=[pool.submit(self.s.approve,"a","admin",g,self.o1) for _ in range(2)]
            self.assertCountEqual([f.result(timeout=5) for f in futures],[True,False])
        self.assertEqual(self.s.counts(),(1,1,2))
    def test_existing_path_not_overwritten(self):
        with self.assertRaises(FileExistsError):Store.initialize(self.path)
        self.assertEqual(self.s.counts(),(0,0,0))

    def test_missing_db_does_not_recreate(self):
        self.path.unlink()
        with self.assertRaises(Rejected):self.s.is_held("a","admin")
        self.assertFalse(self.path.exists())
    def test_symbolic_link_db_rejected(self):
        alias=self.path.with_name("alias.sqlite");alias.symlink_to(self.path)
        with self.assertRaises(Rejected):Store(alias)

    def test_ambiguous_operator_snapshot_denies_release(self):
        g=self.hold();self.approvals(g)
        with self.assertRaises(Rejected):
            self.s.release("a","admin",g,[self.o1,self.o2,Operator("a","r2",False,True,True)])
        self.assertTrue(self.s.is_held("a","admin"))

    def test_approval_audit_retains_subject_reference(self):
        g=self.hold();self.approvals(g);self.s.release("a","admin",g,[self.o1,self.o2])
        with sqlite3.connect(self.path) as c:
            self.assertEqual(c.execute("SELECT actor FROM audit WHERE action='approve' ORDER BY id").fetchall(),[("r1",),("r2",)])
