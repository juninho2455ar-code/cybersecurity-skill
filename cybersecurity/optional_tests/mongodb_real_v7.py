"""Opt-in, local-only MongoDB 8 integration fixture; never accepts a remote URI."""
import concurrent.futures
import os
from pathlib import Path
import socket
import subprocess
import tempfile
import threading
import time
import unittest
import uuid


class InsufficientFunds(Exception):
    pass


@unittest.skipUnless(os.environ.get('MONGO_REAL_TEST') == '1', 'explicit local MongoDB opt-in required')
class RealMongoTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if os.geteuid() == 0:
            raise unittest.SkipTest('refusing to run MongoDB as root')
        from pymongo import MongoClient
        from pymongo.errors import PyMongoError
        cls.client = None
        cls.proc = None
        # Explicit path to an independently verified vendor binary; never download here.
        binary = Path(os.environ['MONGOD_BINARY']).resolve(strict=True)
        if not binary.is_file() or not os.access(binary, os.X_OK):
            raise RuntimeError('MONGOD_BINARY must point to an executable file')
        parent = Path(os.environ.get('MONGO_TEST_TMPDIR', tempfile.gettempdir())).resolve(strict=True)
        cls.temp = tempfile.TemporaryDirectory(prefix='cybersecurity-mongo-', dir=parent)
        cls.addClassCleanup(cls.temp.cleanup)
        base = Path(cls.temp.name)
        dbpath = base / 'db'; dbpath.mkdir(mode=0o700)
        logfile = base / 'mongodb.log'
        with socket.socket() as sock:
            sock.bind(('127.0.0.1', 0)); port = sock.getsockname()[1]
        cls.replica = 'fixture_' + uuid.uuid4().hex[:12]
        cls.proc = subprocess.Popen([str(binary), '--dbpath', str(dbpath), '--logpath', str(logfile),
                                    '--bind_ip', '127.0.0.1', '--port', str(port), '--nounixsocket',
                                    '--replSet', cls.replica, '--setParameter', 'diagnosticDataCollectionEnabled=false'],
                                   stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        cls.addClassCleanup(cls.stop_process)
        boot = MongoClient(f'mongodb://127.0.0.1:{port}/?directConnection=true', serverSelectionTimeoutMS=500, connectTimeoutMS=500, socketTimeoutMS=1500)
        cls.addClassCleanup(boot.close)
        deadline = time.monotonic() + 40
        while True:
            if cls.proc.poll() is not None:
                raise RuntimeError(f'isolated mongod process ended ({cls.proc.returncode})')
            try:
                # Check that the responding process has our exact private database directory.
                parsed = boot.admin.command('getCmdLineOpts')['parsed']
                if Path(parsed['storage']['dbPath']).resolve() != dbpath:
                    raise RuntimeError('refusing to contact unexpected server')
                boot.admin.command('replSetInitiate', {'_id': cls.replica, 'members': [{'_id': 0, 'host': f'127.0.0.1:{port}'}]})
                break
            except PyMongoError:
                if time.monotonic() >= deadline:
                    raise RuntimeError('isolated mongod startup timed out')
                time.sleep(.2)
        cls.client = MongoClient(f'mongodb://127.0.0.1:{port}/?replicaSet={cls.replica}&directConnection=true', serverSelectionTimeoutMS=2000, connectTimeoutMS=1000, socketTimeoutMS=3000)
        cls.addClassCleanup(cls.client.close)
        while time.monotonic() < deadline:
            try:
                hello = cls.client.admin.command('hello')
                if hello.get('setName') not in (None, cls.replica) or set(hello.get('hosts', [])) not in (set(), {f'127.0.0.1:{port}'}):
                    raise RuntimeError('unexpected replica set or peer')
                if hello.get('isWritablePrimary') and hello.get('setName') == cls.replica and set(hello.get('hosts', [])) == {f'127.0.0.1:{port}'}:
                    print(f"Real server: MongoDB {cls.client.server_info()['version']}; replica set {cls.replica}")
                    return
            except PyMongoError:
                pass
            time.sleep(.2)
        raise RuntimeError('replica set did not elect primary')

    @classmethod
    def stop_process(cls):
        if cls.proc is not None and cls.proc.poll() is None:
            cls.proc.terminate()
            try:
                cls.proc.wait(timeout=15)
            except subprocess.TimeoutExpired:
                cls.proc.kill(); cls.proc.wait(timeout=5)

    def setUp(self):
        # Each case uses a fresh synthetic database. The owned temporary server is removed at completion.
        self.db = self.client['fixture_' + uuid.uuid4().hex]
        self.db.operations.create_index([('tenant', 1), ('operation', 1)], unique=True)
        self.db.accounts.create_index([('tenant', 1), ('account', 1)], unique=True)
        self.db.ledger.create_index([('tenant', 1), ('operation', 1), ('side', 1)], unique=True)
        for tenant in ('a', 'b'):
            self.db.accounts.insert_one({'tenant': tenant, 'account': 'wallet', 'available': 100, 'reserved': 0})

    def wallet(self, tenant='a'):
        return self.db.accounts.find_one({'tenant': tenant, 'account': 'wallet'})

    def reserve(self, tenant, operation, amount):
        assert type(amount) is int and amount > 0
        selector = {'tenant': tenant, 'operation': operation}
        def callback(session):
            previous = self.db.operations.find_one(selector, session=session)
            if previous:
                if previous['amount'] != amount:
                    raise ValueError('idempotency key reused with divergent amount')
                return False
            result = self.db.accounts.update_one({'tenant': tenant, 'account': 'wallet', 'available': {'$gte': amount}},
                                                 {'$inc': {'available': -amount, 'reserved': amount}}, session=session)
            if result.matched_count != 1:
                raise InsufficientFunds()
            self.db.operations.insert_one({**selector, 'amount': amount, 'state': 'reserved'}, session=session)
            return True
        with self.client.start_session() as session:
            return session.with_transaction(callback)

    def settle(self, tenant, operation):
        """Synthetic confirmed provider outcome, not an external PSP call."""
        selector = {'tenant': tenant, 'operation': operation}
        def callback(session):
            record = self.db.operations.find_one(selector, session=session)
            if record is None or record['state'] not in ('reserved', 'pending'):
                return False
            amount = record['amount']
            changed = self.db.accounts.update_one({'tenant': tenant, 'account': 'wallet', 'reserved': {'$gte': amount}},
                                                  {'$inc': {'reserved': -amount}}, session=session)
            if changed.matched_count != 1:
                raise RuntimeError('reservation missing')
            self.db.ledger.insert_many([{**selector, 'side': 'wallet', 'amount': -amount},
                                        {**selector, 'side': 'settlement', 'amount': amount}], session=session)
            changed = self.db.operations.update_one({**selector, 'state': {'$in': ['reserved', 'pending']}},
                                                    {'$set': {'state': 'confirmed'}}, session=session)
            if changed.matched_count != 1:
                raise RuntimeError('invalid transition')
            return True
        with self.client.start_session() as session:
            return session.with_transaction(callback)

    def test_compound_unique_index_and_tenant_isolation(self):
        from pymongo.errors import DuplicateKeyError
        self.assertTrue(self.reserve('a', 'same', 25)); self.assertTrue(self.reserve('b', 'same', 30))
        with self.assertRaises(DuplicateKeyError):
            self.db.operations.insert_one({'tenant': 'a', 'operation': 'same'})
        self.assertEqual(self.wallet('a')['available'], 75)
        self.assertEqual(self.wallet('b')['available'], 70)
        self.assertTrue(self.settle('a', 'same'))
        self.assertEqual(self.db.operations.find_one({'tenant':'b', 'operation':'same'})['state'], 'reserved')

    def test_transaction_rollback_and_commit(self):
        with self.client.start_session() as session:
            with self.assertRaisesRegex(RuntimeError, 'simulate interruption'):
                with session.start_transaction():
                    self.db.accounts.update_one({'tenant':'a','account':'wallet'}, {'$inc': {'available': -10}}, session=session)
                    self.db.operations.insert_one({'tenant':'a','operation':'aborted'}, session=session)
                    raise RuntimeError('simulate interruption')
        self.assertEqual(self.wallet()['available'], 100)
        self.assertIsNone(self.db.operations.find_one({'tenant':'a','operation':'aborted'}))
        self.assertTrue(self.reserve('a', 'committed', 10))
        self.assertEqual(self.wallet()['available'], 90)
        self.assertEqual(self.db.operations.find_one({'tenant':'a','operation':'committed'})['state'], 'reserved')

    def test_concurrent_reservations_separate_sessions(self):
        gate = threading.Barrier(2)
        def attempt(operation):
            gate.wait(timeout=5)
            try:
                return self.reserve('a', operation, 70)
            except InsufficientFunds:
                return False
        with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
            outputs = list(pool.map(attempt, ['one', 'two']))
        self.assertEqual(sorted(outputs), [False, True])
        self.assertEqual((self.wallet()['available'], self.wallet()['reserved']), (30, 70))
        self.assertEqual(self.db.operations.count_documents({'tenant':'a'}), 1)

    def test_replay_and_divergent_amount(self):
        self.assertTrue(self.reserve('a', 'event', 40))
        self.assertFalse(self.reserve('a', 'event', 40))
        with self.assertRaises(ValueError): self.reserve('a', 'event', 41)
        self.assertTrue(self.settle('a', 'event')); self.assertFalse(self.settle('a', 'event'))
        self.assertEqual((self.wallet()['available'], self.wallet()['reserved']), (60, 0))
        entries = list(self.db.ledger.find({'tenant':'a', 'operation':'event'}))
        self.assertEqual(len(entries), 2); self.assertEqual(sum(e['amount'] for e in entries), 0)

    def test_simulated_timeout_then_reconciliation(self):
        self.assertTrue(self.reserve('a', 'timeout', 35))
        # A transport timeout means unknown outcome: retain reservation, no ledger confirmation.
        changed = self.db.operations.update_one({'tenant':'a','operation':'timeout','state':'reserved'},
                                                {'$set': {'state':'pending'}})
        self.assertEqual(changed.matched_count, 1)
        self.assertEqual(self.db.ledger.count_documents({'tenant':'a'}), 0)
        self.assertEqual(self.wallet()['reserved'], 35)
        self.assertFalse(self.settle('b', 'timeout'))
        # Reconciliation supplies synthetic confirmation; duplicate delivery remains harmless.
        self.assertTrue(self.settle('a', 'timeout')); self.assertFalse(self.settle('a', 'timeout'))
        entries = list(self.db.ledger.find({'tenant':'a', 'operation':'timeout'}))
        self.assertEqual(len(entries), 2); self.assertEqual(sum(e['amount'] for e in entries), 0)
        self.assertEqual((self.wallet()['available'], self.wallet()['reserved']), (65, 0))

    def test_concurrent_same_operation_idempotency(self):
        gate = threading.Barrier(2)
        def attempt(_):
            gate.wait(timeout=5)
            return self.reserve('a', 'same-key', 20)
        with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
            outputs = list(pool.map(attempt, range(2)))
        self.assertEqual(sorted(outputs), [False, True])
        self.assertEqual((self.wallet()['available'], self.wallet()['reserved']), (80, 20))
        self.assertEqual(self.db.operations.count_documents({'tenant':'a','operation':'same-key'}), 1)


if __name__ == '__main__':
    unittest.main(verbosity=2)
