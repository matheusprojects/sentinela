"""Motor do simulador: avança tick a tick, determinístico pela semente (ADR 0004)."""

from __future__ import annotations

import random
from collections.abc import Collection
from dataclasses import dataclass, replace
from enum import StrEnum

from sentinela.simulator.phases import Phases, TickContext
from sentinela.simulator.scenario import Scenario
from sentinela.simulator.state import Event, SimState, initial_state


class StopReason(StrEnum):
    """Por que um `advance` parou."""

    EVENT = "EVENT"  # apareceu um evento pedido em `stop_on_events`
    MAX_TICKS = "MAX_TICKS"  # andou o máximo de ticks pedido
    ROUND_END = "ROUND_END"  # a rodada acabou


@dataclass(frozen=True, slots=True)
class AdvanceReport:
    """O que aconteceu num `advance`: de onde até onde andou, por que parou e os eventos anunciados."""

    start_tick: int
    end_tick: int
    stop_reason: StopReason
    events: tuple[Event, ...]

    @property
    def ticks_advanced(self) -> int:
        """Quantos ticks foram simulados."""
        return self.end_tick - self.start_tick


class Engine:
    """Roda uma rodada. Toda aleatoriedade sai do `random.Random` recebido; nada de relógio nem `random` global."""

    def __init__(self, scenario: Scenario, rng: random.Random, phases: Phases | None = None) -> None:
        self._scenario = scenario
        self._rng = rng
        self._phases = phases or Phases()
        self._state = initial_state(scenario)

    @classmethod
    def from_seed(cls, scenario: Scenario, seed: int | None = None, phases: Phases | None = None) -> Engine:
        """Cria o motor com um `random.Random(seed)` próprio; sem `seed`, usa a semente do cenário."""
        return cls(scenario, random.Random(scenario.seed if seed is None else seed), phases)  # noqa: S311 (simulação, não criptografia)

    @property
    def state(self) -> SimState:
        """O estado atual (imutável)."""
        return self._state

    @property
    def finished(self) -> bool:
        """True quando a rodada chegou ao último tick."""
        return self._state.tick >= self._scenario.duration_ticks

    def step(self) -> SimState:
        """Simula um tick, passando pelas sete fases na ordem fixa, e devolve o novo estado."""
        if self.finished:
            raise RuntimeError(f"rodada encerrada no tick {self._state.tick}")
        ctx = TickContext(scenario=self._scenario, rng=self._rng, tick=self._state.tick)
        state = self._state
        for phase in self._phases.in_order():
            state = phase(state, ctx)
        self._state = replace(state, tick=ctx.tick + 1)
        return self._state

    def advance(self, max_ticks: int, stop_on_events: Collection[str] = ()) -> AdvanceReport:
        """Avança até `max_ticks` ticks, parando antes se surgir um evento com código em `stop_on_events`.

        O tick que anunciou o evento é simulado por inteiro; o motor para logo depois dele.
        Devolve um `AdvanceReport` com todos os eventos anunciados no caminho.
        """
        if max_ticks < 1:
            raise ValueError("max_ticks deve ser >= 1")
        start = self._state.tick
        events: list[Event] = []
        reason = StopReason.MAX_TICKS
        for _ in range(max_ticks):
            if self.finished:
                reason = StopReason.ROUND_END
                break
            state = self.step()
            events.extend(state.events)
            if any(e.code in stop_on_events for e in state.events):
                reason = StopReason.EVENT
                break
        else:
            if self.finished:
                reason = StopReason.ROUND_END
        return AdvanceReport(start_tick=start, end_tick=self._state.tick, stop_reason=reason, events=tuple(events))
