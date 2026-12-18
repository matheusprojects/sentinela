"""Base comum dos modelos do domínio: imutáveis e sem campos desconhecidos."""

from pydantic import BaseModel, ConfigDict


class DomainModel(BaseModel):
    """Modelo imutável (`frozen`) que recusa campos que não conhece (`extra="forbid"`).

    Recusar campos extras é o que pega unidade errada no nome: `latency_p95_s` no lugar de
    `latency_p95_ms` vira erro de validação, em vez de ser ignorado em silêncio.
    """

    model_config = ConfigDict(frozen=True, extra="forbid")
