# ADR 0004: Rodadas determinísticas, unidades inteiras e decisões pelo estado

- **Status:** aceito
- **Data:** 2026-12-03
- **Decisão no diário:** D-8

## Contexto

Para saber se uma mudança melhorou a política, duas rodadas com a mesma semente precisam ser idênticas, e a diferença de nota precisa vir da mudança, não do acaso. `float` gera diferenças de arredondamento entre máquinas e dificulta comparar planos e ledgers byte a byte. Regras do tipo "no tick 120 acontece X" quebram quando o incidente muda de horário.

## Decisão

- Toda aleatoriedade vem de um `random.Random(seed)` injetado; o tempo vem do `ClockPort`.
- Unidades inteiras com a unidade no nome (`_ms`, `_cent`, `_bp`, `_rps`, `replicas`); conversão só nas bordas; nada de `float` no contrato nem no ledger.
- Nenhuma regra usa número de tick fixo para evento; cenários sorteados deslocam os incidentes para pegar isso.

## Alternativas consideradas

| Alternativa | Prós | Contras |
|---|---|---|
| `float` e `random` global | Mais simples de escrever | Rodadas não reproduzíveis; comparação injusta |
| `Decimal` em tudo | Exato | Verboso e lento no simulador |
| **Inteiros + semente injetada (escolhida)** | Reproduzível, rápido, fácil de comparar | Exige disciplina com unidades |

## Consequências

- Teste obrigatório na F1: mesma semente + mesma política = mesmo `boletim.json` e mesmo ledger.
- A régua compara versões só nos cenários fixos; o benchmark usa N sementes.
