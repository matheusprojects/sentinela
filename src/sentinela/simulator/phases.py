"""As sete fases de um tick, na ordem fixa de docs/arquitetura.md, seção 8.2.

Tráfego, latência, erros e propagação seguem o modelo da issue #3: ruído com memória em torno da
curva diária, fila que cresce cada vez mais rápido acima de ~70% de utilização, erros de saturação
perto do limite e quem chama sentindo a lentidão das dependências. Os modelos são funções puras
(`smoothed_noise_bp`, `queue_latency_ms`, `saturation_error_bp`) testadas com Hypothesis.
Incidentes ainda são a versão mínima (issue #4). Toda aleatoriedade vem de `ctx.rng`, sempre na
mesma ordem: um sorteio por tick, na fase de tráfego.
"""

from __future__ import annotations

import random
from collections.abc import Callable
from dataclasses import dataclass, replace

from sentinela.simulator.scenario import Scenario, ServiceSpec, TrafficPoint
from sentinela.simulator.state import Event, EventCode, ServiceState, SimState

FULL_BP = 10_000  # 100% em pontos-base
QUEUE_START_BP = 7_000  # acima de ~70% de utilização a fila começa a crescer
QUEUE_SHAPE_BP = 3_000  # escala da curva da fila: em 85% a fila soma meia latência de base
MAX_QUEUE_FACTOR = 20  # fila cheia (100% ou mais): a fila soma até 20x a latência de base
SATURATION_START_BP = 9_000  # acima de 90% começam os timeouts
SATURATION_FULL_ERROR_BP = 100  # erro de saturação ao chegar em 100% de utilização (1%)
MAX_UTILIZATION_BP = 100_000  # teto para serviço sem capacidade (0 réplicas com tráfego)
NOISE_MEMORY_BP = 8_000  # o ruído de tráfego guarda 80% do valor do tick anterior
P95_MIN_CALL_RATIO_BP = 500  # dependência chamada por menos de 5% das requisições não move o p95
OPTIONAL_DEPENDENCY_TIMEOUT_MS = 200  # quem chama desiste de uma dependência não essencial e segue sem ela
TELEMETRY_DELAYED_TICKS = 2
BUDGET_WARNING_BP = 8_000  # anuncia orçamento apertando a partir de 80% gasto


@dataclass(frozen=True, slots=True)
class TickContext:
    """O que uma fase pode usar além do estado: o cenário, o sorteador e o tick simulado."""

    scenario: Scenario
    rng: random.Random
    tick: int  # o tick que está sendo simulado (começa em 0)


Phase = Callable[[SimState, TickContext], SimState]


def traffic(state: SimState, ctx: TickContext) -> SimState:
    """Tráfego de usuários pela curva com ruído suave, descendo pelas dependências.

    O ruído tem memória (`smoothed_noise_bp`): o tráfego oscila em ondas de alguns minutos em vez
    de pular de um minuto para o outro, e nunca passa de `noise_bp` em torno da curva. O serviço
    de entrada recebe o tráfego de usuários; cada dependente recebe a soma do tráfego dos
    chamadores vezes a proporção de chamadas (`call_ratio_bp`).
    """
    noise_bp = smoothed_noise_bp(state.traffic_noise_bp, ctx.scenario.traffic.noise_bp, ctx.rng)
    user_rps = curve_rps(ctx.scenario.traffic.curve, ctx.tick) * (FULL_BP + noise_bp) // FULL_BP
    specs = ctx.scenario.services_by_name
    incoming = dict.fromkeys(specs, 0)
    incoming[ctx.scenario.traffic.entry_service] += user_rps
    for name in reversed(dependencies_first(ctx.scenario.services)):  # chamadores antes dos dependentes
        for dep in specs[name].depends_on:
            incoming[dep.service] += incoming[name] * dep.call_ratio_bp // FULL_BP
    services = state.services_by_name()
    for name, svc in services.items():
        services[name] = replace(svc, traffic_rps=incoming[name])
    return replace(state.with_services(services), traffic_noise_bp=noise_bp)


def incidents(state: SimState, ctx: TickContext) -> SimState:
    """Sem incidentes por enquanto (issue #4)."""
    return state


def capacity(state: SimState, ctx: TickContext) -> SimState:
    """Capacidade = réplicas x capacidade por réplica; utilização em pontos-base."""
    services = state.services_by_name()
    for name, svc in services.items():
        capacity_rps = svc.replicas * svc.capacity_rps_per_replica
        services[name] = replace(
            svc, capacity_rps=capacity_rps, utilization_bp=utilization_bp(svc.traffic_rps, capacity_rps)
        )
    return state.with_services(services)


