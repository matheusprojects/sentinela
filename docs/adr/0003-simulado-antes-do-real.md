# ADR 0003: Terminar o modo simulado antes do modo real

- **Status:** aceito
- **Data:** 2026-12-03
- **Decisão no diário:** D-7

## Contexto

O objetivo final inclui operar um Kubernetes de verdade, mas um cluster é lento para experimentar, difícil de reproduzir e não permite rodar centenas de cenários para avaliar políticas.

## Decisão

As fases F1 a F4 constroem e avaliam tudo no **simulador**, até a `v1.0.0`. O modo real (F6) começa depois, reaproveitando os agentes pelas portas (ADR 0001). "Simulado pronto" é definido pelo critério da F4 em `docs/arquitetura.md`, não por "100% de tudo": os diferenciais (F5) podem andar em paralelo com a F6.

## Alternativas consideradas

| Alternativa | Prós | Contras |
|---|---|---|
| Começar pelo Kubernetes | Mais "real" desde o início | Iteração lenta, avaliação fraca, risco de não terminar |
| Fazer os dois em paralelo | Mostra tudo cedo | Dobra o trabalho antes de a arquitetura estabilizar |
| **Simulado primeiro (escolhida)** | Iteração rápida, benchmark, publicação cedo | O modo real chega mais tarde |

## Consequências

- O simulador precisa ser crível (fila, dependências, armadilhas) para o aprendizado valer no real.
- A `v1.0.0` já é apresentável sozinha.
