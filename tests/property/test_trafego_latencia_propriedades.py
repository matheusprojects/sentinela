"""Propriedades do modelo de tráfego e latência (issue #3)."""

import random

from hypothesis import given, settings
from hypothesis import strategies as st

from sentinela.simulator.engine import Engine
from sentinela.simulator.phases import queue_latency_ms, saturation_error_bp, smoothed_noise_bp
from tests.fabricas import loja

utilizacao = st.integers(min_value=0, max_value=100_000)
base_ms = st.integers(min_value=0, max_value=10_000)


@given(base=base_ms, u=utilizacao)
def test_latencia_da_fila_nunca_e_negativa_nem_passa_do_teto(base: int, u: int) -> None:
    assert 0 <= queue_latency_ms(base, u) <= base * 20


@given(base=base_ms, a=utilizacao, b=utilizacao)
def test_mais_utilizacao_nunca_diminui_a_latencia_nem_o_erro(base: int, a: int, b: int) -> None:
    menor, maior = sorted((a, b))
    assert queue_latency_ms(base, menor) <= queue_latency_ms(base, maior)
    assert saturation_error_bp(menor) <= saturation_error_bp(maior)


@given(anterior=st.integers(min_value=-10_000, max_value=10_000), amplitude=st.integers(0, 10_000), seed=st.integers())
def test_ruido_fica_dentro_da_amplitude(anterior: int, amplitude: int, seed: int) -> None:
    assert -amplitude <= smoothed_noise_bp(anterior, amplitude, random.Random(seed)) <= amplitude


@settings(max_examples=40, deadline=None)
@given(
    seed=st.integers(min_value=0, max_value=2**32),
    servico=st.sampled_from(["web", "catalogo", "checkout", "pagamentos", "banco", "recomendacoes"]),
    extra=st.integers(min_value=1, max_value=10),
    pico=st.integers(min_value=300, max_value=4_000),
)
def test_mais_replicas_nunca_pioram_a_latencia(seed: int, servico: str, extra: int, pico: int) -> None:
    cenario = loja(pico_rps=pico, duration_ticks=60)
    mais = tuple(
        s.model_copy(update={"replicas": s.replicas + extra}) if s.name == servico else s for s in cenario.services
    )
    base = Engine.from_seed(cenario, seed)
    reforcado = Engine.from_seed(cenario.model_copy(update={"services": mais}), seed)
    while not base.finished:
        a, b = base.step(), reforcado.step()
        for svc in a.services:
            assert b.service(svc.name).latency_p95_ms <= svc.latency_p95_ms
            assert b.service(svc.name).error_rate_bp <= svc.error_rate_bp
