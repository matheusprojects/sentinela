"""Propriedades do motor: qualquer semente reproduz a rodada byte a byte e o estado só tem inteiros."""

from hypothesis import given, settings
from hypothesis import strategies as st

from sentinela.simulator.engine import Engine
from tests.fabricas import loja


@settings(max_examples=40, deadline=None)
@given(seed=st.integers(min_value=0, max_value=2**63 - 1), ticks=st.integers(min_value=1, max_value=120))
def test_qualquer_semente_reproduz_o_estado_byte_a_byte(seed: int, ticks: int) -> None:
    a = Engine.from_seed(loja(), seed)
    b = Engine.from_seed(loja(), seed)
    relatorio_a = a.advance(ticks)
    relatorio_b = b.advance(ticks)
    assert a.state.to_bytes() == b.state.to_bytes()
    assert relatorio_a == relatorio_b


@settings(max_examples=40, deadline=None)
@given(seed=st.integers(min_value=0, max_value=2**32), noise_bp=st.integers(min_value=0, max_value=10_000))
def test_metricas_nunca_ficam_negativas(seed: int, noise_bp: int) -> None:
    motor = Engine.from_seed(loja(noise_bp=noise_bp), seed)
    motor.advance(60)
    for servico in motor.state.services:
        assert servico.traffic_rps >= 0
        assert servico.latency_p95_ms >= 0
        assert 0 <= servico.error_rate_bp <= 10_000
