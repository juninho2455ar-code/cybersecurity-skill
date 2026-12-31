"""Propriedades locais determinísticas do gate; sem carga de rede."""
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier, Event
import unittest
from unittest.mock import patch
from uuid import UUID

from examples.operation_budget import (
    AdmissionDenied, BudgetUnavailable, CurrentIdentity, Limits,
    Operation, OperationBudget, WindowBudget,
)


class FakeClock:
    def __init__(self) -> None:
        self.now = 0

    def __call__(self) -> int:
        return self.now


class OperationBudgetTests(unittest.TestCase):
    def setUp(self):
        self.clock = FakeClock()
        self.storage = WindowBudget(Limits(), self.clock)
        self.budget = OperationBudget(self.storage)
        self.a = CurrentIdentity(UUID(int=1))
        self.b = CurrentIdentity(UUID(int=2))
        self.c = CurrentIdentity(UUID(int=3))

    def admit(self, context, operation):
        with self.budget.admit(context, operation):
            return "effect"

    def test_legitimate_operations_with_distinct_costs(self):
        self.assertEqual(self.admit(self.a, Operation.READ), "effect")
        self.assertEqual(self.admit(self.a, Operation.EXPORT), "effect")
        self.assertEqual(self.admit(self.a, Operation.CHANGE_SETTINGS), "effect")
        self.assertEqual(self.storage.usage().aggregate_units, 6)
        self.assertEqual(self.storage.usage().tenants, 1)
        self.assertEqual(self.budget.in_flight(), 0)

    def test_exact_tenant_limit_denial_does_not_charge(self):
        self.admit(self.a, Operation.EXPORT)
        self.admit(self.a, Operation.EXPORT)
        with self.assertRaises(AdmissionDenied):
            self.admit(self.a, Operation.READ)
        self.assertEqual(self.admit(self.b, Operation.READ), "effect")
        self.assertEqual(self.storage.usage().aggregate_units, 7)

    def test_aggregate_limit_across_tenants(self):
        for account in (self.a, self.b):
            self.admit(account, Operation.EXPORT)
            self.admit(account, Operation.CHANGE_SETTINGS)
        with self.assertRaises(AdmissionDenied):
            self.admit(self.c, Operation.READ)
        self.assertEqual(self.storage.usage().aggregate_units, 10)
        self.assertEqual(self.storage.usage().tenants, 2)

    def test_window_boundary_expires_old_usage(self):
        self.admit(self.a, Operation.EXPORT)
        self.admit(self.a, Operation.EXPORT)
        self.clock.now = 59
        with self.assertRaises(AdmissionDenied):
            self.admit(self.a, Operation.READ)
        self.clock.now = 60
        self.admit(self.a, Operation.READ)
        self.assertEqual(self.storage.usage().aggregate_units, 1)
        self.assertEqual(self.storage.usage().window, 1)
        self.clock.now = 240
        self.admit(self.b, Operation.READ)
        self.assertEqual(self.storage.usage().aggregate_units, 1)
        self.assertEqual(self.storage.usage().tenants, 1)
        self.assertEqual(self.storage.usage().window, 4)

    def test_clock_regression_fails_closed_not_new_budget(self):
        self.clock.now = 120
        self.admit(self.a, Operation.READ)
        self.clock.now = 119
        with self.assertRaises(BudgetUnavailable):
            self.admit(self.a, Operation.CHANGE_SETTINGS)
        self.assertEqual(self.storage.usage().aggregate_units, 1)
        self.assertEqual(self.budget.in_flight(), 0)

    def test_invalid_clock_fails_closed(self):
        for invalid in (float("nan"), float("inf"), -1, "60", True):
            with self.subTest(invalid=invalid):
                self.clock.now = invalid
                with self.assertRaises(BudgetUnavailable):
                    self.admit(self.a, Operation.CHANGE_SETTINGS)
        self.assertEqual(self.storage.usage().aggregate_units, 0)
        self.assertEqual(self.budget.in_flight(), 0)

    def test_bounded_tenant_tracking_no_eviction_within_window(self):
        self.storage = WindowBudget(Limits(max_tracked_tenants=2), self.clock)
        self.budget = OperationBudget(self.storage)
        self.admit(self.a, Operation.READ)
        self.admit(self.b, Operation.READ)
        with self.assertRaises(AdmissionDenied):
            self.admit(self.c, Operation.READ)
        self.assertEqual(self.storage.usage().tenants, 2)
        self.assertEqual(self.storage.usage().aggregate_units, 2)
        self.clock.now = 60
        self.admit(self.c, Operation.READ)
        self.assertEqual(self.storage.usage().tenants, 1)

    def test_storage_failure_no_sensitive_operation_and_recovery(self):
        effects = []
        with patch.object(self.storage, "reserve", side_effect=OSError("synthetic")):
            with self.assertRaises(BudgetUnavailable):
                with self.budget.admit(self.a, Operation.CHANGE_SETTINGS):
                    effects.append("changed")
        self.assertEqual(effects, [])
        self.assertEqual(self.budget.in_flight(), 0)
        self.assertEqual(self.admit(self.a, Operation.CHANGE_SETTINGS), "effect")

    def test_storage_failure_also_denies_public_read_example(self):
        with patch.object(self.storage, "reserve", side_effect=BudgetUnavailable()):
            with self.assertRaises(BudgetUnavailable):
                self.admit(self.a, Operation.READ)
        self.assertEqual(self.budget.in_flight(), 0)

    def test_operation_exception_releases_slot_but_retains_cost(self):
        with self.assertRaises(ValueError):
            with self.budget.admit(self.a, Operation.EXPORT):
                raise ValueError("dependency simulated")
        self.assertEqual(self.budget.in_flight(), 0)
        self.assertEqual(self.storage.usage().aggregate_units, 3)
        self.admit(self.a, Operation.EXPORT)
        self.assertEqual(self.storage.usage().aggregate_units, 6)

    def test_same_tenant_concurrency_denied_without_charging(self):
        with self.budget.admit(self.a, Operation.READ):
            with self.assertRaises(AdmissionDenied):
                self.admit(self.a, Operation.CHANGE_SETTINGS)
            self.assertEqual(self.storage.usage().aggregate_units, 1)
        self.assertEqual(self.budget.in_flight(), 0)

    def test_concurrency_bound_two_worker_threads_and_window_change(self):
        # Sincronização por eventos; sem espera artificial ou carga.
        # Os timeouts somente evitam travamento do teste em caso de regressão.
        entered = [Event(), Event()]
        release = Event()

        def worker(context, index):
            with self.budget.admit(context, Operation.READ):
                entered[index].set()
                if not release.wait(timeout=2):
                    raise TimeoutError("parent did not release")

        with ThreadPoolExecutor(max_workers=2) as pool:
            workers = [pool.submit(worker, ctx, i)
                       for i, ctx in enumerate((self.a, self.b))]
            try:
                for event in entered:
                    self.assertTrue(event.wait(timeout=2))
                self.assertEqual(self.budget.in_flight(), 2)
                with self.assertRaises(AdmissionDenied):
                    self.admit(self.c, Operation.READ)
                self.clock.now = 60
                with self.assertRaises(AdmissionDenied):
                    self.admit(self.c, Operation.READ)
                self.assertEqual(self.storage.usage().aggregate_units, 2)
            finally:
                release.set()
            for future in workers:
                future.result(timeout=2)
        self.assertEqual(self.budget.in_flight(), 0)
        self.admit(self.c, Operation.READ)
        self.assertEqual(self.storage.usage().aggregate_units, 1)

    def test_concurrent_reservations_cannot_cross_aggregate_limit(self):
        self.storage = WindowBudget(
            Limits(tenant_units=3, aggregate_units=4), self.clock
        )
        self.budget = OperationBudget(self.storage)
        together = Barrier(2)

        def worker(context):
            together.wait(timeout=2)
            try:
                self.admit(context, Operation.EXPORT)
                return "accepted"
            except AdmissionDenied:
                return "denied"

        with ThreadPoolExecutor(max_workers=2) as pool:
            futures = [pool.submit(worker, context) for context in (self.a, self.b)]
            results = [future.result(timeout=2) for future in futures]
        self.assertCountEqual(results, ["accepted", "denied"])
        self.assertEqual(self.storage.usage().aggregate_units, 3)
        self.assertEqual(self.storage.usage().tenants, 1)
        self.assertEqual(self.budget.in_flight(), 0)

    def test_invalid_identity_and_operation_not_admitted(self):
        with self.assertRaises(BudgetUnavailable):
            self.admit(None, Operation.READ)
        with self.assertRaises(BudgetUnavailable):
            self.admit(self.a, "read")
        self.assertEqual(self.budget.in_flight(), 0)
        self.assertEqual(self.storage.usage().aggregate_units, 0)

    def test_invalid_configuration_is_not_silent(self):
        for args in (
            {"tenant_units": True},
            {"window_seconds": 0},
            {"max_tracked_tenants": -1},
            {"tenant_units": 11},
        ):
            with self.subTest(args=args):
                with self.assertRaises(ValueError):
                    Limits(**args)


if __name__ == "__main__":
    unittest.main()
