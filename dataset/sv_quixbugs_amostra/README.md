# Amostra do QuixBugs (SV-Benchmarks), 4 programas

Teste de encaixe feito em 07/12/2026, com Claude Code, a pedido de Fernanda. **Não é um conjunto de avaliação**:
são 4 programas só para ver se o formato do pipeline serve para defeitos de resultado errado.

- **Origem:** `python/quixbugs` do SV-Benchmarks (https://gitlab.com/sosy-lab/benchmarking/sv-benchmarks),
  adaptado do QuixBugs (https://github.com/jkoppel/QuixBugs, licença MIT). `NAME_1` é a versão com bug e `NAME_2` a
  corrigida (no `.yml` do SV-Benchmarks, `assertion-safety` é `false` em `_1` e `true` em `_2`).
- **Programas:** `bucketsort`, `kth`, `to_base` e `knapsack`. Cada um tem um bug de uma linha, de resultado errado.
  Nenhum levanta exceção, então `expected_type` fica vazio e `failure_kind` é `valor`.
- **O que foi cortado:** o harness do SV-COMP (`main`, entradas não determinísticas e o `assert`). Ele está em
  `ground_truths.json`, no campo `spec_sv`, e **não deve ser mostrado ao detector**: é a referência para julgar a
  pós-condição que a LLM escrever.
- **Conferido sem LLM, no CPython:** o bug viola a especificação e o corrigido a cumpre, em entradas pequenas.
  bucketsort 152 de 158 violações no bug e 0 no corrigido; kth 95 de 426 e 0; to_base 1298 de 2065 e 0;
  knapsack 568 de 2048 e 0 (o teste do knapsack e do to_base é meu, escrito a partir do `assert` do harness).
- O `ground` do pipeline acha a função e a expressão nos 4 programas.
- **Gerado por** `scripts/converter_quixbugs.py`. Os arquivos brutos baixados não estão aqui.
- Ainda não rodado no pipeline nem no oráculo de valor (isso gasta LLM).
