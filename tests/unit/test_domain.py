"""Testes do modelo de domínio: imutabilidade, unidades inteiras e coerência entre campos."""

from typing import Any

import pytest
from pydantic import ValidationError

from sentinela.domain import BudgetStatus, CommandKind, Event, Limits, ServiceView, SLOStatus, Snapshot


def service(**overrides: Any) -> ServiceView:
    fields: dict[str, Any] = {
        "name": "checkout",
        "region": "sa-east",
        "replicas": 4,
        "min_replicas": 2,
        "max_replicas": 10,
        "capacity_rps_per_replica": 100,
        "traffic_rps": 300,
        "error_rate_bp": 150,
        "latency_p95_ms": 220,
        "version": "checkout-3.1.2",
        "previous_version": "checkout-3.1.1",
        "cost_cent_per_replica_hour": 60,
    }
    fields.update(overrides)
    return ServiceView(**fields)


def snapshot(**overrides: Any) -> Snapshot:
    fields: dict[str, Any] = {
        "round_id": "r-1",
        "tick": 12,
        "state_version": 3,
        "telemetry_age_ticks": 0,
        "services": {"checkout": service()},
        "budget": BudgetStatus(spent_cent=500, limit_cent=20_000),
    }
    fields.update(overrides)
    return Snapshot(**fields)


def test_service_view_e_imutavel() -> None:
    view = service()
    with pytest.raises(ValidationError):
        view.replicas = 5  # type: ignore[misc]


def test_mudanca_de_estado_gera_novo_objeto() -> None:
    view = service()
    scaled = view.model_copy(update={"replicas": 6})
    assert (view.replicas, scaled.replicas) == (4, 6)


@pytest.mark.parametrize("value", [4.0, 4.5, "4", True])
def test_unidade_inteira_recusa_float_texto_e_bool(value: object) -> None:
    with pytest.raises(ValidationError, match="replicas"):
        service(replicas=value)


def test_campo_com_unidade_errada_no_nome_e_recusado() -> None:
    with pytest.raises(ValidationError, match="Extra inputs are not permitted"):
        service(latency_p95_s=1)


@pytest.mark.parametrize("value", [-1, 10_001])
def test_pontos_base_ficam_entre_0_e_10000(value: int) -> None:
    with pytest.raises(ValidationError, match="error_rate_bp"):
        service(error_rate_bp=value)


def test_replicas_abaixo_do_minimo_sao_representaveis() -> None:
    # É o Hard Gate que o boletim precisa enxergar, então o domínio não pode esconder.
    assert service(replicas=1).replicas == 1


def test_replicas_acima_do_maximo_sao_recusadas() -> None:
    with pytest.raises(ValidationError, match="acima de max_replicas"):
        service(replicas=11)


def test_minimo_maior_que_maximo_e_recusado() -> None:
    with pytest.raises(ValidationError, match="min_replicas"):
        service(min_replicas=12, replicas=10)


def test_capacidade_total_em_rps() -> None:
    assert service(replicas=4, capacity_rps_per_replica=100).capacity_rps == 400


def test_limites_das_acoes_permitidas() -> None:
    view = service(allowed={CommandKind.SCALE: Limits(min_value=2, max_value=10), CommandKind.HOLD: Limits()})
    assert view.allowed[CommandKind.SCALE].max_value == 10
    with pytest.raises(ValidationError, match="min_value"):
        Limits(min_value=5, max_value=2)


def test_snapshot_indexa_servicos_pelo_nome() -> None:
    with pytest.raises(ValidationError, match="contém o serviço 'checkout'"):
        snapshot(services={"web": service()})


def test_snapshot_recusa_slo_de_servico_inexistente() -> None:
    slo = SLOStatus(availability_target_bp=9_990, latency_p95_target_ms=500, error_budget_remaining_bp=10_000)
    with pytest.raises(ValidationError, match="slo para serviços inexistentes"):
        snapshot(slo={"pagamentos": slo})


def test_snapshot_marca_telemetria_atrasada_acima_de_2_ticks() -> None:
    assert not snapshot(telemetry_age_ticks=2).telemetry_is_stale
    assert snapshot(telemetry_age_ticks=3).telemetry_is_stale


def test_snapshot_guarda_eventos_em_tupla() -> None:
    event = Event(code="HIGH_LATENCY", since_tick=10, service="checkout", message="p95 alto em checkout")
    snap = snapshot(active_events=[event])
    assert snap.active_events == (event,)


def test_orcamento_restante_pode_ficar_negativo() -> None:
    assert BudgetStatus(spent_cent=21_000, limit_cent=20_000).remaining_cent == -1_000


def test_snapshot_ida_e_volta_em_json() -> None:
    snap = snapshot(services={"checkout": service(allowed={CommandKind.SCALE: Limits(min_value=2, max_value=10)})})
    assert Snapshot.model_validate_json(snap.model_dump_json()) == snap
