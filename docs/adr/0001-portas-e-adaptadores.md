# ADR 0001: Isolar os agentes do ambiente com portas e adaptadores

- **Status:** aceito
- **Data:** 2026-12-03
- **Decisão no diário:** D-5

## Contexto

Os mesmos agentes precisam operar dois ambientes: o simulador (fases 1 a 5) e um Kubernetes local medido pelo Prometheus (fase 6). Também precisam trocar de LLM e de base de conhecimento sem mudar a lógica. Se os agentes chamarem o simulador diretamente, o modo real vira uma reescrita.

## Decisão

Os agentes só dependem de **portas** (`typing.Protocol` em `sentinela.ports`): `ProductionPort`, `ClockPort`, `LLMPort`, `KnowledgePort`, `LedgerPort`. Cada porta tem adaptadores em `sentinela.adapters`, incluindo um falso para testes. As regras de dependência são conferidas no CI pelo `import-linter`, e cada porta tem uma suíte de **testes de contrato** que roda contra todos os seus adaptadores.

## Alternativas consideradas

| Alternativa | Prós | Contras |
|---|---|---|
| Agentes chamando o simulador direto | Menos código no começo | Modo real exige reescrever os agentes; testes acoplados ao simulador |
| Só uma API HTTP como fronteira | Separação forte | Lento para o benchmark com centenas de rodadas; complica testes unitários |
| **Portas + adaptadores (escolhida)** | Troca de ambiente, LLM e base sem mexer nos agentes; testes rápidos com falsos | Um pouco mais de código e de disciplina |

## Consequências

- O simulador também não pode importar os agentes (seria trapaça na avaliação): contrato do `import-linter`.
- Toda capacidade nova do ambiente começa pela porta, depois o adaptador falso, depois os reais.
- O modo real (F6) é "escrever `K8sProduction` e passar nos testes de contrato".
