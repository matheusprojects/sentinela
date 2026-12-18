"""O que os agentes recebem a cada turno: o estado anunciado do ambiente."""

from collections.abc import Mapping
from typing import Self

from pydantic import Field, model_validator

from sentinela.domain.base import DomainModel
from sentinela.domain.service import ServiceView
from sentinela.domain.units import BasisPoints, Cents, Count, Milliseconds, Tick, Ticks

STALE_TELEMETRY_TICKS = 2
"""Telemetria com idade acima disto está atrasada: só ações seguras."""


class Event(DomainModel):
    """Sintoma anunciado pelo ambiente. Nunca traz a causa (docs/arquitetura.md, seção 8.4)."""

    code: str = Field(min_length=1)
    since_tick: Tick
    service: str | None = None
    region: str | None = None
    message: str = ""


class SLOStatus(DomainModel):
    """Meta de um serviço e quanto do error budget da rodada ainda resta."""

    availability_target_bp: BasisPoints
    latency_p95_target_ms: Milliseconds
    error_budget_remaining_bp: BasisPoints


class BudgetStatus(DomainModel):
    """Custo acumulado da rodada contra o orçamento."""

    spent_cent: Cents
    limit_cent: Cents

    @property
    def remaining_cent(self) -> int:
        """Quanto ainda cabe no orçamento (negativo se estourou)."""
        return self.limit_cent - self.spent_cent


class Snapshot(DomainModel):
    """Fotografia de um turno. `services` e `slo` são indexados pelo nome do serviço."""

    round_id: str = Field(min_length=1)
    tick: Tick
    state_version: Count
    telemetry_age_ticks: Ticks
    services: Mapping[str, ServiceView]
    active_events: tuple[Event, ...] = ()
    slo: Mapping[str, SLOStatus] = Field(default_factory=dict)
    budget: BudgetStatus

    @model_validator(mode="after")
    def _keys_match_services(self) -> Self:
        for key, service in self.services.items():
            if key != service.name:
                raise ValueError(f"services['{key}'] contém o serviço '{service.name}'")
        unknown = sorted(set(self.slo) - set(self.services))
        if unknown:
            raise ValueError(f"slo para serviços inexistentes: {unknown}")
        return self

    @property
    def telemetry_is_stale(self) -> bool:
        """Métricas atrasadas demais para agir às cegas."""
        return self.telemetry_age_ticks > STALE_TELEMETRY_TICKS
