# ADR 0002: O LLM escolhe de um cardápio validado; vetos sempre em código

- **Status:** aceito
- **Data:** 2026-12-03
- **Decisão no diário:** D-6

## Contexto

Um LLM livre para montar comandos pode inventar uma ação, errar uma unidade, mudar de ideia entre rodadas ou ser manipulado por texto vindo do ambiente (prompt injection em logs). Em produção, um erro desses derruba o serviço. Ao mesmo tempo, o LLM agrega valor ao interpretar sintomas e escolher entre planos com trade-offs.

## Decisão

1. O código gera um **cardápio** de 2 a 4 opções já simuladas e válidas; a opção 1 é sempre a da regra.
2. O LLM responde só `{"opcao": n, "justificativa": "..."}`, validado com Pydantic.
3. Dados do ambiente entram isolados em `<dados>`, nunca como instrução.
4. Erro, timeout, JSON inválido, cota esgotada ou veto do Guardião fazem valer a regra (**fallback**).
5. O Guardião (vetos) é sempre código determinístico. O LLM nunca aprova nem veta.

## Alternativas consideradas

| Alternativa | Prós | Contras |
|---|---|---|
| Só regras | Previsível, barato | Só reage ao que alguém previu; não mostra uso de LLM |
| LLM livre com tools montando comandos | Mais "agêntico" | Inseguro, instável, difícil de testar |
| **Cardápio + fallback (escolhida)** | Agêntico e seguro; testável com `FakeLLM` | O LLM não descobre opções fora do cardápio |

## Consequências

- Toda opção nova de ação precisa de simulação em `tools/` antes de entrar no cardápio.
- O benchmark compara "só regras" × "com LLM" de forma justa: mesma régua, mesmas sementes.
- O red team (F3) testa que nenhuma injeção de prompt gera ação fora das regras.
