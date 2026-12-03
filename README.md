# Sentinela

[![CI](https://github.com/matheusprojects/sentinela/actions/workflows/ci.yml/badge.svg)](https://github.com/matheusprojects/sentinela/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/python-3.12%2B-blue)
![Fase](https://img.shields.io/badge/fase-F0%20funda%C3%A7%C3%A3o-lightgrey)

**Uma equipe de agentes de IA que faz o plantão (on-call) de um sistema em produção, sem nunca executar uma ação insegura.**

Os agentes leem métricas e eventos, diagnosticam incidentes (pico de tráfego, deploy com bug, região fora do ar), propõem ações como escalar, fazer rollback ou desviar tráfego, e **outro agente revisa cada proposta com regras em código** antes de ela ser aplicada. No fim da rodada sai um boletim com SLO, error budget, custo e tempo de resposta, e um post-mortem.

## Por que existe

Empresas querem usar IA para operar produção, mas têm medo de que ela quebre alguma coisa. O Sentinela mostra uma arquitetura em que:

- **o modelo propõe, o código confere:** o LLM escolhe entre opções que o código já simulou e validou;
- **maker-checker:** quem propõe nunca aprova a própria ação;
- **ações proibidas não existem:** não há como montar um comando para apagar dados ou desligar o monitoramento;
- **tudo é auditável:** cada proposta, revisão e comando vai para um ledger com hash encadeado.

## Como funciona

```mermaid
flowchart LR
    AMB["Produção<br/>(simulada ou Kubernetes)"] -->|métricas e eventos| D[Diagnóstico]
    D --> P["Capacidade · Mudanças · Custo<br/>propõem ações"]
    P --> G{"Guardião<br/>revisa com regras"}
    G -- aprova --> C[Coordenador monta o plano] -->|aplica| AMB
    G -- veta --> R[Replaneja uma vez] --> G
    C --> L[("Ledger")] --> B["Boletim e post-mortem"]
```

Dois modos, os mesmos agentes:

- **Simulado:** uma loja virtual fictícia simulada em Python, para rodar centenas de cenários e comparar políticas.
- **Real:** serviços de verdade num Kubernetes local, medidos pelo Prometheus, com falhas injetadas.

Detalhes em [docs/arquitetura.md](docs/arquitetura.md).

## Roteiro

| Fase | Entrega | Status |
|---|---|---|
| F0 Fundação | Repositório, padrões, CI, esqueleto das camadas | 🟡 em andamento |
| F1 Simulador | Loja simulada, incidentes, boletim com nota | ⚪ |
| F2 Agentes por regras | 6 agentes, Guardião, LangGraph, ledger, baseline | ⚪ |
| F3 LLM | Cardápio de opções, fallback, Langfuse, red team | ⚪ |
| F4 Avaliação e vitrine | Benchmark, painel, API, Docker (**v1.0.0**) | ⚪ |
| F5 Diferenciais | RAG em runbooks, MCP, memória, humano no loop | ⚪ |
| F6 Modo real | Kubernetes local, Prometheus, Grafana, chaos | ⚪ |

## Rodando localmente

Pré-requisitos: Python 3.12+ e [uv](https://docs.astral.sh/uv/).

```bash
git clone https://github.com/matheusprojects/sentinela.git
cd sentinela
uv sync
uv run pytest
uv run sentinela --version
```

## Documentação

- [Arquitetura](docs/arquitetura.md): princípios, camadas, agentes, simulador, nota e fases
- [Padrões de trabalho](CONTRIBUTING.md): branches, commits, PRs, código, testes e o que nunca sobe
- [Diário de engenharia](docs/diario-engenharia.md): o que foi feito, decidido e aprendido, sessão a sessão
- [Decisões de arquitetura (ADRs)](docs/adr/)

## Origem

Inspirado no projeto final que desenvolvi com a equipe 01 no Bootcamp de IA Agêntica da Deloitte (Recife, 2026), em que agentes operavam uma frota simulada. O Sentinela é outro domínio e outro ambiente, com código escrito do zero; do bootcamp vêm os princípios de maker-checker, "o modelo propõe, o código confere" e avaliação com régua.

## Licença

[MIT](LICENSE)
