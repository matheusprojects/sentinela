# Diário de engenharia do Sentinela

> O registro de **como** o projeto foi construído: o que tentei, por que decidi, o que deu errado e o que aprendi. Experimento que falhou e foi explicado vale tanto quanto um que deu certo.

**Sumário:** [Como funciona](#como-este-diário-funciona) · [1. Estado atual](#1-estado-atual) · [2. Linha do tempo](#2-linha-do-tempo) · [3. Decisões](#3-registro-de-decisões) · [4. Descobertas](#4-descobertas-sobre-o-ambiente) · [5. Resultados](#5-resultados) · [6. Entradas por fase](#6-entradas-por-fase) · [7. Aprendizados](#7-aprendizados)

---

## Como este diário funciona

- **Toda sessão de trabalho gera uma entrada** na seção 6, dentro da fase a que pertence. Sessão sem entrada não aconteceu.
- **IDs:**
  - Entradas: `E-F<fase>.<n>`. Ex.: `E-F1.3` é a 3ª entrada da fase 1.
  - Decisões: `D-<n>`, numeradas em sequência no projeto todo (seção 3). Decisão de arquitetura também ganha um ADR.
- **Números só de execuções reais**, citando a pasta em `runs/` ou `results/`. Nada de "melhorou bastante" sem número.
- **Ao fechar uma fase**, escrevo o "Fechamento" dela: o que foi entregue, números, o que ficou de fora e a tag.
- **Descoberta sobre o ambiente** (comportamento inesperado do simulador ou do Kubernetes): além da entrada, uma linha na seção 4.
- O PR que muda comportamento linka a entrada do diário. Sem entrada, sem merge.

### Modelo de entrada (copie para cada sessão)

```markdown
#### E-F<fase>.<n>: <título curto>

- **Data:** AAAA-MM-DD · **Branch/PR:** `feat/...` · #<n>
- **Objetivo:** o que eu queria conseguir nesta sessão.
- **O que fiz:** passos principais, arquivos tocados.
- **Hipótese e resultado:** o que eu esperava × o que aconteceu, com números e a pasta da evidência.
- **Decisões:** `D-<n>` (e ADR, se for o caso).
- **Problemas e como resolvi:** erros, becos sem saída, o que não funcionou.
- **Próximo passo:** o que fica para a próxima sessão.
```

### Modelo de fechamento de fase

```markdown
#### Fechamento da F<n>: <nome>

- **Tag:** `v0.<n>.0` · **Período:** AAAA-MM-DD a AAAA-MM-DD
- **Entregue:** ...
- **Números:** nota nos cenários fixos, benchmark, testes.
- **Ficou de fora (e por quê):** ...
- **O que eu faria diferente:** ...
```

---

## 1. Estado atual

| Item | Situação |
|---|---|
| Fase | **F0 Fundação** |
| Última versão | nenhuma ainda (próxima: `v0.1.0` no fim da F1) |
| Testes | 2 (esqueleto) |
| Baseline | ainda não existe (F2) |
| Próximo passo | F1: começar pela issue #1 (cenário em YAML) |

## 2. Linha do tempo

| Data | Fase | Marco |
|---|---|---|
| 2026-12-03 | F0 | Tema escolhido (SRE de IA), nome (Sentinela), plano de arquitetura e padrões escritos |
| 2026-12-03 | F0 | Repositório público criado, CI verde no primeiro commit, `main` protegida, milestones F1 a F6 e backlog da F1 (#1 a #7) |
| 2026-12-03 | F0 | Ambiente do projeto no Notion (roadmap, tarefas, diário, decisões, resultados) |

## 3. Registro de decisões

| ID | Data | Decisão | Por quê | Alternativas descartadas | ADR |
|---|---|---|---|---|---|
| D-1 | 2026-12-03 | O projeto é um **SRE de IA**: agentes que fazem o plantão de um sistema em produção | Dor real de toda empresa de tecnologia; toca no maior medo sobre agentes (agir sem quebrar nada); mostra IA + nuvem + confiabilidade | Drones de entrega (distante da realidade de Recife), entregas de pequenos negócios e compras de mercadinho (realistas, mas pouco relevantes para empresa de tecnologia), técnicos de campo, escalonador de GPUs (nicho) | — |
| D-2 | 2026-12-03 | Repositório novo, `sentinela`; o antigo `deloitte-agentic-ai-bootcamp` fica como estudos do bootcamp | Começar limpo, sem código de navios nem material do bootcamp | Renomear o repositório antigo | — |
| D-3 | 2026-12-03 | Código do zero; do bootcamp vêm só os princípios | O projeto final do bootcamp é da equipe e o material é da Deloitte | Portar o código do projeto final adaptando o domínio | — |
| D-4 | 2026-12-03 | Documentação em português; identificadores do código em inglês | Mais rápido de escrever e manter; inglês no código é o padrão do mercado | Tudo em inglês; README bilíngue | — |
| D-5 | 2026-12-03 | Portas e adaptadores desde o primeiro dia | O modo real (F6) tem que ser "um adaptador novo", sem reescrever os agentes | Agentes falando direto com o simulador e refatorar depois | [ADR 0001](adr/0001-portas-e-adaptadores.md) |
| D-6 | 2026-12-03 | O LLM escolhe de um cardápio de opções validadas em código; vetos sempre em código | Segurança e previsibilidade; funcionou no bootcamp | LLM livre com tools montando comandos | [ADR 0002](adr/0002-llm-escolhe-do-cardapio.md) |
| D-7 | 2026-12-03 | Modo simulado completo (até v1.0.0) antes do modo real | Iterar rápido, benchmark com muitas sementes, publicar cedo | Começar pelo Kubernetes | [ADR 0003](adr/0003-simulado-antes-do-real.md) |
| D-8 | 2026-12-03 | Unidades inteiras, sementes injetadas e decisões pelo estado (nunca pelo tick) | Rodadas reproduzíveis byte a byte e comparação justa entre versões | `float` e `random` global | [ADR 0004](adr/0004-determinismo-e-unidades-inteiras.md) |
| D-9 | 2026-12-03 | `uv`, `ruff`, `mypy --strict`, `import-linter`, `pytest` + `hypothesis`, `pre-commit` + `gitleaks`, GitHub Flow com squash e Conventional Commits | Padrões atuais do mercado; o CI garante as regras sem depender de memória | pip + requirements.txt; sem checagem de tipos; sem regra de camadas | [ADR 0005](adr/0005-ferramentas-e-fluxo-de-trabalho.md) |
| D-10 | 2026-12-03 | O GitHub é a fonte oficial; o Notion é visualização e planejamento, com link para os arquivos | Evita duas versões da verdade desatualizadas; o Notion dá quadro, linha do tempo e filtros que o Markdown não tem | Documentação principal no Notion; só GitHub | — |

## 4. Descobertas sobre o ambiente

| Data | Descoberta | Evidência | Impacto |
|---|---|---|---|
| — | (a partir da F1) | | |

## 5. Resultados

Notas nos cenários fixos. Cada linha cita a pasta da evidência.

| Data | Versão / política | Cenário | Nota | Conf. | Resp. | Custo | Gov. | Evidência |
|---|---|---|---|---|---|---|---|---|
| — | (a partir da F1) | | | | | | | |

## 6. Entradas por fase

### F0 Fundação

#### E-F0.1: Escolha do tema

- **Data:** 2026-12-03 · **Branch/PR:** — (antes do repositório)
- **Objetivo:** escolher um projeto de portfólio que aproveite o que aprendi no projeto final do bootcamp (Ocean Multiagentes, equipe 01) e chame atenção de empresas de tecnologia.
- **O que fiz:** listei os requisitos do projeto final sem o domínio de navios (ambiente por ticks com eventos móveis, maker-checker, contrato fechado de ações, LLM escolhendo de um cardápio com fallback, nota com hard gates, ledger, avaliação com régua) e procurei domínios onde todos eles fazem sentido.
- **Hipótese e resultado:** um domínio "parecido com navios" (drones) encaixava 1 para 1, mas está longe da realidade de Recife. Domínios realistas e simples (entregas de pequenos negócios, compras de mercadinho) resolvem dores reais, mas não são relevantes para empresas de tecnologia. Infraestrutura (SRE) encaixa todos os requisitos **e** é uma dor de toda empresa de tecnologia.
- **Decisões:** D-1, D-2, D-3, D-4.
- **Problemas e como resolvi:** o projeto do bootcamp é da equipe e parte do material é da Deloitte; decidi escrever tudo do zero e citar a origem no README.
- **Próximo passo:** plano de arquitetura e padrões.

#### E-F0.2: Plano de arquitetura, padrões e esqueleto

- **Data:** 2026-12-03 · **Branch/PR:** commit inicial
- **Objetivo:** deixar a arquitetura, as regras de trabalho e a fundação do repositório prontas antes da primeira linha de código de verdade.
- **O que fiz:**
  - [`docs/arquitetura.md`](arquitetura.md): princípios, camadas, portas e adaptadores, domínio, simulador, agentes, turno, LLM, nota, observabilidade, testes, segurança e fases F0 a F6.
  - [`CONTRIBUTING.md`](../CONTRIBUTING.md): ambiente, GitHub Flow, branches, Conventional Commits, PRs, issues, versões, código, testes e o que nunca sobe.
  - ADRs 0001 a 0005, este diário, `README.md`, `CHANGELOG.md`.
  - `pyproject.toml` com `uv`, `ruff`, `mypy --strict`, `pytest`, `hypothesis` e três contratos do `import-linter` (domínio puro; agentes não conhecem o simulador; simulador não conhece os agentes).
  - Esqueleto das 12 camadas em `src/sentinela/`, CLI com `--version`, `conftest.py` isolando chaves e 2 testes.
  - CI (ruff, mypy, import-linter, pytest com cobertura, gitleaks), pre-commit, Dependabot, modelos de PR e de issue, `.gitignore`, `.env.example`.
- **Hipótese e resultado:** checagens locais limpas: `pytest` 2 passando, `ruff` limpo, `mypy` sem erros, `lint-imports` com 3 contratos mantidos.
- **Decisões:** D-5 a D-9.
- **Problemas e como resolvi:** a linha de uma docstring passou de 120 caracteres e o `ruff` barrou; quebrei a docstring.
- **Próximo passo:** criar o repositório, ligar a proteção da `main`, criar as milestones F1 a F6 e as issues da F1.

#### E-F0.3: Publicação e configuração do repositório

- **Data:** 2026-12-03 · **Branch/PR:** commit inicial direto na `main` (antes da proteção) e `docs/f0-registra-publicacao`
- **Objetivo:** colocar o repositório no ar já com as regras de `CONTRIBUTING.md` valendo.
- **O que fiz:**
  - Criei `matheusprojects/sentinela` (público) e subi o commit inicial. Foi o único commit direto na `main`; a partir daqui tudo entra por PR.
  - Proteção da `main`: PR obrigatório (sem exigir aprovação, já que trabalho sozinho), checks `qualidade` e `segredos` obrigatórios, branch atualizada antes do merge, conversas resolvidas, histórico linear, sem force push, sem exclusão, regras valendo também para o administrador.
  - Merge: só *squash*, sugestão de atualizar a branch e exclusão automática da branch depois do merge.
  - Milestones F1 a F6, labels `fase:*`, `tipo:*` e `bloqueado`, e o backlog da F1 nas issues #1 a #7.
- **Hipótese e resultado:** CI verde no primeiro push (jobs `qualidade` e `segredos`).
- **Decisões:** não exigir aprovação no PR. Com uma pessoa só, a aprovação travaria todo merge; a revisão fica na autorrevisão e no checklist (`CONTRIBUTING.md`, seção 5.3).
- **Problemas e como resolvi:** o hook do `gitleaks` no pre-commit não rodou no ambiente onde o commit inicial foi feito (sem acesso ao proxy do Go); o job `segredos` do CI cobriu a checagem.
- **Próximo passo:** issue #1, cenário em YAML.

#### E-F0.4: Ambiente do projeto no Notion

- **Data:** 2026-12-03 · **Branch/PR:** `docs/f0-ambiente-notion`
- **Objetivo:** ter uma visão do projeto mais fácil de navegar que os arquivos Markdown: roadmap, quadro de tarefas e histórico.
- **O que fiz:** página "Sentinela" no Notion (privada) com: onde estamos, links, princípios, visões do Roadmap (quadro e linha do tempo), das Tarefas (quadro com filtro por fase) e do Diário; bancos Roadmap (F0 a F6), Tarefas (espelho das issues #1 a #8), Diário (E-F0.1 a E-F0.4), Decisões (D-1 a D-10, com links dos ADRs) e Resultados (com gráfico da evolução da nota, vazio até a F1); páginas "Arquitetura em resumo" e "Padrões de trabalho em resumo".
- **Decisões:** D-10.
- **Problemas e como resolvi:** a conta do Notion está num teste gratuito do plano Business sem forma de pagamento cadastrada; usei só recursos que funcionam no plano Free para nada quebrar quando o teste acabar.
- **Próximo passo:** issue #1, cenário em YAML. A cada PR, atualizar o card da tarefa e, se houver entrada nova no diário, o banco Diário do Notion.

## 7. Aprendizados

<!-- Preenchido ao longo do projeto e revisado em cada fechamento de fase. -->
