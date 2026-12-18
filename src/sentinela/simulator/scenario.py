"""Cenário da rodada: a configuração da loja simulada, lida de `scenarios/*.yaml`.

O cenário fica no simulador, e não no domínio, porque é a "verdade" do ambiente: a partir da
issue #4 ele também descreve os incidentes, e os agentes nunca podem enxergá-lo
(docs/arquitetura.md, seção 5). Aqui só se transforma texto em modelo validado; ler o arquivo
do disco é trabalho de `adapters/sim/scenario_file.py`.
"""

from collections.abc import Mapping
from itertools import pairwise
from typing import Literal, Self

import yaml
from pydantic import Field, ValidationError, model_validator

from sentinela.domain import DomainModel
from sentinela.domain.units import BasisPoints, Cents, Count, Milliseconds, Replicas, Rps, Tick, Ticks

DEFAULT_DURATION_TICKS = 480
"""Rodada padrão: 8 horas simuladas (1 tick = 1 minuto)."""


class ScenarioError(ValueError):
    """Cenário inválido. A mensagem lista cada problema com o caminho do campo no YAML."""


class Region(DomainModel):
    """Região de nuvem. Uma é a principal; a outra é a reserva para failover."""

    name: str = Field(min_length=1)
    role: Literal["primary", "standby"]


class Dependency(DomainModel):
    """Chamada de um serviço para outro.

    `call_ratio_bp` é a fração das requisições do chamador que geram uma chamada ao dependente:
    10.000 bp = toda requisição chama o dependente uma vez.
    """

    service: str = Field(min_length=1)
    call_ratio_bp: BasisPoints


class SLO(DomainModel):
    """Meta de um serviço na rodada."""

    availability_target_bp: BasisPoints
    latency_p95_target_ms: Milliseconds


class ServiceSpec(DomainModel):
    """Um serviço da loja no início da rodada."""

    name: str = Field(min_length=1)
    region: str = Field(min_length=1)
    essential: bool = Field(strict=True)
    replicas: Replicas
    min_replicas: Replicas
    max_replicas: Replicas
    capacity_rps_per_replica: Rps = Field(gt=0)
    base_latency_ms: Milliseconds
    base_error_rate_bp: BasisPoints
    cost_cent_per_replica_hour: Cents
    version: str = Field(min_length=1)
    previous_version: str | None = None
    depends_on: tuple[Dependency, ...] = ()
    slo: SLO

    @model_validator(mode="after")
    def _replica_bounds(self) -> Self:
        if not self.min_replicas <= self.replicas <= self.max_replicas:
            raise ValueError(
                f"réplicas iniciais fora dos limites: precisa de min_replicas ({self.min_replicas})"
                f" <= replicas ({self.replicas}) <= max_replicas ({self.max_replicas})"
            )
        names = [dep.service for dep in self.depends_on]
        if self.name in names:
            raise ValueError(f"'{self.name}' depende de si mesmo")
        if len(names) != len(set(names)):
            raise ValueError(f"dependência repetida em '{self.name}': {names}")
        return self


class TrafficPoint(DomainModel):
    """Ponto da curva de tráfego: no `tick`, a entrada recebe `rps`. Entre pontos, interpolação linear."""

    tick: Tick
    rps: Rps


class Traffic(DomainModel):
    """Tráfego de usuários que entra pelo serviço `entry_service`.

    `noise_bp` é a amplitude do ruído sorteado pela semente: 500 bp = ±5% em torno da curva.
    """

    entry_service: str = Field(min_length=1)
    curve: tuple[TrafficPoint, ...] = Field(min_length=2)
    noise_bp: BasisPoints = 0

    @model_validator(mode="after")
    def _curve_is_ordered(self) -> Self:
        if self.curve[0].tick != 0:
            raise ValueError(f"a curva precisa começar no tick 0, começa no {self.curve[0].tick}")
        ticks = [point.tick for point in self.curve]
        if any(b <= a for a, b in pairwise(ticks)):
            raise ValueError(f"os ticks da curva precisam ser estritamente crescentes: {ticks}")
        return self


class Budget(DomainModel):
    """Orçamento de custo da rodada inteira."""

    limit_cent: Cents = Field(gt=0)


