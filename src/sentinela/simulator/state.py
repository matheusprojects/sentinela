"""Estado interno do simulador: imutável, só inteiros e serializável byte a byte."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field, replace
from enum import StrEnum

from sentinela.simulator.scenario import Scenario

MINUTES_PER_HOUR = 60


class EventCode(StrEnum):
    """Sintomas que o ambiente anuncia. Nunca a causa (docs/arquitetura.md, seção 8.4)."""

    LATENCY_HIGH = "LATENCY_HIGH"
    ERROR_RATE_HIGH = "ERROR_RATE_HIGH"
    TELEMETRY_DELAYED = "TELEMETRY_DELAYED"
    BUDGET_NEAR_LIMIT = "BUDGET_NEAR_LIMIT"


@dataclass(frozen=True, slots=True, order=True)
class Event:
    """Um sintoma que começou num tick. `service` vazio quando o sintoma é da rodada toda."""

    tick: int
    code: EventCode
    service: str = ""


@dataclass(frozen=True, slots=True)
class ServiceState:
    """Um serviço ao fim de um tick."""

    name: str
    region: str
    replicas: int
    capacity_rps_per_replica: int
    cost_cent_per_replica_hour: int
    capacity_rps: int = 0
    traffic_rps: int = 0
    utilization_bp: int = 0
    latency_p95_ms: int = 0
    error_rate_bp: int = 0
    replica_minutes: int = 0  # soma das réplicas de cada tick; o custo sai daqui sem perder centavo
    slo_bad_ticks: int = 0

    @property
    def cost_cent(self) -> int:
        """Custo acumulado do serviço em centavos (arredondado para baixo)."""
        return self.replica_minutes * self.cost_cent_per_replica_hour // MINUTES_PER_HOUR


@dataclass(frozen=True, slots=True)
class SimState:
    """Foto completa do ambiente. `tick` conta os ticks já simulados."""

    tick: int
    services: tuple[ServiceState, ...]  # sempre em ordem de nome
    telemetry_age_ticks: int = 0
    traffic_noise_bp: int = 0  # ruído de tráfego do último tick; o próximo parte dele (ruído com memória)
    active_symptoms: tuple[tuple[str, str], ...] = ()  # (código, serviço) ativos, ordenados
    events: tuple[Event, ...] = field(default=())  # sintomas que começaram no último tick

    @property
    def cost_cent(self) -> int:
        """Custo acumulado da rodada em centavos."""
        return sum(s.cost_cent for s in self.services)

    def service(self, name: str) -> ServiceState:
        """Devolve o serviço pelo nome (KeyError se não existir)."""
        for service in self.services:
            if service.name == name:
                return service
        raise KeyError(name)

    def with_services(self, services: dict[str, ServiceState]) -> SimState:
        """Devolve uma cópia com os serviços trocados, mantendo a ordem por nome."""
        return replace(self, services=tuple(services[name] for name in sorted(services)))

    def services_by_name(self) -> dict[str, ServiceState]:
        """Os serviços num dicionário, para as fases editarem."""
        return {s.name: s for s in self.services}

    def to_bytes(self) -> bytes:
        """Serialização canônica (JSON ordenado, sem espaços). Base do teste de determinismo."""
        return canonical_bytes(asdict(self))


def initial_state(scenario: Scenario) -> SimState:
    """Estado antes do primeiro tick, direto do cenário."""
    services = {
        s.name: ServiceState(
            name=s.name,
            region=s.region,
            replicas=s.replicas,
            capacity_rps_per_replica=s.capacity_rps_per_replica,
            cost_cent_per_replica_hour=s.cost_cent_per_replica_hour,
        )
        for s in scenario.services
    }
    return SimState(tick=0, services=()).with_services(services)


def canonical_bytes(value: object) -> bytes:
    """JSON canônico em UTF-8. Recusa `float`, que quebraria a comparação entre máquinas (ADR 0004)."""
    _reject_floats(value)
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()


def _reject_floats(value: object) -> None:
    if isinstance(value, float):
        raise TypeError(f"float no estado do simulador: {value!r}")
    if isinstance(value, dict):
        for item in value.values():
            _reject_floats(item)
    elif isinstance(value, list | tuple):
        for item in value:
            _reject_floats(item)
