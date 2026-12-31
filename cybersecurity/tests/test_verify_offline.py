import unittest
from scripts.verify_offline import Guard,BLOCKED

class OfflineGuardTests(unittest.TestCase):
    def test_known_network_events_blocked_without_processing_args(self):
        guard=Guard()
        for name in BLOCKED:
            with self.subTest(name=name),self.assertRaises(RuntimeError):
                guard.event(name,("synthetic_marker",))
        self.assertEqual(guard.count,len(BLOCKED))
    def test_ordinary_non_network_audit_event_not_blocked(self):
        guard=Guard();guard.event("open",("synthetic_marker",))
        self.assertEqual(guard.count,0)
