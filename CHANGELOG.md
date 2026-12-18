# Changelog

Todas as mudanças relevantes do Sentinela ficam registradas aqui.
O formato segue o [Keep a Changelog](https://keepachangelog.com/pt-BR/1.1.0/) e as versões seguem o [SemVer](https://semver.org/lang/pt-BR/).

## [Não lançado]

### Adicionado

- Plano de arquitetura, padrões de trabalho, diário de engenharia e ADRs iniciais.
- Esqueleto das camadas com regras de dependência conferidas pelo `import-linter`.
- CI com ruff, mypy, import-linter, pytest e gitleaks; pre-commit e Dependabot.
- Modelo de domínio imutável (`ServiceView`, `Snapshot`, `Event`, `SLOStatus`, `BudgetStatus`) com unidades inteiras estritas.
- Cenário em YAML validado (`scenarios/fixo-basico.yaml`), com erro claro para campo faltando, campo desconhecido e unidade errada.
- Dependências de execução: `pydantic` e `pyyaml`.
- Motor do simulador por tick, em 7 fases fixas e determinístico pela semente, com `advance(max_ticks, stop_on_events)`.
