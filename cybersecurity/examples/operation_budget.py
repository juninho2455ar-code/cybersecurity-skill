"""cybersecurity — exemplo local de orçamento de operações e admissão.

Python 3.11+, dependências da biblioteca padrão. Sem HTTP, rede ou dados reais.
Identidade previamente autorizada pelo serviço chamador; não é autenticação.
Apenas processo único e relógio monotônico, sem armazenamento distribuído.
"""
from __future__ import annotations

from contextlib import contextmanager
from dataclasses import dataclass
from enum import Enum
from math import isfinite
from threading import Lock
from time import monotonic
from types import MappingProxyType
from typing import Callable, Iterator
from uuid import UUID


class AdmissionDenied(RuntimeError):
    """Orçamento ou concorrência esgotados; nenhuma operação iniciada."""


class BudgetUnavailable(RuntimeError):
    """Não foi possível conferir orçamento; nenhuma operação iniciada."""


class Operation(Enum):
    READ = "read"
    EXPORT = "export"
    CHANGE_SETTINGS = "change_settings"


# Exemplo ilustrativo: pesos são definidos pelo serviço, nunca pelo cliente.
# Não representam uma medição de consumo real.
COST = MappingProxyType({
    Operation.READ: 1,
    Operation.EXPORT: 3,
    Operation.CHANGE_SETTINGS: 2,
})


@dataclass(frozen=True)
class CurrentIdentity:
    """Contexto verificado previamente pelo servidor; não aceitar do cliente."""

    tenant: UUID


@dataclass(frozen=True)
class Limits:
    tenant_units: int = 6
    aggregate_units: int = 10
    window_seconds: int = 60
    max_tracked_tenants: int = 8

    def __post_init__(self) -> None:
        for value in (
            self.tenant_units, self.aggregate_units, self.window_seconds,
            self.max_tracked_tenants,
        ):
            if type(value) is not int or value < 1:
                raise ValueError("Limite precisa ser inteiro positivo.")
        if self.tenant_units > self.aggregate_units:
            raise ValueError("Teto individual não pode exceder teto agregado.")


@dataclass(frozen=True)
class Usage:
    window: int | None
    aggregate_units: int
    tenants: int


class WindowBudget:
    """Contabilidade atômica em memória com janela fixa e capacidade limitada."""

    def __init__(
        self, limits: Limits, clock: Callable[[], float] = monotonic
    ) -> None:
        self.limits = limits
        self._clock = clock
        self._lock = Lock()
        self._last_clock: float | None = None
        self._window: int | None = None
        self._aggregate = 0
        self._tenant_used: dict[UUID, int] = {}

    def reserve(self, tenant: UUID, operation: Operation) -> None:
        if type(tenant) is not UUID or type(operation) is not Operation:
            raise BudgetUnavailable("Contexto da decisão inválido.")
        cost = COST[operation]
        # Todas as verificações e a mudança de estado sob a mesma trava.
        with self._lock:
            try:
                now = self._clock()
                if (
                    type(now) not in (int, float)
                    or not isfinite(now)
                    or now < 0
                    or (self._last_clock is not None and now < self._last_clock)
                ):
                    raise ValueError("Relógio inválido.")
                window = int(now // self.limits.window_seconds)
            except (ValueError, OverflowError, OSError, TypeError):
                raise BudgetUnavailable("Relógio do orçamento indisponível.") from None
            self._last_clock = now
            if self._window != window:
                self._tenant_used.clear()
                self._aggregate = 0
                self._window = window
            old_cost = self._tenant_used.get(tenant, 0)
            if (
                tenant not in self._tenant_used
                and len(self._tenant_used) >= self.limits.max_tracked_tenants
            ):
                raise AdmissionDenied("Capacidade de contabilização esgotada.")
            if old_cost + cost > self.limits.tenant_units:
                raise AdmissionDenied("Orçamento individual esgotado.")
            if self._aggregate + cost > self.limits.aggregate_units:
                raise AdmissionDenied("Orçamento agregado esgotado.")
            # Nada debitado nas recusas; operações admitidas não são reembolsadas
            # em caso de falha posterior, pois consumiram oportunidade e recursos.
            self._tenant_used[tenant] = old_cost + cost
            self._aggregate += cost

    def usage(self) -> Usage:
        """Snapshot diagnóstico local; não expõe identificadores de tenant."""
        with self._lock:
            return Usage(self._window, self._aggregate, len(self._tenant_used))


class OperationBudget:
    """Gate de duas operações em curso, máximo de uma por tenant.

    Sem filas ou espera por vaga; a trava protege apenas mudança curta de estado.
    Uma operação já admitida continua ocupando slot até o fim, mesmo se a janela
    de consumo virar enquanto ela estiver em execução.
    """

    GLOBAL_IN_FLIGHT = 2
    TENANT_IN_FLIGHT = 1

    def __init__(self, storage: WindowBudget) -> None:
        self._storage = storage
        self._gate = Lock()
        self._active_tenants: dict[UUID, int] = {}
        self._active = 0

    @contextmanager
    def admit(
        self, identity: CurrentIdentity, operation: Operation
    ) -> Iterator[None]:
        if type(identity) is not CurrentIdentity or type(identity.tenant) is not UUID:
            raise BudgetUnavailable("Identidade atual ausente.")
        if type(operation) is not Operation:
            raise BudgetUnavailable("Operação sem custo registrado.")
        tenant = identity.tenant
        with self._gate:
            existing = self._active_tenants.get(tenant, 0)
            if self._active >= self.GLOBAL_IN_FLIGHT:
                raise AdmissionDenied("Concorrência agregada esgotada.")
            if existing >= self.TENANT_IN_FLIGHT:
                raise AdmissionDenied("Concorrência individual esgotada.")
            self._active_tenants[tenant] = existing + 1
            self._active += 1
        try:
            try:
                self._storage.reserve(tenant, operation)
            except (BudgetUnavailable, OSError):
                # Todos os tipos falham fechados neste exemplo. O produto real
                # só pode adotar alternativa para baixo risco com aprovação.
                raise BudgetUnavailable("Controle obrigatório indisponível.") from None
            yield
        finally:
            with self._gate:
                remaining = self._active_tenants[tenant] - 1
                self._active -= 1
                if remaining:
                    self._active_tenants[tenant] = remaining
                else:
                    del self._active_tenants[tenant]

    def in_flight(self) -> int:
        with self._gate:
            return self._active


if __name__ == "__main__":
    from uuid import UUID

    # Identidades e ações fictícias; nenhum endpoint ou efeito real.
    gate = OperationBudget(WindowBudget(Limits(), lambda: 0))
    account = CurrentIdentity(UUID(int=1))
    with gate.admit(account, Operation.READ):
        if gate.in_flight() != 1:
            raise RuntimeError("Falha na admissão.")
    with gate.admit(account, Operation.EXPORT):
        pass
    if gate.in_flight() != 0:
        raise RuntimeError("Falha na liberação.")
    print("Demonstração local de orçamento validada.")
