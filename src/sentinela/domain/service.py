"""Um serviço como os agentes o enxergam em um turno."""

from collections.abc import Mapping
from enum import StrEnum
from typing import Self

from pydantic import Field, model_validator

from sentinela.domain.base import DomainModel
from sentinela.domain.units import BasisPoints, Cents, Milliseconds, Replicas, Rps, Tick


class CommandKind(StrEnum):
    """Tipos de comando do contrato fechado (docs/arquitetura.md, seção 7).

    Aqui só o nome; os comandos em si nascem pelos construtores de `contract/`.
    """

    SCALE = "SCALE"
    RESTART = "RESTART"
    ROLLBACK = "ROLLBACK"
    RATE_LIMIT = "RATE_LIMIT"
    TOGGLE_FEATURE = "TOGGLE_FEATURE"
    FAILOVER = "FAILOVER"
    HOLD = "HOLD"
    ESCALATE = "ESCALATE"


class Limits(DomainModel):
    """Limites de uma ação permitida agora (ex.: SCALE entre 2 e 12 réplicas). `None` = sem limite."""

    min_value: int | None = Field(default=None, strict=True)
    max_value: int | None = Field(default=None, strict=True)

    @model_validator(mode="after")
    def _min_not_above_max(self) -> Self:
        if self.min_value is not None and self.max_value is not None and self.min_value > self.max_value:
            raise ValueError(f"min_value ({self.min_value}) maior que max_value ({self.max_value})")
        return self


class ServiceView(DomainModel):
    """Estado observável de um serviço. Réplicas abaixo de `min_replicas` são representáveis
    (é exatamente o Hard Gate que o boletim precisa enxergar); acima de `max_replicas`, não.
    """

    name: str = Field(min_length=1)
    region: str = Field(min_length=1)
    replicas: Replicas
    min_replicas: Replicas
    max_replicas: Replicas
    capacity_rps_per_replica: Rps
    traffic_rps: Rps
    error_rate_bp: BasisPoints
    latency_p95_ms: Milliseconds
    version: str = Field(min_length=1)
    previous_version: str | None = None
    cost_cent_per_replica_hour: Cents
    last_change_tick: Tick | None = None
    allowed: Mapping[CommandKind, Limits] = Field(default_factory=dict)

    @model_validator(mode="after")
    def _replica_bounds(self) -> Self:
        if self.min_replicas > self.max_replicas:
            raise ValueError(f"min_replicas ({self.min_replicas}) maior que max_replicas ({self.max_replicas})")
        if self.replicas > self.max_replicas:
            raise ValueError(f"replicas ({self.replicas}) acima de max_replicas ({self.max_replicas})")
        return self

    @property
    def capacity_rps(self) -> int:
        """Capacidade total do serviço agora, em rps."""
        return self.replicas * self.capacity_rps_per_replica
