from concurrent.futures import ThreadPoolExecutor
import json
import sqlite3
import unittest
from unittest.mock import patch

from examples.data_export import ExportLab, InvalidRequest, Unavailable


class ExportTest(unittest.TestCase):
    A, B, U = "empresa-a", "empresa-b", "operador-lab"

    def setUp(self):
        self.t = 0
        self.lab = ExportLab(lambda: self.t)
        self.addCleanup(self.lab.close)
        self.lab.set_role(self.A, self.U, "financeiro")

    def prep(self):
        return self.lab.stage(self.A, self.U, "resumo", ["ref", "estado"])

    def test_projection_minimum_and_owner(self):
        payload = self.lab.claim(self.A, self.U, self.prep())
        self.assertEqual(json.loads(payload), [{"ref": "a01", "estado": "liquidado"},
                                             {"ref": "a02", "estado": "pendente"}])
        self.assertNotIn(b"MARCADOR", payload)

    def test_other_tenant_and_actor_cannot_consume(self):
        oid = self.prep()
        self.lab.set_role(self.B, self.U, "financeiro")
        self.lab.set_role(self.A, "colega", "financeiro")
        for args in [(self.B, self.U), (self.A, "colega")]:
            with self.subTest(args=args), self.assertRaises(Unavailable):
                self.lab.claim(*args, oid)
        self.assertTrue(self.lab.claim(self.A, self.U, oid))

    def test_purpose_and_role(self):
        self.lab.set_role(self.A, self.U, "leitura")
        for purpose, fields in [("conciliacao", ["ref"]), ("resumo", ["centavos"]), ("outro", ["ref"])]:
            with self.subTest(purpose=purpose, fields=fields), self.assertRaises(Unavailable):
                self.lab.stage(self.A, self.U, purpose, fields)
        self.lab.set_role(self.A, self.U, "financeiro")
        self.assertTrue(self.lab.stage(self.A, self.U, "conciliacao", ["centavos"]))

    def test_non_schema_and_source_only_not_projectable(self):
        for fields in [["nota_interna"], ["tenant"], ["*"], ["ref", "ref"], [[]], [], "ref"]:
            with self.subTest(fields=fields), self.assertRaises(InvalidRequest):
                self.lab.stage(self.A, self.U, "resumo", fields)

    def test_revocation_and_regrant_do_not_revive(self):
        old = self.prep()
        self.lab.set_role(self.A, self.U, None)
        self.assertEqual(self.lab._db.execute("SELECT COUNT(*) FROM staged").fetchone()[0], 0)
        self.lab.set_role(self.A, self.U, "financeiro")
        with self.assertRaises(Unavailable):
            self.lab.claim(self.A, self.U, old)
        self.assertTrue(self.lab.claim(self.A, self.U, self.prep()))

    def test_consumer_checks_current_permission_even_if_stage_remains(self):
        oid = self.lab.stage(self.A, self.U, "conciliacao", ["centavos"])
        with self.lab._db:  # fixture: simular mudança fora do adaptador sem apagar staging
            self.lab._db.execute("UPDATE membership SET role='leitura' WHERE tenant=?", (self.A,))
        with self.assertRaises(Unavailable):
            self.lab.claim(self.A, self.U, oid)

    def test_reissued_epoch_even_for_same_role(self):
        oid = self.prep()
        with self.lab._db:
            self.lab._db.execute("UPDATE membership SET epoch=epoch+1")
        with self.assertRaises(Unavailable):
            self.lab.claim(self.A, self.U, oid)

    def test_exact_ttl_no_clock_rewind_and_sweep_idempotence(self):
        oid = self.prep()
        self.t = self.lab.TTL
        with self.assertRaises(Unavailable):
            self.lab.claim(self.A, self.U, oid)
        self.t -= 1
        with self.assertRaises(Unavailable):
            self.lab.claim(self.A, self.U, oid)
        self.assertEqual(self.lab.sweep(), (1, 0))
        self.assertEqual(self.lab.sweep(), (0, 0))

    def test_row_limit_is_atomic(self):
        with self.lab._db:
            self.lab._db.executemany("INSERT INTO records VALUES(?,?,?,?,?)", [
                (self.A, f"r{i}", "pendente", 1, "MARCADOR") for i in range(self.lab.ROW_LIMIT)])
        with self.assertRaises(InvalidRequest):
            self.prep()
        self.assertEqual(self.lab._db.execute("SELECT count(*) FROM staged").fetchone(), (0,))

    def test_concurrent_claim_has_one_winner_one_event(self):
        oid = self.prep()
        def run(_):
            try:
                self.lab.claim(self.A, self.U, oid)
            except Unavailable:
                return 0
            return 1
        with ThreadPoolExecutor(max_workers=4) as pool:
            self.assertEqual(sum(pool.map(run, range(8))), 1)
        self.assertEqual(self.lab._db.execute("SELECT count(*) FROM audit WHERE event='liberada_localmente'").fetchone(), (1,))

    def test_concurrent_staging_has_bound(self):
        def run(_):
            try:
                return self.prep()
            except InvalidRequest:
                return None
        with ThreadPoolExecutor(max_workers=4) as pool:
            accepted = [x for x in pool.map(run, range(8)) if x]
        self.assertEqual(len(set(accepted)), self.lab.STAGE_LIMIT)

    def test_failure_to_audit_rolls_back_stage_and_claim(self):
        with patch.object(self.lab, "_event", side_effect=sqlite3.OperationalError("fixture")):
            with self.assertRaises(sqlite3.OperationalError):
                self.prep()
        self.assertEqual(self.lab._db.execute("SELECT count(*) FROM staged").fetchone(), (0,))
        oid = self.prep()
        with patch.object(self.lab, "_event", side_effect=sqlite3.OperationalError("fixture")):
            with self.assertRaises(sqlite3.OperationalError):
                self.lab.claim(self.A, self.U, oid)
        self.assertTrue(self.lab.claim(self.A, self.U, oid))

    def test_audit_retention_and_no_body(self):
        self.lab.claim(self.A, self.U, self.prep())
        records = self.lab._db.execute("SELECT * FROM audit").fetchall()
        self.assertEqual(len(records), 3)
        for marker in ["a01", "liquidado", "MARCADOR", "centavos"]:
            self.assertNotIn(marker, str(records))
        self.t = self.lab.AUDIT_RETENTION
        self.assertEqual(self.lab.sweep(), (0, 3))
        self.assertEqual(self.lab._db.execute("SELECT event FROM audit").fetchall(), [("expurgo",)])

    def test_invalid_clock_never_releases_or_purges(self):
        oid=self.prep()
        initial=self.lab._db.execute("SELECT count(*) FROM audit").fetchone()
        for invalid in (float("nan"),float("inf"),float("-inf"),True,-1,10**30,10**400):
            with self.subTest(invalid=invalid):
                self.t=invalid
                with self.assertRaises(Unavailable):self.lab.claim(self.A,self.U,oid)
                with self.assertRaises(Unavailable):self.lab.sweep()
                self.assertEqual(self.lab._db.execute("SELECT count(*) FROM staged").fetchone(),(1,))
                self.assertEqual(self.lab._db.execute("SELECT count(*) FROM audit").fetchone(),initial)
        self.t=1
        self.assertTrue(self.lab.claim(self.A,self.U,oid))
