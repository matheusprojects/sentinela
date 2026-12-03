<!-- Título no formato de commit: feat(escopo): descrição no imperativo -->

## O que muda

<!-- Uma ou duas frases. -->

## Por quê

<!-- O problema ou a hipótese. Se muda o comportamento dos agentes, escreva a hipótese com número:
"baixar o limiar de escala de 75% para 70% reduz o MTTR do pico de tráfego". -->

## Evidência

<!-- Obrigatório se muda o comportamento dos agentes. Cite a pasta em runs/ ou results/. -->

| Cenário | Antes (nota · Conf · Resp · Custo · Gov) | Depois |
|---|---|---|
| fixo-... | | |

<details><summary>Saída do <code>evals/comparar.py</code> (precisa dizer APROVADO)</summary>

```text

```

</details>

## Diário

<!-- Link para a entrada E-F<fase>.<n> em docs/diario-engenharia.md -->

## Checklist

- [ ] `pytest`, `ruff`, `mypy` e `lint-imports` limpos
- [ ] Teste novo cobrindo a mudança (bug corrigido = teste que falhava antes)
- [ ] Entrada no diário de engenharia
- [ ] ADR criado, se for decisão de arquitetura
- [ ] `CHANGELOG.md` atualizado, se muda algo para quem usa
- [ ] Nenhum segredo, nenhum `print`, nenhum tick fixo para evento, nenhum `float` no contrato
- [ ] Revisei o diff na aba *Files changed*

Closes #
