import unittest
from examples.tenant_repository import Context,TenantRepository,fixture,InvalidQuery,Denied,Unavailable

class TenantRepositoryTests(unittest.TestCase):
    def setUp(self):
        self.connection=fixture()
        self.repo=TenantRepository(self.connection)
        self.addCleanup(self.connection.close)
    def list(self, ctx=Context("u","A"), **request):
        return self.repo.list_documents(ctx,request)
    def test_owner_list_scoped_before_limit(self):
        self.assertEqual([r["id"] for r in self.list(limit=1)],["2"])
        self.assertEqual([r["id"] for r in self.list(offset=1)],["1"])
    def test_manager_scope_does_not_cross_tenant(self):
        self.assertEqual([r["id"] for r in self.list(Context("v","A"))],["3","2","1"])
    def test_same_identifier_in_other_tenant(self):
        self.assertEqual(self.list(Context("u","B"))[0]["title"],"Other tenant")
    def test_projection_excludes_private_note(self):
        self.assertEqual(set(self.list()[0]),{"id","title","state","created"})
    def test_denied_after_membership_removed(self):
        self.connection.execute("DELETE FROM membership WHERE tenant=? AND subject=?",("A","u"))
        self.connection.commit()
        with self.assertRaises(Denied):self.list()
    def test_role_downgrade_next_query(self):
        self.connection.execute("UPDATE membership SET role=? WHERE tenant=? AND subject=?",("member","A","v"))
        self.connection.commit()
        self.assertEqual([r["id"] for r in self.list(Context("v","A"))],["3"])
    def test_unrelated_context_denied(self):
        with self.assertRaises(Denied):self.list(Context("v","B"))
    def test_allowed_filters_and_sort(self):
        self.assertEqual([r["title"] for r in self.list(sort="title")],["Alpha","D'Ávila"])
        self.assertEqual([r["id"] for r in self.list(state="open")],["1"])
    def test_unknown_filters_and_sort_denied(self):
        for p in ({"tenant":"B"},{"owner":"v"},{"sort":"unknown"},{"state":"unknown"},{"sort":[]},{"state":{}},{"columns":["note"]}):
            with self.subTest(p=p),self.assertRaises(InvalidQuery):self.repo.list_documents(Context("u","A"),p)
    def test_integer_bounds_and_boolean_rejected(self):
        for p in ({"limit":True},{"limit":0},{"limit":51},{"limit":"1"},{"offset":-1},{"offset":501},{"offset":False}):
            with self.subTest(p=p),self.assertRaises(InvalidQuery):self.repo.list_documents(Context("u","A"),p)
    def test_empty_page_remains_authorized(self):
        self.assertEqual(self.list(offset=499),[])
    def test_unknown_role_denied(self):
        self.connection.execute("UPDATE membership SET role=? WHERE tenant=? AND subject=?",("pending","A","u"))
        self.connection.commit()
        with self.assertRaises(Denied):self.list()
    def test_store_failure_generic_and_recover(self):
        self.connection.execute("DROP TABLE document")
        with self.assertRaisesRegex(Unavailable,"^data unavailable$"):self.list()
        self.assertFalse(self.connection.in_transaction)
    def test_external_transaction_not_adopted(self):
        self.connection.execute("BEGIN")
        with self.assertRaises(Unavailable):self.list()
        self.assertTrue(self.connection.in_transaction)
        self.connection.rollback()
