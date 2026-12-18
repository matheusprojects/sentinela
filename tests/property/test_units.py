"""Propriedades das unidades inteiras (ADR 0004), em milhares de valores sorteados."""

from hypothesis import given
from hypothesis import strategies as st
from pydantic import TypeAdapter, ValidationError

from sentinela.domain.units import BASIS_POINTS_FULL, BasisPoints, Milliseconds

bp = TypeAdapter(BasisPoints)
ms = TypeAdapter(Milliseconds)


@given(st.integers(min_value=0, max_value=BASIS_POINTS_FULL))
def test_pontos_base_validos_passam_sem_mudar(value: int) -> None:
    assert bp.validate_python(value) == value


@given(st.integers().filter(lambda v: not 0 <= v <= BASIS_POINTS_FULL))
def test_pontos_base_fora_da_faixa_sao_recusados(value: int) -> None:
    try:
        bp.validate_python(value)
    except ValidationError:
        return
    raise AssertionError(f"{value} deveria ser recusado")


@given(st.floats(allow_nan=True, allow_infinity=True))
def test_float_nunca_vira_unidade_inteira(value: float) -> None:
    try:
        ms.validate_python(value)
    except ValidationError:
        return
    raise AssertionError(f"{value!r} deveria ser recusado")
