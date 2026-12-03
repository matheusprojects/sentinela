# ADR 0005: Ferramentas de qualidade e fluxo de trabalho

- **Status:** aceito
- **Data:** 2026-12-03
- **Decisão no diário:** D-9

## Contexto

O projeto é feito por uma pessoa, mas precisa ter o padrão de um time: regras que não dependem de memória, histórico legível e nenhuma chave vazada.

## Decisão

- **Ambiente:** `uv` com `uv.lock` versionado.
- **Qualidade:** `ruff` (lint e formatação), `mypy --strict`, `import-linter` (camadas), `pytest` + `hypothesis` + `pytest-cov`.
- **Proteções:** `pre-commit` com `gitleaks` e bloqueio de commit direto na `main`; CI com as mesmas checagens; Dependabot semanal.
- **Git:** GitHub Flow, `main` protegida, branches `<tipo>/<fase>-<descricao>`, Conventional Commits em português, PR pequeno com modelo, squash and merge, tags SemVer por fase.

## Alternativas consideradas

| Alternativa | Prós | Contras |
|---|---|---|
| pip + requirements.txt | Conhecido | Sem lock confiável, lento |
| Git Flow (develop, release) | Estruturado | Pesado demais para uma pessoa e entregas contínuas |
| **uv + GitHub Flow (escolhida)** | Rápido, reproduzível, padrão atual | Ferramenta nova para aprender |

## Consequências

- O CI é a fonte da verdade: se ele barra, não entra.
- Detalhes do dia a dia ficam em `CONTRIBUTING.md`.
