"""Unidades inteiras do projeto (ADR 0004).

Cada tipo é um `int` estrito: `float`, `bool` e texto são recusados, sem conversão silenciosa.
A unidade fica no nome do campo (`_ms`, `_cent`, `_bp`, `_rps`, `replicas`, `_tick`); converter
para outras unidades só nas bordas (boletim, painel).
"""

from typing import Annotated, Final

from pydantic import Field, Strict

BASIS_POINTS_FULL: Final = 10_000
"""100% em pontos-base: 150 bp = 1,50%."""

Tick = Annotated[int, Strict(), Field(ge=0)]
"""Instante da rodada. 1 tick = 1 minuto simulado."""

Ticks = Annotated[int, Strict(), Field(ge=0)]
"""Quantidade de ticks (duração, idade)."""

Milliseconds = Annotated[int, Strict(), Field(ge=0)]
Cents = Annotated[int, Strict(), Field(ge=0)]
"""Dinheiro em centavos de real."""

Rps = Annotated[int, Strict(), Field(ge=0)]
"""Requisições por segundo."""

Replicas = Annotated[int, Strict(), Field(ge=0)]

BasisPoints = Annotated[int, Strict(), Field(ge=0, le=BASIS_POINTS_FULL)]
"""Fração de 0 a 10.000 pontos-base (0% a 100%)."""

Count = Annotated[int, Strict(), Field(ge=0)]
"""Contador genérico (versão de estado, semente)."""
