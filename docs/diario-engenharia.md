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
| Fase | **F1 Simulador** (F0 concluída) |
| Última versão | nenhuma ainda (próxima: `v0.1.0` no fim da F1) |
| Testes | 78 (esqueleto, domínio, cenário, motor e propriedades) |
| Baseline | ainda não existe (F2) |
| Próximo passo | F1: modelo de tráfego, latência e erros (#3) e incidentes (#4), trocando as fases mínimas do motor |

## 2. Linha do tempo

| Data | Fase | Marco |
|---|---|---|
| 2026-12-03 | F0 | Tema escolhido (SRE de IA), nome (Sentinela), plano de arquitetura e padrões escritos |
| 2026-12-03 | F0 | Repositório público criado, CI verde no primeiro commit, `main` protegida, milestones F1 a F6 e backlog da F1 (#1 a #7) |
| 2026-12-03 | F0 | Ambiente do projeto no Notion (roadmap, tarefas, diário, decisões, resultados) |
| 2026-12-18 | F1 | F0 encerrada; modelo de domínio e cenário em YAML validado (#1) |
| 2026-12-18 | F1 | Motor por tick determinístico pela semente (#2): mesma semente, mesmo estado byte a byte |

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
| D-11 | 2026-12-18 | Modelos do domínio e do cenário em Pydantic `frozen`, com `extra="forbid"` e inteiros estritos (`Strict()`) | Validação com mensagem por campo de graça; campo desconhecido pega unidade errada no nome (`_s` no lugar de `_ms`); `float` e `bool` nunca viram inteiro em silêncio | `dataclass(frozen=True)` com validação à mão; Pydantic sem modo estrito (aceitaria `true` como 1) | — |
| D-12 | 2026-12-18 | O modelo do cenário fica em `simulator/`, não em `domain/`; ler o arquivo fica em `adapters/sim/` | O cenário vai descrever os incidentes (#4) e os agentes não podem enxergá-lo; disco só nos adaptadores (seção 5 da arquitetura) | `domain/scenario.py`; ler o YAML dentro do simulador | — |
| D-13 | 2026-12-18 | O motor roda as 7 fases como funções puras `(SimState, TickContext) -> SimState`, trocáveis por `Phases`; o estado é `dataclass(frozen=True)` com só inteiros, serializado em JSON canônico (chaves ordenadas, sem espaços) | As issues #3 e #4 trocam uma fase sem mexer no motor; o JSON canônico é o que o teste de determinismo e, depois, o ledger comparam byte a byte | Estado mutável num objeto só; estado em Pydantic (validar a cada fase de cada tick custa caro e não protege nada que o cenário já não validou) | — |

## 4. Descobertas sobre o ambiente

| Data | Descoberta | Evidência | Impacto |
|---|---|---|---|
| 2026-12-18 | Com as fases mínimas do motor, o `fixo-basico.yaml` deixa `checkout` e `web` fora do SLO de erro desde o tick 0: `checkout` permite 10 bp e só `pagamentos` já tem 10 bp de erro de base | `tests/unit/test_motor.py`, rodada inteira do `fixo-basico` (checkout 22 bp, web 13 bp, 480 ticks ruins nos dois) | Calibrar erro de base ou meta de disponibilidade na #3, junto com o modelo de erros |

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

### F1 Simulador

#### E-F1.1: Modelo de domínio e cenário em YAML

- **Data:** 2026-12-18 · **Branch/PR:** `claude/project-thread-bo6mv9` · issue #1
- **Objetivo:** ter os tipos que os agentes vão receber (`ServiceView`, `Snapshot`) e carregar um cenário em YAML com a loja inteira, recusando com mensagem clara qualquer campo faltando ou unidade errada.
- **O que fiz:**
  - `pydantic` e `pyyaml` como as primeiras dependências de execução (`types-pyyaml` no grupo dev para o `mypy --strict`).
  - `domain/units.py`: aliases `Tick`, `Milliseconds`, `Cents`, `Rps`, `Replicas`, `BasisPoints` (0 a 10.000), `Count`, todos `int` estritos e não negativos.
  - `domain/service.py` e `domain/snapshot.py`: `ServiceView`, `Limits`, `CommandKind`, `Snapshot`, `Event`, `SLOStatus`, `BudgetStatus`. Imutáveis; coleções como `Mapping` e `tuple` para o `mypy` barrar mutação.
  - `simulator/scenario.py`: `Scenario` com regiões, serviços, dependências (`call_ratio_bp`), SLO por serviço, curva de tráfego por pontos (`tick`, `rps`) com ruído em bp, orçamento, semente e duração. Valida nomes únicos, 1 região principal, referências entre seções, ciclos nas dependências e réplicas iniciais dentro dos limites. `parse_scenario` devolve `ScenarioError` com uma linha por problema, no formato `arquivo: services.web.base_latency_ms: campo obrigatório faltando`.
  - `adapters/sim/scenario_file.py`: `load_scenario(path)`.
  - `scenarios/fixo-basico.yaml`: dia comum de 8 horas, 6 serviços, 2 regiões, sem incidentes, com a conta de sanidade comentada (utilização de 60% a 70% no pico; custo de 15.360 de 20.000 centavos com as réplicas iniciais).
- **Hipótese e resultado:** 56 testes passando (54 novos: 20 do domínio, 31 do cenário, 3 propriedades com Hypothesis); `ruff`, `mypy --strict` e `lint-imports` (3 contratos) limpos; cobertura de `domain/` 100% e de `simulator/scenario.py` 98%.
- **Decisões:** D-11, D-12.
- **Problemas e como resolvi:**
  - No modo normal o Pydantic aceita `true` como `1` e `4.0` como `4`. Marquei cada unidade com `Strict()` em vez de deixar o modelo inteiro estrito, porque o modo estrito global também recusaria texto do YAML para `Literal` e enums.
  - As mensagens do Pydantic apontam `services.0.replicas`; troquei o índice pelo nome do serviço (`services.web.replicas`), que é o que se procura no arquivo.
  - Versão sem aspas no YAML (`version: 15.4`) vira número; o erro agora sugere usar aspas.
  - Tirei uma propriedade de utilização que tinha posto no `ServiceView`: a conta com zero réplicas não tinha resposta inteira boa, e conta de capacidade é trabalho de `tools/`.
- **Próximo passo:** #2 (motor por tick) consome o `Scenario`; a #4 acrescenta a seção `incidents` (hoje o modelo recusa a chave).

#### E-F1.2: Motor do simulador por tick, determinístico pela semente

- **Data:** 2026-12-18 · **Branch/PR:** `claude/project-thread-0v5mgl` · issue #2
- **Objetivo:** um motor que avança tick a tick nas fases fixas da seção 8.2 da arquitetura, com toda aleatoriedade vindo de um `random.Random(seed)`, e um teste provando que a mesma semente gera o mesmo estado byte a byte.
- **O que fiz:**
  - `simulator/state.py`: `SimState` e `ServiceState` imutáveis, só inteiros; `to_bytes()` em JSON canônico que recusa `float`. O custo é guardado em réplica-minutos e vira centavos só na leitura, para não perder centavo a cada tick. `Event` com os sintomas `LATENCY_HIGH`, `ERROR_RATE_HIGH`, `TELEMETRY_DELAYED` e `BUDGET_NEAR_LIMIT` (sintoma, nunca causa).
  - `simulator/phases.py`: as 7 fases (tráfego → incidentes → capacidade → latência e erros → propagação → SLO e custo → eventos) em versão mínima, e `Phases` para trocar qualquer uma. Tráfego segue a curva do cenário com interpolação inteira e um sorteio de ruído por tick, descendo pelas dependências pela `call_ratio_bp`. Fila acima de 70% de utilização aumenta a latência; o que passa da capacidade vira erro. Quem chama herda a pior latência e o erro das dependências essenciais, proporcional às chamadas. Incidentes ainda não fazem nada (#4).
  - `simulator/engine.py`: `Engine.from_seed(cenario, seed=None)` (sem semente usa a do cenário), `step()` e `advance(max_ticks, stop_on_events) -> AdvanceReport` com `start_tick`, `end_tick`, `stop_reason` (`EVENT`, `MAX_TICKS`, `ROUND_END`) e os eventos do caminho. Evento é anunciado só quando o sintoma começa, para `stop_on_events` não parar a cada tick.
  - Testes em `tests/unit/test_motor.py` e `tests/property/test_motor_determinismo.py`, com a loja de teste em `tests/fabricas.py`.
- **Hipótese e resultado:** 78 testes passando (22 novos). Mesma semente dá os mesmos bytes nos 481 estados da rodada; o mesmo SHA-256 sai em três processos com `PYTHONHASHSEED` 0, 1 e 12345; avançar em pedaços (1+17+100+362) dá o mesmo estado que avançar 480 de uma vez; Hypothesis com 40 sementes até 2^63. A rodada do `fixo-basico.yaml` fecha em 15.360 centavos, igual à conta comentada no cenário, e sem `LATENCY_HIGH`. `ruff`, `mypy --strict` e `lint-imports` (3 contratos) limpos; cobertura de `engine.py` 100%, `state.py` 98%, `phases.py` 96%.
- **Decisões:** D-13.
- **Problemas e como resolvi:**
  - A #1 ainda estava em andamento quando comecei. Combinei a interface do `Scenario` com a thread dela e parti desta branch da branch dela, em vez de inventar um modelo de cenário paralelo.
  - Na primeira versão da propagação, `web` herdava o erro inteiro de todas as dependências, inclusive `recomendacoes`, que não é essencial. Passou a herdar só das essenciais e na proporção das chamadas (web caiu de 54 para 13 bp no `fixo-basico`).
  - Mesmo assim `checkout` e `web` ficam fora do SLO de erro o dia todo no `fixo-basico` (seção 4). É calibração do modelo de erros, então ficou para a #3.
- **Próximo passo:** #3 troca as fases de tráfego, latência e propagação pelos modelos com testes de propriedade; #4 preenche a fase de incidentes; #5 aplica comandos entre um `advance` e outro.

## 7. Aprendizados

<!-- Preenchido ao longo do projeto e revisado em cada fechamento de fase. -->
