"""Modelos puros do domínio (Service, Snapshot, Command, Proposal, Review, SLO). Não importa nenhuma outra camada.

Todos são imutáveis (Pydantic `frozen`) e usam unidades inteiras com a unidade no nome (ADR 0004).
"""

from sentinela.domain.base import DomainModel
from sentinela.domain.service import CommandKind, Limits, ServiceView
from sentinela.domain.snapshot import STALE_TELEMETRY_TICKS, BudgetStatus, Event, SLOStatus, Snapshot

__all__ = [
    "STALE_TELEMETRY_TICKS",
    "BudgetStatus",
    "CommandKind",
    "DomainModel",
    "Event",
    "Limits",
    "SLOStatus",
    "ServiceView",
    "Snapshot",
]