def latency_and_errors(state: SimState, ctx: TickContext) -> SimState:
    """Latência própria = base + fila; erro próprio = base + saturação + o que passa da capacidade."""
    specs = ctx.scenario.services_by_name
    services = state.services_by_name()
    for name, svc in services.items():
        spec = specs[name]
        overflow_rps = max(0, svc.traffic_rps - svc.capacity_rps)
        overflow_bp = overflow_rps * FULL_BP // svc.traffic_rps if svc.traffic_rps else 0
        error_bp = combine_error_bp(spec.base_error_rate_bp, saturation_error_bp(svc.utilization_bp))
        services[name] = replace(
            svc,
            latency_p95_ms=spec.base_latency_ms + queue_latency_ms(spec.base_latency_ms, svc.utilization_bp),
            error_rate_bp=combine_error_bp(error_bp, overflow_bp),
        )
    return state.with_services(services)


def propagation(state: SimState, ctx: TickContext) -> SimState:
    """Quem chama sente as dependências, das folhas para cima.

    - Latência: soma a pior latência entre as dependências chamadas por pelo menos 5% das
      requisições (abaixo disso, a chamada não aparece no p95). Uma dependência não essencial
      pesa no máximo `OPTIONAL_DEPENDENCY_TIMEOUT_MS`: quem chama desiste dela e segue sem ela.
    - Erro: herda o erro das dependências essenciais na proporção das chamadas (com
      `call_ratio_bp` de 5000, metade das requisições passa pela dependência). A não essencial
      (ex.: recomendações) degrada sem derrubar quem chama.
    """
    specs = ctx.scenario.services_by_name
    services = state.services_by_name()
    for name in dependencies_first(ctx.scenario.services):
        deps = specs[name].depends_on
        if not deps:
            continue
        svc = services[name]
        error_bp = svc.error_rate_bp
        slowest_ms = 0
        for dep in deps:
            dep_state = services[dep.service]
            essential = specs[dep.service].essential
            if dep.call_ratio_bp >= P95_MIN_CALL_RATIO_BP:
                dep_ms = dep_state.latency_p95_ms
                slowest_ms = max(slowest_ms, dep_ms if essential else min(dep_ms, OPTIONAL_DEPENDENCY_TIMEOUT_MS))
            if essential:
                called_bp = min(dep.call_ratio_bp, FULL_BP)
                error_bp = combine_error_bp(error_bp, dep_state.error_rate_bp * called_bp // FULL_BP)
        services[name] = replace(svc, latency_p95_ms=svc.latency_p95_ms + slowest_ms, error_rate_bp=error_bp)
    return state.with_services(services)


def slo_and_cost(state: SimState, ctx: TickContext) -> SimState:
    """Soma réplica-minutos (custo) e conta os ticks fora do SLO de cada serviço."""
    specs = ctx.scenario.services_by_name
    services = state.services_by_name()
    for name, svc in services.items():
        bad = slo_breached(specs[name], svc)
        services[name] = replace(
            svc, replica_minutes=svc.replica_minutes + svc.replicas, slo_bad_ticks=svc.slo_bad_ticks + int(bad)
        )
    return state.with_services(services)


def announce_events(state: SimState, ctx: TickContext) -> SimState:
    """Anuncia os sintomas que começaram neste tick (só a borda de subida, para não repetir)."""
    specs = ctx.scenario.services_by_name
    symptoms: set[tuple[str, str]] = set()
    for svc in state.services:
        slo = specs[svc.name].slo
        if svc.latency_p95_ms > slo.latency_p95_target_ms:
            symptoms.add((EventCode.LATENCY_HIGH, svc.name))
        if svc.error_rate_bp > FULL_BP - slo.availability_target_bp:
            symptoms.add((EventCode.ERROR_RATE_HIGH, svc.name))
    if state.telemetry_age_ticks > TELEMETRY_DELAYED_TICKS:
        symptoms.add((EventCode.TELEMETRY_DELAYED, ""))
    limit_cent = ctx.scenario.budget.limit_cent
    if limit_cent and state.cost_cent * FULL_BP >= limit_cent * BUDGET_WARNING_BP:
        symptoms.add((EventCode.BUDGET_NEAR_LIMIT, ""))
    started = sorted(symptoms - set(state.active_symptoms))
    events = tuple(Event(tick=ctx.tick, code=EventCode(code), service=service) for code, service in started)
    return replace(state, active_symptoms=tuple(sorted(symptoms)), events=events)


@dataclass(frozen=True, slots=True)
class Phases:
    """As fases de um tick. A ordem dos campos é a ordem de execução e não muda."""

    traffic: Phase = traffic
    incidents: Phase = incidents
    capacity: Phase = capacity
    latency_and_errors: Phase = latency_and_errors
    propagation: Phase = propagation
    slo_and_cost: Phase = slo_and_cost
    events: Phase = announce_events

    def in_order(self) -> tuple[Phase, ...]:
        """As fases na ordem fixa do tick."""
        return (
            self.traffic,
            self.incidents,
            self.capacity,
            self.latency_and_errors,
            self.propagation,
            self.slo_and_cost,
            self.events,
        )


def smoothed_noise_bp(previous_bp: int, amplitude_bp: int, rng: random.Random) -> int:
    """Próximo valor do ruído de tráfego: 80% do anterior mais um choque sorteado, sem passar de ±amplitude.

    O choque vai até metade da amplitude. Sempre faz exatamente um sorteio, mesmo com amplitude 0,
    para a sequência do sorteador não depender do cenário.
    """
    shock_bp = _scale_toward_zero(rng.randint(-amplitude_bp, amplitude_bp), FULL_BP // 2)
    kept_bp = _scale_toward_zero(previous_bp, NOISE_MEMORY_BP)
    return max(-amplitude_bp, min(amplitude_bp, kept_bp + shock_bp))


def queue_latency_ms(base_latency_ms: int, utilization_bp: int) -> int:
    """Latência extra da fila: zero até 70% de utilização, crescendo cada vez mais rápido até 100%.

    Forma `base x excesso² / (folga x 3000)`, com excesso = utilização - 70% e folga = 100% -
    utilização: em 85% soma meia base, em 95% umas 4 bases, e a partir de 100% fica no teto de
    `MAX_QUEUE_FACTOR` bases (fila cheia; o que não cabe vira erro). Nunca negativa e nunca
    diminui quando a utilização sobe.
    """
    ceiling_ms = base_latency_ms * MAX_QUEUE_FACTOR
    if utilization_bp >= FULL_BP:
        return ceiling_ms
    excess_bp = max(0, utilization_bp - QUEUE_START_BP)
    slack_bp = FULL_BP - utilization_bp
    return min(ceiling_ms, base_latency_ms * excess_bp * excess_bp // (slack_bp * QUEUE_SHAPE_BP))


def saturation_error_bp(utilization_bp: int) -> int:
    """Erro de timeout perto do limite: zero até 90%, subindo em linha reta até 1% em 100% (e parando ali).

    Acima de 100% o que passa da capacidade é recusado e conta à parte, em `latency_and_errors`.
    """
    excess_bp = min(max(0, utilization_bp - SATURATION_START_BP), FULL_BP - SATURATION_START_BP)
    return SATURATION_FULL_ERROR_BP * excess_bp // (FULL_BP - SATURATION_START_BP)


def curve_rps(curve: tuple[TrafficPoint, ...], tick: int) -> int:
    """Tráfego de usuários no tick, interpolando em linha reta entre os pontos (e mantendo o último)."""
    previous = curve[0]
    for point in curve[1:]:
        if tick < point.tick:
            span = point.tick - previous.tick
            return previous.rps + (point.rps - previous.rps) * (tick - previous.tick) // span
        previous = point
    return previous.rps


def dependencies_first(services: tuple[ServiceSpec, ...]) -> tuple[str, ...]:
    """Ordena os serviços das folhas para quem chama. Empates pelo nome, para não depender do arquivo.

    O cenário já recusa ciclos; se mesmo assim houver um, lança ValueError.
    """
    pending = {s.name: {d.service for d in s.depends_on} for s in services}
    order: list[str] = []
    while pending:
        ready = sorted(name for name, deps in pending.items() if not deps)
        if not ready:
            raise ValueError(f"ciclo de dependências entre {sorted(pending)}")
        for name in ready:
            del pending[name]
            order.append(name)
        for deps in pending.values():
            deps.difference_update(ready)
    return tuple(order)


def slo_breached(spec: ServiceSpec, svc: ServiceState) -> bool:
    """True se o serviço está fora do SLO neste tick (latência acima da meta ou erro acima do permitido)."""
    allowed_error_bp = FULL_BP - spec.slo.availability_target_bp
    return svc.latency_p95_ms > spec.slo.latency_p95_target_ms or svc.error_rate_bp > allowed_error_bp


def utilization_bp(traffic_rps: int, capacity_rps: int) -> int:
    """Tráfego sobre capacidade em pontos-base, com teto quando não há capacidade."""
    if capacity_rps == 0:
        return MAX_UTILIZATION_BP if traffic_rps else 0
    return min(traffic_rps * FULL_BP // capacity_rps, MAX_UTILIZATION_BP)


def _scale_toward_zero(value: int, fraction_bp: int) -> int:
    """`value x fraction_bp / 10000` arredondando para zero, para o ruído negativo não puxar para baixo."""
    scaled = abs(value) * fraction_bp // FULL_BP
    return scaled if value >= 0 else -scaled


def combine_error_bp(a_bp: int, b_bp: int) -> int:
    """Chance de falhar em pelo menos um de dois passos independentes: a + b - a·b."""
    return a_bp + b_bp - a_bp * b_bp // FULL_BP
