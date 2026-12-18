"""Cenários prontos para os testes do simulador, montados em código (sem disco)."""

from sentinela.simulator.scenario import (
    SLO,
    Budget,
    Dependency,
    Region,
    Scenario,
    ServiceSpec,
    Traffic,
    TrafficPoint,
)


def _servico(
    name: str,
    *,
    replicas: int,
    capacity: int,
    latency_ms: int,
    depends_on: tuple[Dependency, ...] = (),
    essential: bool = True,
) -> ServiceSpec:
    return ServiceSpec(
        name=name,
        region="sa-east",
        essential=essential,
        replicas=replicas,
        min_replicas=1,
        max_replicas=20,
        capacity_rps_per_replica=capacity,
        base_latency_ms=latency_ms,
        base_error_rate_bp=10,
        cost_cent_per_replica_hour=35,
        version="v1",
        previous_version=None,
        depends_on=depends_on,
        slo=SLO(availability_target_bp=9_950, latency_p95_target_ms=400),
    )


def loja(*, seed: int = 7, duration_ticks: int = 480, noise_bp: int = 500, pico_rps: int = 900) -> Scenario:
    """A loja com os 6 serviços, tráfego subindo até `pico_rps` no meio da rodada e voltando."""
    return Scenario(
        name="loja-teste",
        description="Loja virtual para os testes do motor",
        seed=seed,
        duration_ticks=duration_ticks,
        regions=(Region(name="sa-east", role="primary"), Region(name="us-east", role="standby")),
        services=(
            _servico(
                "web",
                replicas=4,
                capacity=150,
                latency_ms=40,
                depends_on=(
                    Dependency(service="catalogo", call_ratio_bp=8_000),
                    Dependency(service="checkout", call_ratio_bp=1_500),
                    Dependency(service="recomendacoes", call_ratio_bp=6_000),
                ),
            ),
            _servico(
                "catalogo",
                replicas=3,
                capacity=200,
                latency_ms=30,
                depends_on=(Dependency(service="banco", call_ratio_bp=10_000),),
            ),
            _servico(
                "checkout",
                replicas=2,
                capacity=100,
                latency_ms=60,
                depends_on=(
                    Dependency(service="pagamentos", call_ratio_bp=10_000),
                    Dependency(service="banco", call_ratio_bp=10_000),
                ),
            ),
            _servico("pagamentos", replicas=2, capacity=100, latency_ms=120),
            _servico("banco", replicas=3, capacity=400, latency_ms=10),
            _servico("recomendacoes", replicas=2, capacity=200, latency_ms=80, essential=False),
        ),
        traffic=Traffic(
            entry_service="web",
            curve=(
                TrafficPoint(tick=0, rps=300),
                TrafficPoint(tick=duration_ticks // 2, rps=pico_rps),
                TrafficPoint(tick=duration_ticks, rps=300),
            ),
            noise_bp=noise_bp,
        ),
        budget=Budget(limit_cent=10_000),
    )
