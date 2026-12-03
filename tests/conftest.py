"""Configuração global dos testes.

Regra do projeto: testes nunca chamam rede nem LLM de verdade. Antes de cada teste,
apagamos as variáveis de ambiente com chaves e as que ligam o LLM.
"""

import pytest

VARIAVEIS_SENSIVEIS = (
    "OPENROUTER_API_KEY",
    "GROQ_API_KEY",
    "LANGFUSE_PUBLIC_KEY",
    "LANGFUSE_SECRET_KEY",
    "SENTINELA_LLM_DECIDE",
)


@pytest.fixture(autouse=True)
def ambiente_isolado(monkeypatch: pytest.MonkeyPatch) -> None:
    for nome in VARIAVEIS_SENSIVEIS:
        monkeypatch.delenv(nome, raising=False)
