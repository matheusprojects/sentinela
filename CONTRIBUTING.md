# Padrões de trabalho do Sentinela

Regras de Git, código, testes, segredos e documentação. Valem para todo PR, inclusive os meus. Mudar uma regra daqui também é um PR.

**Sumário:** [1. Ambiente](#1-ambiente-de-desenvolvimento) · [2. Fluxo de Git](#2-fluxo-de-git) · [3. Branches](#3-branches) · [4. Commits](#4-commits) · [5. Pull Requests](#5-pull-requests) · [6. Issues e quadro](#6-issues-milestones-e-quadro) · [7. Versões](#7-versões-e-releases) · [8. Código](#8-padrões-de-código) · [9. Testes](#9-testes) · [10. O que nunca sobe](#10-o-que-nunca-sobe-para-o-github) · [11. Documentação](#11-documentação-diário-e-adrs) · [12. Definição de pronto](#12-definição-de-pronto)

---

## 1. Ambiente de desenvolvimento

Pré-requisitos: Python 3.12+, [uv](https://docs.astral.sh/uv/) e Git.

```bash
git clone https://github.com/matheusprojects/sentinela.git
cd sentinela
uv sync                      # cria .venv e instala tudo (versões travadas no uv.lock)
uv run pre-commit install    # liga as checagens antes de cada commit
cp .env.example .env         # preencha só o que for usar; o .env nunca sobe
```

Comandos do dia a dia:

| Comando | O que faz |
|---|---|
| `uv run pytest` | Todos os testes |
| `uv run ruff check . && uv run ruff format --check .` | Estilo |
| `uv run mypy` | Tipos |
| `uv run lint-imports` | Regras de dependência entre camadas |
| `uv run pre-commit run --all-files` | Tudo o que o pre-commit checa |
| `uv add <pacote>` / `uv add --dev <pacote>` | Nova dependência (atualiza `pyproject.toml` e `uv.lock`) |

O CI roda exatamente esses comandos. Se passa na sua máquina, passa no CI.

## 2. Fluxo de Git

Usamos **GitHub Flow**: a `main` está sempre estável e tudo entra por Pull Request.

```mermaid
gitGraph
    commit id: "v0.1.0"
    branch feat/f1-motor-por-tick
    commit id: "feat: motor"
    commit id: "test: determinismo"
    checkout main
    merge feat/f1-motor-por-tick id: "squash PR #12"
    branch fix/f1-latencia-negativa
    commit id: "fix: latência"
    checkout main
    merge fix/f1-latencia-negativa id: "squash PR #13"
    commit id: "v0.2.0" tag: "v0.2.0"
```

1. Crie uma **issue** para a tarefa (seção 6).
2. Atualize a `main` e crie a branch a partir dela: `git switch main && git pull && git switch -c feat/f1-motor-por-tick`.
3. Faça commits pequenos (seção 4).
4. Abra o PR cedo, como **rascunho** (draft), e deixe o CI rodar.
5. Revise o próprio diff (seção 5.3), atualize o diário, marque como pronto.
6. **Squash and merge** quando o CI estiver verde. A branch é apagada no merge.

**Proteção da `main`** (Settings → Branches → regra para `main`):

- [x] Exigir Pull Request antes do merge
- [x] Exigir que o CI passe (`ci / qualidade`) e que a branch esteja atualizada
- [x] Exigir histórico linear
- [x] Bloquear force push e exclusão
- [x] Aplicar as regras também ao administrador

Nunca: push direto na `main`, `git push --force` na `main`, merge com CI vermelho, branch viva por mais de uma semana.

## 3. Branches

Formato: `<tipo>/<fase>-<descricao-curta>`, em minúsculas, com hífens, sem acento.

| Tipo | Uso | Exemplo |
|---|---|---|
| `feat` | Funcionalidade nova | `feat/f1-incidente-pico-de-trafego` |
| `fix` | Correção de bug | `fix/f2-guardiao-orcamento-negativo` |
| `refactor` | Mudança interna sem mudar comportamento | `refactor/f2-extrai-modelo-de-capacidade` |
| `test` | Só testes | `test/f2-propriedades-do-guardiao` |
| `docs` | Só documentação | `docs/f0-arquitetura` |
| `ci` | GitHub Actions, pre-commit | `ci/f0-cache-do-uv` |
| `chore` | Manutenção (dependências, configs) | `chore/atualiza-langgraph` |
| `exp` | Experimento que pode ser descartado | `exp/f3-modelo-llama-vs-gpt-oss` |

- Uma branch = um assunto = um PR.
- Branch `exp/` nunca é mergeada direto: o que der certo vira uma branch `feat/` limpa, e o resultado do experimento vai para o diário de qualquer jeito.
- Branch atrasada em relação à `main`: `git rebase main` (nunca merge da `main` para dentro da branch).

## 4. Commits

Usamos **[Conventional Commits](https://www.conventionalcommits.org/pt-br/v1.0.0/)**, em português, no imperativo.

```text
<tipo>(<escopo>): <descrição no imperativo, até 72 caracteres>

<corpo opcional: POR QUE a mudança, não o quê. Quebra de linha em 72.>

Refs: #12
```

- **Tipos:** `feat`, `fix`, `refactor`, `test`, `docs`, `ci`, `chore`, `perf`.
- **Escopos:** a camada ou pasta afetada: `simulator`, `agents`, `guardiao`, `contract`, `llm`, `orchestration`, `adapters`, `painel`, `evals`, `docs`, `deps`.
- **Mudança que quebra compatibilidade:** `feat(contract)!: troca speed por replicas` e um rodapé `BREAKING CHANGE: ...`.

Exemplos bons:

```text
feat(simulator): adiciona incidente de deploy com bug
fix(guardiao): veta SCALE que deixaria o serviço abaixo do mínimo
test(contract): cobre comando ROLLBACK para versão desconhecida
docs(diario): registra baseline da F2
```

Exemplos ruins: `update`, `ajustes`, `wip`, `corrigindo coisas`, `feat: várias melhorias`.

Regras:

- **Um commit = uma mudança lógica.** Se a descrição precisa de "e", provavelmente são dois commits.
- Cada commit deve deixar os testes passando.
- Nunca commitar código comentado, `print` de depuração ou arquivo da seção 10.
- Commits gerados com ajuda de IA levam o rodapé `Co-Authored-By:` correspondente.

## 5. Pull Requests

### 5.1 Tamanho

- **Pequeno:** idealmente até ~400 linhas alteradas (sem contar testes e arquivos gerados). PR grande é PR mal revisado.
- Uma hipótese por PR quando muda comportamento dos agentes: "baixar o limiar de escala de 75% para 70% melhora o MTTR", com o número antes e depois.

### 5.2 Título e descrição

O título segue o formato de commit (vira a mensagem do squash): `feat(guardiao): adiciona veto por cooldown`.

A descrição usa o modelo em [`.github/pull_request_template.md`](.github/pull_request_template.md): o que muda, por quê, evidência com números, saída da régua, link da entrada do diário e checklist.

### 5.3 Revisão

Mesmo trabalhando sozinho, todo PR passa por revisão:

1. **Autorrevisão do diff** na aba *Files changed*, de preferência depois de uma pausa. Lendo o diff como outra pessoa leria, você pega o que passou despercebido.
2. **Revisão assistida** (opcional): pedir a uma IA uma revisão do diff, tratando as sugestões como sugestões, não como ordens.
3. Comentários resolvidos com commit novo (não reescreva o histórico de um PR em revisão).
4. Merge só com CI verde e checklist completo.

### 5.4 Merge

- Sempre **Squash and merge** (um PR = um commit na `main`, histórico linear e legível).
- Apagar a branch depois do merge (o GitHub faz sozinho se ligar *Automatically delete head branches*).

## 6. Issues, milestones e quadro

- Toda tarefa vira uma **issue** com o modelo de [`.github/ISSUE_TEMPLATE/tarefa.md`](.github/ISSUE_TEMPLATE/tarefa.md): objetivo, critério de pronto e fase.
- **Milestone por fase** (`F1 Simulador`, `F2 Agentes por regras`, ...). A milestone fechada = fase pronta.
- **Labels:** `fase:f1` ... `fase:f6`, `tipo:feat`, `tipo:bug`, `tipo:docs`, `tipo:exp`, `bloqueado`.
- **Quadro** no GitHub Projects com as colunas *A fazer → Fazendo → Em revisão → Feito*. No máximo 2 itens em *Fazendo*.
- O PR fecha a issue com `Closes #12` na descrição.

## 7. Versões e releases

- **SemVer:** `v0.N.0` ao fim de cada fase (F1 = `v0.1.0` ... F3 = `v0.3.0`), `v1.0.0` quando o modo simulado estiver pronto (fim da F4).
- Tag anotada na `main`: `git tag -a v0.1.0 -m "F1: simulador" && git push origin v0.1.0`.
- Release no GitHub com o resumo da fase e o link do fechamento da fase no diário.
- [`CHANGELOG.md`](CHANGELOG.md) no formato *Keep a Changelog*: tudo que muda para quem usa entra em `[Não lançado]` no próprio PR.

## 8. Padrões de código

### 8.1 Geral

- **Python 3.12+**, tipagem em todas as funções (`mypy --strict` em `src/`).
- `ruff` para lint e formatação (linha de 120). Sem discussão de estilo: o formatador decide.
- **Nomes em inglês** no código (`propose`, `review`, `ServiceView`); **comentários, docstrings, justificativas e documentação em português**.
- Funções pequenas, com uma responsabilidade. Arquivo passando de ~300 linhas é sinal para dividir.
- Docstring em toda função pública: o que faz e o que devolve. Comentário explica **por quê**, não o quê.

### 8.2 Regras de arquitetura (o CI confere as de import)

- Respeitar as regras de dependência da [arquitetura, seção 5](docs/arquitetura.md#regras-de-dependência-conferidas-no-ci-com-import-linter).
- **Agentes e ferramentas são funções puras** sobre o `Snapshot`. Rede, disco e relógio só em `adapters/`.
- **Comandos só pelos construtores** de `contract/commands.py`. Nunca escrever o dicionário à mão.
- **Unidades inteiras** com a unidade no nome: `latency_p95_ms`, `cost_cent`, `error_rate_bp`, `replicas`. Converter só nas bordas.
- **Proibido:**
  - `float` no contrato ou no ledger;
  - número de tick fixo para um evento ("no tick 120");
  - `random` global ou `time.time()` fora dos adaptadores (use o `Random(seed)` e o `ClockPort` injetados);
  - `print` (use o logger);
  - `except Exception: pass` (erro engolido). Exceção capturada é registrada ou relançada;
  - segredo, URL de produção ou caminho da sua máquina no código.
- **Configuração** só por variáveis de ambiente lidas em um lugar (`config.py`, com `pydantic-settings`), prefixo `SENTINELA_`.

### 8.3 Justificativas e vetos (vão para o ledger)

- Uma frase com os números que levaram à decisão: *"checkout com p95 de 480 ms e 82% de utilização; escalar de 4 para 6 réplicas leva a ~58% e p95 estimado de 210 ms, custo +R$ 1,20/h."*
- Veto começa com `VETO <CODIGO>:` e o código existe em `contract/veto_codes.py`: *"VETO COOLDOWN_ACTIVE: checkout mudou há 3 ticks (mínimo 10)."*
- Códigos em `MAIUSCULAS_COM_UNDERLINE`, um por regra, cada um com teste.

## 9. Testes

- **Toda regra nova tem teste.** Todo bug corrigido ganha um teste que falhava antes da correção.
- Estrutura `tests/unit`, `tests/property`, `tests/contract`, `tests/regression`, `tests/e2e` (ver [arquitetura, seção 14](docs/arquitetura.md#14-testes-e-avaliação)).
- Nome do teste diz o comportamento: `test_guardiao_veta_scale_abaixo_do_minimo`.
- **Sem rede e sem LLM real nos testes.** Use `FakeLLM`, `FakeProduction` e sementes fixas. O `conftest.py` apaga as variáveis `SENTINELA_*` de LLM e chaves antes de cada teste.
- Testes determinísticos: nada de `sleep`, nada de depender da ordem de execução.
- Cobertura não é meta, mas regras do Guardião e do contrato ficam com 100% de linhas.

## 10. O que nunca sobe para o GitHub

O [`.gitignore`](.gitignore) já bloqueia tudo isto, e o `gitleaks` (pre-commit) barra segredos que escaparem.

| Nunca sobe | Por quê | Onde fica |
|---|---|---|
| `.env`, `.env.*` (exceto `.env.example`) | Chaves de API (OpenRouter, Groq, Langfuse) | Só na sua máquina e nos *secrets* do GitHub |
| Chaves, certificados, tokens (`*.pem`, `*.key`, `*.p12`, `id_rsa*`) | Credenciais | Gerenciador de senhas |
| `kubeconfig`, `*.tfstate`, `*.tfvars`, `.terraform/` | Acesso a clusters e estado de infraestrutura com segredos | Local |
| `.venv/`, caches (`__pycache__`, `.pytest_cache`, `.ruff_cache`, `.mypy_cache`, `.hypothesis`) | Gerados, específicos da máquina | Recriados com `uv sync` |
| `runs/` | Execuções locais, grandes e repetíveis | Só a pasta escolhida vira evidência, copiada para `results/` |
| Bases vetoriais geradas (`.chroma/`, `*.faiss`) | Gerados a partir de `runbooks/` | Recriados com um comando |
| `*.log`, dumps, arquivos grandes (> 5 MB) | Ruído e peso no repositório | Local |
| `.DS_Store`, `.idea/`, `.vscode/` (exceto configs compartilhadas de propósito) | Arquivos de sistema e IDE | Local |
| `CLAUDE.local.md` e anotações pessoais | Preferências pessoais | Local |
| Material de terceiros com restrição (ex.: enunciados e código do bootcamp) | Não é meu para publicar | Fora do repositório |

**Sobe sim:** `uv.lock`, `.env.example` (sem valores), `results/` escolhidos, `scenarios/`, `runbooks/`, fixtures de teste.

**Se um segredo vazar** (subiu num commit, mesmo que já apagado):

1. **Revogue a chave na hora**, no painel do provedor. Apagar do Git não basta: o histórico e os forks continuam com ela.
2. Gere uma chave nova e coloque só no `.env`.
3. Remova do histórico (`git filter-repo`) se o repositório for público, e registre o ocorrido no diário.

## 11. Documentação, diário e ADRs

- **[Diário de engenharia](docs/diario-engenharia.md):** toda sessão de trabalho gera uma entrada, inclusive experimento que falhou. PR que muda comportamento sem entrada no diário não entra.
- **ADR** (*Architecture Decision Record*) em [`docs/adr/`](docs/adr/) para toda decisão difícil de desfazer: nova porta, troca de biblioteca, mudança de regra da nota, quebra de um princípio. Copie o [modelo](docs/adr/0000-modelo.md), numere em sequência e nunca apague um ADR: se a decisão mudar, crie outro que o substitui.
- **[Arquitetura](docs/arquitetura.md):** atualizada no mesmo PR que muda a arquitetura.
- **README:** atualizado ao fim de cada fase (status, como rodar, números).

## 12. Definição de pronto

Uma tarefa só está pronta quando:

1. [ ] Código com testes, e `pytest`, `ruff`, `mypy` e `lint-imports` limpos.
2. [ ] Se muda comportamento dos agentes: rodada nos cenários fixos com a régua **APROVADO** e números antes e depois.
3. [ ] Entrada no diário de engenharia.
4. [ ] ADR, se for decisão de arquitetura; `CHANGELOG.md` atualizado, se muda algo para quem usa.
5. [ ] PR autorrevisado, CI verde e merge com squash.
6. [ ] Issue fechada e quadro atualizado.