class Scenario(DomainModel):
    """Cenário completo e validado, inclusive nas referências entre seções."""

    name: str = Field(min_length=1)
    description: str = ""
    seed: Count
    duration_ticks: Ticks = Field(default=DEFAULT_DURATION_TICKS, gt=0)
    regions: tuple[Region, ...] = Field(min_length=1)
    services: tuple[ServiceSpec, ...] = Field(min_length=1)
    traffic: Traffic
    budget: Budget

    @model_validator(mode="after")
    def _cross_references(self) -> Self:
        problems: list[str] = []
        region_names = [r.name for r in self.regions]
        service_names = [s.name for s in self.services]
        problems += _duplicates("regions", region_names)
        problems += _duplicates("services", service_names)
        primaries = [r.name for r in self.regions if r.role == "primary"]
        if len(primaries) != 1:
            problems.append(f"regions: precisa de exatamente 1 região 'primary', há {len(primaries)}")
        for service in self.services:
            if service.region not in region_names:
                problems.append(f"services.{service.name}.region: região desconhecida '{service.region}'")
            problems += [
                f"services.{service.name}.depends_on: serviço desconhecido '{dep.service}'"
                for dep in service.depends_on
                if dep.service not in service_names
            ]
        if self.traffic.entry_service not in service_names:
            problems.append(f"traffic.entry_service: serviço desconhecido '{self.traffic.entry_service}'")
        last_tick = self.traffic.curve[-1].tick
        if last_tick > self.duration_ticks:
            problems.append(f"traffic.curve: último ponto no tick {last_tick}, depois do fim ({self.duration_ticks})")
        if not problems:
            problems += _cycles(self.services)
        if problems:
            raise ValueError("; ".join(problems))
        return self

    @property
    def primary_region(self) -> str:
        """Nome da região principal."""
        return next(r.name for r in self.regions if r.role == "primary")

    @property
    def services_by_name(self) -> Mapping[str, ServiceSpec]:
        """Serviços indexados pelo nome, na ordem do arquivo."""
        return {s.name: s for s in self.services}


def _duplicates(section: str, names: list[str]) -> list[str]:
    repeated = sorted({n for n in names if names.count(n) > 1})
    return [f"{section}: nome repetido '{n}'" for n in repeated]


def _cycles(services: tuple[ServiceSpec, ...]) -> list[str]:
    """Acha ciclos no grafo de dependências (busca em profundidade com três cores)."""
    graph = {s.name: [d.service for d in s.depends_on] for s in services}
    state: dict[str, int] = {}  # 1 = visitando, 2 = terminado

    def visit(node: str, path: list[str]) -> list[str] | None:
        state[node] = 1
        for nxt in graph[node]:
            if state.get(nxt) == 1:
                return [*path[path.index(nxt) :], nxt]
            if nxt not in state and (cycle := visit(nxt, [*path, nxt])):
                return cycle
        state[node] = 2
        return None

    for name in graph:
        if name not in state and (cycle := visit(name, [name])):
            return [f"services: dependência circular {' -> '.join(cycle)}"]
    return []


def parse_scenario(text: str, source: str = "<texto>") -> Scenario:
    """Lê um cenário em YAML e devolve o modelo validado.

    Levanta `ScenarioError` com uma linha por problema (`<source>: <campo>: <motivo>`), seja YAML
    malformado, campo faltando, campo desconhecido, unidade errada ou referência quebrada.
    """
    try:
        data = yaml.safe_load(text)
    except yaml.YAMLError as exc:
        raise ScenarioError(f"{source}: YAML inválido: {exc}") from exc
    if not isinstance(data, dict):
        raise ScenarioError(f"{source}: o cenário precisa ser um mapeamento YAML (chave: valor)")
    try:
        return Scenario.model_validate(data)
    except ValidationError as exc:
        raise ScenarioError(_format_errors(source, exc, data)) from exc


def _format_errors(source: str, exc: ValidationError, data: dict[str, object]) -> str:
    lines = [f"{source}: cenário inválido ({exc.error_count()} problema(s))"]
    for error in exc.errors(include_url=False):
        location = _location(error["loc"], data)
        message = _translate(error["type"], error["msg"])
        lines.append(f"  - {location}: {message}")
    return "\n".join(lines)


def _location(loc: tuple[int | str, ...], data: object) -> str:
    """Caminho legível do campo: `services.web.replicas` no lugar de `services.0.replicas`."""
    parts: list[str] = []
    node = data
    for part in loc:
        label = str(part)
        if isinstance(part, int) and isinstance(node, list) and part < len(node):
            node = node[part]
            if isinstance(node, dict) and isinstance(node.get("name"), str):
                label = node["name"]
        elif isinstance(part, str) and isinstance(node, dict):
            node = node.get(part)
        else:
            node = None
        parts.append(label)
    return ".".join(parts) or "(raiz)"


_MESSAGES = {
    "missing": "campo obrigatório faltando",
    "extra_forbidden": "campo desconhecido (confira o nome e a unidade no sufixo: _ms, _cent, _bp, _rps, _tick)",
    "int_type": "precisa ser um número inteiro (unidades inteiras, ADR 0004)",
    "bool_type": "precisa ser true ou false",
    "string_type": 'precisa ser texto (use aspas em versões como "1.0")',
    "model_type": "precisa ser uma seção com campos (chave: valor)",
    "tuple_type": "precisa ser uma lista",
    "literal_error": "valor não permitido",
}


def _translate(error_type: str, original: str) -> str:
    if error_type == "value_error":
        return original.removeprefix("Value error, ")
    if error_type == "literal_error":
        return f"{_MESSAGES[error_type]}: {original}"
    return _MESSAGES.get(error_type, original)
