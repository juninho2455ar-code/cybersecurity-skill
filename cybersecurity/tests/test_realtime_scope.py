import unittest
from unittest.mock import patch
from examples.realtime_scope import RealtimeLab,Context,Event,Denied,Limit
class RealtimeTests(unittest.TestCase):
    def setUp(self):
        self.lab=RealtimeLab()
        self.a=Context("alice","a");self.b=Context("bob","b");self.c=Context("chris","a")
        self.lab.membership("alice","a","viewer");self.lab.membership("bob","b","viewer");self.lab.membership("chris","a","finance")
    def test_valid_event_projection(self):
        k=self.lab.subscribe(self.a,"documents")
        self.lab.publish(Event("a","r1","document_changed","title","private"),True)
        self.assertEqual(self.lab.poll(self.a,k),({"resource_id":"r1","kind":"document_changed","title":"title"},))
        self.assertEqual(self.lab.poll(self.a,k),())
    def test_cross_tenant_channel_denied(self):
        k=self.lab.subscribe(self.a,"documents")
        with self.assertRaises(Denied):self.lab.poll(self.b,k)
    def test_same_tenant_different_subject_denied(self):
        k=self.lab.subscribe(self.a,"documents")
        with self.assertRaises(Denied):self.lab.poll(self.c,k)
    def test_other_tenant_events_not_queued(self):
        ka=self.lab.subscribe(self.a,"documents");kb=self.lab.subscribe(self.b,"documents")
        self.lab.publish(Event("a","r1","document_changed","title"),True)
        self.assertEqual(self.lab.poll(self.b,kb),())
        self.assertEqual(len(self.lab.poll(self.a,ka)),1)
    def test_topic_allowed_per_role(self):
        with self.assertRaises(Denied):self.lab.subscribe(self.a,"invoices")
        self.assertTrue(self.lab.subscribe(self.c,"invoices"))
    def test_unverified_event_not_queued(self):
        k=self.lab.subscribe(self.a,"documents")
        with self.assertRaises(Denied):self.lab.publish(Event("a","r1","document_changed","title"),False)
        self.assertEqual(self.lab.poll(self.a,k),())
    def test_revocation_discards_pending_and_regrant_does_not_revive(self):
        k=self.lab.subscribe(self.a,"documents")
        self.lab.publish(Event("a","r1","document_changed","title"),True)
        self.lab.membership("alice","a",None)
        with self.assertRaises(Denied):self.lab.poll(self.a,k)
        self.lab.membership("alice","a","viewer")
        with self.assertRaises(Denied):self.lab.poll(self.a,k)
        self.assertEqual(self.lab.poll(self.a,self.lab.subscribe(self.a,"documents")),())
    def test_role_change_invalidates_channel(self):
        k=self.lab.subscribe(self.a,"documents");self.lab.membership("alice","a","finance")
        with self.assertRaises(Denied):self.lab.poll(self.a,k)
        self.assertTrue(self.lab.subscribe(self.a,"invoices"))
    def test_inactive_context_cannot_poll(self):
        k=self.lab.subscribe(self.a,"documents")
        with self.assertRaises(Denied):self.lab.poll(Context("alice","a",False),k)
    def test_limit_bounds_subscriptions(self):
        for _ in range(self.lab.MAX_CHANNELS):self.lab.subscribe(self.a,"documents")
        with self.assertRaises(Limit):self.lab.subscribe(self.a,"documents")
        self.assertTrue(self.lab.subscribe(self.b,"documents"))
    def test_backpressure_closes_only_affected_channel(self):
        ka=self.lab.subscribe(self.a,"documents");kb=self.lab.subscribe(self.b,"documents")
        for i in range(self.lab.MAX_PENDING+1):self.lab.publish(Event("a",f"r{i}","document_changed","title"),True)
        with self.assertRaises(Denied):self.lab.poll(self.a,ka)
        self.assertEqual(self.lab.poll(self.b,kb),())
    def test_close_requires_current_own_context(self):
        k=self.lab.subscribe(self.a,"documents")
        with self.assertRaises(Denied):self.lab.close(self.b,k)
        self.lab.close(self.a,k)
        with self.assertRaises(Denied):self.lab.poll(self.a,k)

    def test_global_channel_bound(self):
        for i in range(self.lab.MAX_TOTAL_CHANNELS // self.lab.MAX_CHANNELS):
            subject=f"user-{i}";self.lab.membership(subject,"a","viewer")
            for _ in range(self.lab.MAX_CHANNELS):self.lab.subscribe(Context(subject,"a"),"documents")
        with self.assertRaises(Limit):self.lab.subscribe(self.b,"documents")
    def test_repeated_token_does_not_alias_channels(self):
        with patch("examples.realtime_scope.token_urlsafe",return_value="fixture"):
            k=self.lab.subscribe(self.a,"documents")
            kb=self.lab.subscribe(self.b,"documents")
            self.assertNotEqual(k,kb)
        self.lab.publish(Event("a","r1","document_changed","title"),True)
        self.assertEqual(len(self.lab.poll(self.a,k)),1)
        self.assertEqual(self.lab.poll(self.b,kb),())
    def test_revoked_handle_not_reused_after_token_repeat(self):
        with patch("examples.realtime_scope.token_urlsafe",return_value="fixture"):
            k=self.lab.subscribe(self.a,"documents")
            self.lab.membership("alice","a",None)
            self.lab.membership("alice","a","viewer")
            new=self.lab.subscribe(self.a,"documents")
            self.assertNotEqual(k,new)
        with self.assertRaises(Denied):self.lab.poll(self.a,k)
    def test_malformed_topic_and_close_input_denied(self):
        with self.assertRaises(Denied):self.lab.subscribe(self.a,[])
        with self.assertRaises(Denied):self.lab.close(self.a,[])
