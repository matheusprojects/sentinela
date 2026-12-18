"""Modelo de tráfego, latência, erros e propagação (issue #3)."""

import random
from dataclasses import replace
from itertools import pairwise
from pathlib import Path

from sentinela.adapters.sim.scenario_file import load_scenario
from sentinela.simulator.engine import Engine
from sentinela.simulator.phases import (
    MAX_QUEUE_FACTOR,
    OPTIONAL_DEPENDENCY_TIMEOUT_MS,
    TickContext,
    propagation,
    queue_latency_ms,
    saturation_error_bp,
    smoothed_noise_bp,
)
from sentinela.simulator.scenario import Dependency
from sentinela.simulator.state import EventCode, initial_state
from tests.fabricas import loja

RAIZ = Path(__file__).resolve().parents[2]


def test_fila_nao_pesa_ate_70_por_cento() -> None:
    assert [queue_latency_ms(100, u) for u in (0, 3_000, 7_000)] == [0, 0, 0]


def test_fila_cresce_cada_vez_mais_rapido_perto_do_limite() -> None:
    # 85%: meia base; 95%: ~4 bases; 99%: perto do teto
    assert queue_latency_ms(100, 8_500) == 50
    assert queue_latency_ms(100, 9_500) == 416
    assert queue_latency_ms(100, 9_900) == MAX_QUEUE_FACTOR * 100
    degraus = [queue_latency_ms(100, u) - queue_latency_ms(100, u - 500) for u in range(7_500, 9_501, 500)]
    assert degraus == sorted(degraus)


def test_fila_cheia_fica_no_teto() -> None:
    assert queue_latency_ms(30, 10_000) == queue_latency_ms(30, 50_000) == 30 * MAX_QUEUE_FACTOR


def test_saturacao_comeca_em_90_por_cento_e_para_em_1_por_cento() -> None:
    assert [saturation_error_bp(u) for u in (0, 9_000, 9_500, 10_000, 40_000)] == [0, 0, 50, 100, 100]


def test_ruido_guarda_memoria_e_respeita_a_amplitude() -> None:
    rng = random.Random(7)
    valores = [0]
    for _ in range(2_000):
        valores.append(smoothed_noise_bp(valores[-1], 500, rng))
    assert all(-500 <= v <= 500 for v in valores)
    # com memória, um minuto parece com o anterior: o salto médio é bem menor que a amplitude
    saltos = [abs(b - a) for a, b in pairwise(valores)]
    assert sum(saltos) / len(saltos) < 200
    # e o ruído não puxa para um lado só
    assert abs(sum(valores) / len(valores)) < 100


def test_ruido_sem_amplitude_e_zero_mas_ainda_sorteia() -> None:
    a, b = random.Random(1), random.Random(1)
    assert smoothed_noise_bp(0, 0, a) == 0
    b.randint(0, 0)
    assert a.random() == b.random()


def test_dependencia_nao_essencial_pesa_no_maximo_o_timeout_e_nao_passa_erro() -> None:
    cenario = loja()
    estado = initial_state(cenario)
    servicos = estado.services_by_name()
    for nome, svc in servicos.items():
        servicos[nome] = replace(svc, latency_p95_ms=10, error_rate_bp=0)
    servicos["recomendacoes"] = replace(servicos["recomendacoes"], latency_p95_ms=5_000, error_rate_bp=9_000)
    depois = propagation(estado.with_services(servicos), TickContext(cenario, random.Random(0), 0))
    web = depois.service("web")
    assert web.latency_p95_ms == 10 + OPTIONAL_DEPENDENCY_TIMEOUT_MS
    assert web.error_rate_bp == 0


def test_dependencia_rara_nao_move_o_p95_mas_passa_erro() -> None:
    cenario = loja()
    web = cenario.services[0]
    rara = (Dependency(service="checkout", call_ratio_bp=400),)
    cenario = cenario.model_copy(
        update={"services": (web.model_copy(update={"depends_on": rara}), *cenario.services[1:])}
    )
    estado = initial_state(cenario)
    servicos = estado.services_by_name()
    for nome, svc in servicos.items():
        servicos[nome] = replace(svc, latency_p95_ms=10, error_rate_bp=0)
    servicos["checkout"] = replace(servicos["checkout"], latency_p95_ms=900, error_rate_bp=5_000)
    depois = propagation(estado.with_services(servicos), TickContext(cenario, random.Random(0), 0))
    assert depois.service("web").latency_p95_ms == 10
    assert depois.service("web").error_rate_bp == 5_000 * 400 // 10_000


def test_servico_lento_contamina_quem_depende_dele() -> None:
    # banco com metade das réplicas fica acima de 100%: catalogo e checkout sentem, web também
    cenario = loja(noise_bp=0, pico_rps=900)
    servicos = tuple(s.model_copy(update={"replicas": 1}) if s.name == "banco" else s for s in cenario.services)
    lento = Engine.from_seed(cenario.model_copy(update={"services": servicos}), 7)
    normal = Engine.from_seed(cenario, 7)
    lento.advance(240)
    normal.advance(240)
    for nome in ("banco", "catalogo", "checkout", "web"):
        assert lento.state.service(nome).latency_p95_ms > normal.state.service(nome).latency_p95_ms
        assert lento.state.service(nome).error_rate_bp > normal.state.service(nome).error_rate_bp
    assert lento.state.service("recomendacoes") == normal.state.service("recomendacoes")


def test_fixo_basico_fica_dentro_do_slo_o_dia_todo() -> None:
    cenario = load_scenario(RAIZ / "scenarios" / "fixo-basico.yaml")
    motor = Engine.from_seed(cenario)
    relatorio = motor.advance(cenario.duration_ticks)
    assert {s.name: s.slo_bad_ticks for s in motor.state.services} == dict.fromkeys(cenario.services_by_name, 0)
    assert not any(e.code in (EventCode.LATENCY_HIGH, EventCode.ERROR_RATE_HIGH) for e in relatorio.events)


def test_fixo_basico_tem_folga_de_erro_em_checkout_e_web() -> None:
    cenario = load_scenario(RAIZ / "scenarios" / "fixo-basico.yaml")
    estado = Engine.from_seed(cenario).step()
    permitido = {s.name: 10_000 - s.slo.availability_target_bp for s in cenario.services}
    for nome in ("checkout", "web"):
        assert estado.service(nome).error_rate_bp < permitido[nome]
