# Fase 1: medir sem LLM os níveis A e B (plano de implementação)

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Objetivo:** guardar a medição de 24/11 como código testado e medir, sem chamar LLM, se trocar chamadas por stub (A) e recortar a função até a expressão suspeita (B) fazem o ESBMC aceitar mais programas sem estragar os que já funcionam.

**Arquitetura:** três módulos novos em `src/research_pipeline/verify/`, todos funções puras sobre o texto de um harness já gerado, com o ESBMC injetado como função para os testes não dependerem do binário. Dois scripts em `scripts/` leem as pastas de scan já existentes e escrevem tabela e JSON. Nenhum arquivo existente do pipeline é alterado nesta fase.

**Tecnologias:** Python 3.12, `ast` da biblioteca padrão, pytest, ruff, mypy, ESBMC-Python (binário externo).

**Desenho:** `docs/superpowers/specs/2026-11-24-comparacao-arquiteturas-llm-esbmc-design.md`. Roteiro geral: `docs/projeto/PLANO_QUALI_2026-11-24.md`.

## Restrições gerais

- Nenhuma chamada de LLM nesta fase.
- Nenhum commit: cada tarefa termina mostrando o `git status` e o diff a Fernanda. Ela decide quando commitar.
- Nenhum arquivo existente em `src/research_pipeline/` é modificado. Só arquivos novos.
- Entrada das medições: `artifacts/scan_amazon_2026-11-22/*/scan_report.json` e os programas apontados por `results[].program_path`.
- Binário: `~/esbmc-master/build/src/esbmc/esbmc`. Cada saída grava a primeira linha de `--version` e o commit de `~/esbmc-master`.
- Conversão testada com `--goto-functions-only`, limite de 120 s por programa.
- Verificação completa (tarefa 5) com `--unwind 5 --multi-property --timeout 180s` e `ulimit -v 8000000`, como na rodada de origem.
- Poucos comentários no código; nomes em inglês, como no resto do pacote.
- Antes de dar uma tarefa por pronta: `ruff check`, `mypy` nos arquivos novos e a suíte (`.venv/bin/python -m pytest -q`), que hoje tem 2068 testes passando sem o arquivo de integração com o ESBMC real.
- Texto de saída para leitura humana em português, sem travessão.

## Pontos de atenção para a revisão

1. **Função alvo aninhada ou método de classe aninhada** (`Outer.Inner.method`): esvaziar tem que achar o método certo; se não achar, o caso sai como `target_not_found`, nunca como "converte".
2. **Harness em que o código gerado e o real têm o mesmo nome** (stub `logging` e `import logging` real): a separação entre gerado e real não pode esvaziar o stub.
3. **Expressão suspeita dentro de `try`, `with` ou laço**: o recorte tem que manter o bloco em volta, senão muda a exceção observada.
4. **Função chamada sem anotação de retorno**: A não inventa tipo; o caso é contado à parte como "precisa de tipo da LLM".
5. **Programa que já convertia**: depois de A ou de B tem que continuar convertendo e, na tarefa 5, manter o veredito. Regressão aqui derruba o nível.

Cada ponto tem teste na tarefa que cuida do código (indicado em cada tarefa).

---

### Tarefa 1: localizar a origem de uma rejeição

**Arquivos:**
- Criar: `src/research_pipeline/verify/rejection_origin.py`
- Teste: `tests/test_rejection_origin.py`

**Interfaces:**
- Produz:
  - `Converter = Callable[[str], str | None]`: recebe o texto de um programa, devolve `None` se o ESBMC converte ou a mensagem de erro.
  - `is_generated(node: ast.FunctionDef | ast.AsyncFunctionDef | ast.ClassDef) -> bool`
  - `blank_function(source: str, qualified_name: str) -> str | None`
  - `blank_real_code(source: str, *, also_driver: bool) -> str`
  - `locate_origin(source: str, target: str, convert: Converter) -> str`, com retorno em `ORIGINS = ("converts", "target_body", "real_dependency", "driver", "generated_or_declarations", "target_not_found")`
  - `esbmc_converter(command: list[str], work_dir: Path, timeout: int = 120) -> Converter`

Regra de "gerado": função cujo nome começa com `_esbmc`, ou cujo corpo usa o nome `_stub_value` ou um nome começado por `_field_`; classe cujo nome começa com `_Opaque`, `_Obj_`, `_ns_` ou `_esbmc`, e tudo dentro dela. O resto é código real. O driver é a função `_esbmc_main`.

Ordem de `locate_origin`: programa inteiro converte → `converts`. Alvo não encontrado → `target_not_found`. Converte com o corpo do alvo trocado por `pass` → `target_body`. Converte com todo o código real esvaziado → `real_dependency`. Converte esvaziando também o driver → `driver`. Senão → `generated_or_declarations`.

- [ ] **Passo 1: escrever os testes que falham**

```python
REAL = "def helper(x: int) -> int:\n    return x.bad\n\ndef target(x: int) -> int:\n    return helper(x)\n"
STUB = "class logging:\n    @staticmethod\n    def getLogger(a0=None) -> int:\n        _stub_value: int = nondet_int()\n        return _stub_value\n"
DRIVER = "def _esbmc_main() -> None:\n    target(nondet_int())\n\n_esbmc_main()\n"

def fails_when(text):  # convert falso: rejeita se o texto aparece no programa
    return lambda source: "ERR" if text in source else None

def test_blank_function_finds_method_of_nested_class():
    src = "class Outer:\n    class Inner:\n        def m(self) -> int:\n            return 1\n"
    assert "return 1" not in blank_function(src, "Outer.Inner.m")

def test_blank_function_returns_none_when_missing():
    assert blank_function(REAL, "nope") is None

def test_generated_stub_is_not_blanked_even_with_a_real_name():
    out = blank_real_code(STUB + REAL + DRIVER, also_driver=False)
    assert "_stub_value: int = nondet_int()" in out and "x.bad" not in out and "target(nondet_int())" in out

def test_origin_target_body():
    assert locate_origin(STUB + REAL + DRIVER, "target", fails_when("helper(x)")) == "target_body"

def test_origin_real_dependency():
    assert locate_origin(STUB + REAL + DRIVER, "target", fails_when("x.bad")) == "real_dependency"

def test_origin_driver():
    assert locate_origin(STUB + REAL + DRIVER, "target", fails_when("target(nondet_int())")) == "driver"

def test_origin_generated():
    assert locate_origin(STUB + REAL + DRIVER, "target", fails_when("_stub_value")) == "generated_or_declarations"

def test_origin_converts_and_missing_target():
    assert locate_origin(REAL, "target", lambda s: None) == "converts"
    assert locate_origin(REAL, "nope", lambda s: "ERR") == "target_not_found"
```

- [ ] **Passo 2: rodar e ver falhar**

Rodar: `.venv/bin/python -m pytest tests/test_rejection_origin.py -q`
Esperado: erro de importação (módulo não existe).

- [ ] **Passo 3: implementar o módulo com as assinaturas acima**

`esbmc_converter` grava o texto num arquivo dentro de `work_dir`, roda `command + [arquivo, "--goto-functions-only"]`, devolve o texto depois de `ERROR: ` na saída, `"TIMEOUT"` se estourar o limite, `"CRASH"` se o processo morrer por sinal, e `None` nos demais casos.

- [ ] **Passo 4: rodar e ver passar**

Rodar: `.venv/bin/python -m pytest tests/test_rejection_origin.py -q`
Esperado: 8 passando.

- [ ] **Passo 5: ruff, mypy, mostrar o diff a Fernanda**

---

### Tarefa 2: script que refaz a medição de 24/11

**Arquivos:**
- Criar: `scripts/medir_rejeicoes_esbmc.py`
- Teste: `tests/test_medir_rejeicoes_esbmc.py`

**Interfaces:**
- Consome: `locate_origin`, `esbmc_converter`, `ORIGINS` da tarefa 1.
- Produz:
  - `destination(row: dict) -> str`, com retorno em `("esbmc_verdict", "esbmc_unfinished", "pipeline_refused", "conversion_rejected")`. `row` é uma linha de `levels.rows` do relatório.
  - `measure(scan_dirs: list[Path], convert: Converter) -> dict`, com as chaves `hypotheses`, `by_destination`, `by_origin`, `by_message` (mensagem normalizada → contagem, separada por origem) e `rows` (uma por hipótese rejeitada: pasta, função, programa, origem, mensagem).
  - linha de comando: `scripts/medir_rejeicoes_esbmc.py PASTA_DA_RODADA --esbmc BINARIO --out ARQUIVO.json`, que também imprime as duas tabelas em Markdown.

Regra de `destination`: `level == "esbmc_engine"` → `esbmc_verdict`. Motivo com "tempo limite", "SIGSEGV" ou "unwinding" → `esbmc_unfinished`. Motivo começando por `UNSUPPORTED: ERROR:` → `conversion_rejected`. O resto → `pipeline_refused`.

- [ ] **Passo 1: testes que falham**

```python
def test_destination_rules():
    assert destination({"level": "esbmc_engine", "reason": ""}) == "esbmc_verdict"
    assert destination({"level": "llm_only", "reason": "ESBMC direto excedeu o tempo limite de 180s."}) == "esbmc_unfinished"
    assert destination({"level": "llm_only", "reason": "UNSUPPORTED: ERROR: Class attribute not found"}) == "conversion_rejected"
    assert destination({"level": "llm_only", "reason": "MISSING_DEPENDENCY: undefined name(s): URL"}) == "pipeline_refused"

def test_measure_counts_one_scan(tmp_path):
    # monta tmp_path/repo/scan_report.json com 3 hipóteses: uma com veredito, uma recusada pelo
    # pipeline e uma rejeitada na conversão cujo programa (gravado em tmp_path) tem o erro no alvo
    out = measure([tmp_path / "repo"], fails_when("x.bad"))
    assert out["hypotheses"] == 3
    assert out["by_destination"] == {"esbmc_verdict": 1, "esbmc_unfinished": 0, "pipeline_refused": 1, "conversion_rejected": 1}
    assert out["by_origin"]["target_body"] == 1

def test_missing_program_is_reported_not_dropped(tmp_path):
    # hipótese rejeitada na conversão com program_path que não existe
    out = measure([tmp_path / "repo"], lambda s: "ERR")
    assert out["by_origin"]["target_not_found"] == 0 and out["rows"][0]["origin"] == "program_missing"
```

- [ ] **Passo 2: rodar e ver falhar**

- [ ] **Passo 3: implementar**

Normalização da mensagem para `by_message`: trocar por `X` todo trecho entre aspas simples ou crases, todo caminho começado por `/` e todo `line N`, e cortar em 75 caracteres.

- [ ] **Passo 4: rodar e ver passar**

- [ ] **Passo 5: rodar na rodada real e comparar com 24/11**

Rodar: `PYTHONPATH=src .venv/bin/python scripts/medir_rejeicoes_esbmc.py artifacts/scan_amazon_2026-11-22 --esbmc ~/esbmc-master/build/src/esbmc/esbmc --out artifacts/scan_amazon_2026-11-22/rejeicoes.json`

Esperado, com o mesmo binário de 24/11: 234 hipóteses; destino 43, 45, 29, 117; origem 54 `target_body`, 27 `real_dependency`, 25 `generated_or_declarations`, 2 `driver`, 6 `converts`, 3 `target_not_found`. Se o binário foi atualizado, os números podem mudar: anotar a diferença, não ajustar o código para bater.

- [ ] **Passo 6: ruff, mypy, suíte, mostrar o diff**

---

### Tarefa 3: protótipo do nível A (chamadas viram stub)

**Arquivos:**
- Criar: `src/research_pipeline/verify/callee_stubs.py`
- Teste: `tests/test_callee_stubs.py`

**Interfaces:**
- Consome: `is_generated` da tarefa 1; `parse_type` de `verify/spec.py`; `_Declarer` de `verify/render.py` (só leitura, para gerar o valor qualquer de um tipo do mesmo jeito que os stubs de biblioteca).
- Produz: `stub_callees(source: str, target: str) -> tuple[str, CalleeReport]`, onde `CalleeReport` é um dataclass congelado com `stubbed: tuple[str, ...]`, `no_return_type: tuple[str, ...]` e `unsupported_type: tuple[str, ...]`.

Regra: para cada função ou método real que não é o alvo, não é `__init__` e não é gerado:
- anotação de retorno `None` → corpo vira `pass`;
- anotação que `parse_type` aceita → corpo vira a declaração de `_stub_value` com esse tipo e `return _stub_value`;
- sem anotação → fica como está e entra em `no_return_type`;
- anotação que `parse_type` recusa → fica como está e entra em `unsupported_type`.

O alvo e os métodos da mesma classe chamados por ele seguem a mesma regra dos demais: só o corpo do alvo fica intacto.

- [ ] **Passo 1: testes que falham**

```python
SRC = (
    "def typed(x: int) -> int:\n    return x.bad\n\n"
    "def nothing(x: int) -> None:\n    x.bad\n\n"
    "def untyped(x):\n    return x.bad\n\n"
    "def weird(x: int) -> 'Callable[..., int]':\n    return x.bad\n\n"
    "def target(x: int) -> int:\n    return typed(x) + untyped(x)\n"
)

def test_typed_callee_becomes_nondet_stub():
    out, report = stub_callees(SRC, "target")
    assert "typed" in report.stubbed and "nondet_int()" in out
    assert "return typed(x) + untyped(x)" in out          # alvo intacto

def test_none_callee_becomes_pass():
    out, report = stub_callees(SRC, "target")
    assert "nothing" in report.stubbed

def test_untyped_and_unsupported_are_left_and_reported():
    out, report = stub_callees(SRC, "target")
    assert report.no_return_type == ("untyped",) and report.unsupported_type == ("weird",)
    assert out.count("x.bad") == 2

def test_generated_stub_and_init_are_untouched():
    src = STUB + "class C:\n    def __init__(self) -> None:\n        self.v: int = 1\n" + SRC
    out, _ = stub_callees(src, "target")
    assert "self.v: int = 1" in out and "_stub_value: int = nondet_int()" in out

def test_result_is_valid_python():
    ast.parse(stub_callees(SRC, "target")[0])
```

- [ ] **Passo 2: rodar e ver falhar**
- [ ] **Passo 3: implementar**
- [ ] **Passo 4: rodar e ver passar**
- [ ] **Passo 5: ruff, mypy, suíte, mostrar o diff**

---

### Tarefa 4: protótipo do nível B (recorte até a expressão suspeita)

**Arquivos:**
- Criar: `src/research_pipeline/verify/suspect_slice.py`
- Teste: `tests/test_suspect_slice.py`

**Interfaces:**
- Produz: `slice_to_suspect(source: str, target: str, suspect: str) -> tuple[str, SliceReport] | None`, onde `SliceReport` tem `kept: int` e `dropped: int` (instruções do corpo do alvo). Devolve `None` quando a expressão suspeita não é achada no alvo. `suspect` é o texto de `hypothesis.suspect_expression`; a comparação é por `ast.dump` da expressão, não por texto.

Algoritmo (dentro do corpo da função alvo, o resto do programa não muda):
1. Achar a instrução mais interna que contém a expressão suspeita. Chamá-la de S.
2. Manter S e todo bloco composto que a contém (`if`, `for`, `while`, `with`, `try`), só com o ramo que leva a S. Em `try`, manter também os `except` e o `finally`, porque decidem qual exceção escapa.
3. Conjunto de nomes necessários: os lidos por S e pelos cabeçalhos dos blocos mantidos.
4. Andar para trás nas instruções anteriores a S, no mesmo bloco e nos blocos de fora: manter a instrução que atribui, altera por método ou apaga um nome necessário, e acrescentar ao conjunto os nomes que ela lê. Uma instrução composta que atribui um nome necessário em qualquer ramo é mantida inteira.
5. Manter todo `return`, `raise`, `break` e `continue` que venha antes de S nos blocos mantidos, com as condições que os guardam: eles decidem se S é alcançada.
6. Descartar tudo o que vem depois de S. No fim do corpo, pôr a chamada `_esbmc_end_path()` se o programa a define.

- [ ] **Passo 1: testes que falham**

```python
def body(src):  # texto do corpo de `target` depois do recorte
    return slice_to_suspect(src, "target", SUSPECT)[0]

def test_drops_unrelated_and_later_statements():
    src = "def target(a: int, b: int) -> int:\n    log = a + 1\n    d = b - 1\n    r = a // d\n    print(r)\n    return r\n"
    out, report = slice_to_suspect(src, "target", "a // d")
    assert "d = b - 1" in out and "log = a + 1" not in out and "print(r)" not in out
    assert (report.kept, report.dropped) == (2, 3)

def test_keeps_enclosing_loop_and_guard():
    src = "def target(xs: list[int]) -> int:\n    t = 0\n    for x in xs:\n        if x > 0:\n            t = 10 // x\n        else:\n            t = 1\n    return t\n"
    out, _ = slice_to_suspect(src, "target", "10 // x")
    assert "for x in xs:" in out and "if x > 0:" in out and "t = 1" not in out

def test_keeps_try_handlers():
    src = "def target(d: dict[str, int]) -> int:\n    try:\n        v = d['k']\n    except KeyError:\n        v = 0\n    return v\n"
    out, _ = slice_to_suspect(src, "target", "d['k']")
    assert "except KeyError:" in out

def test_keeps_early_return_that_guards_the_suspect():
    src = "def target(x: int) -> int:\n    if x == 0:\n        return 0\n    return 10 // x\n"
    out, _ = slice_to_suspect(src, "target", "10 // x")
    assert "if x == 0:" in out and "return 0" in out

def test_keeps_mutation_of_needed_name():
    src = "def target(n: int) -> int:\n    xs: list[int] = []\n    xs.append(n)\n    y = 3\n    return xs[1]\n"
    out, _ = slice_to_suspect(src, "target", "xs[1]")
    assert "xs.append(n)" in out and "y = 3" not in out

def test_suspect_not_found_returns_none():
    assert slice_to_suspect("def target() -> int:\n    return 1\n", "target", "a // b") is None
```

- [ ] **Passo 2: rodar e ver falhar**
- [ ] **Passo 3: implementar o algoritmo acima**
- [ ] **Passo 4: rodar e ver passar**
- [ ] **Passo 5: ruff, mypy, suíte, mostrar o diff**

---

### Tarefa 5: medir os níveis nas hipóteses dos scans Amazon

**Arquivos:**
- Criar: `scripts/medir_niveis_offline.py`
- Teste: `tests/test_medir_niveis_offline.py`

**Interfaces:**
- Consome: `measure` e `destination` (tarefa 2), `stub_callees` (tarefa 3), `slice_to_suspect` (tarefa 4), `esbmc_converter` (tarefa 1).
- Produz:
  - `ARMS = ("base", "A", "B", "A+B")`
  - `apply_arm(arm: str, source: str, target: str, suspect: str) -> str | None` (`None` quando B não acha a expressão suspeita)
  - `Verifier = Callable[[str], str]`: roda o ESBMC completo e devolve `"FAILED"`, `"SUCCESSFUL"`, `"TIMEOUT"`, `"CRASH"` ou `"REJECTED"`, seguido da linha da propriedade violada quando houver.
  - `compare(scan_dirs: list[Path], convert: Converter, verify: Verifier | None) -> dict`
  - linha de comando: `scripts/medir_niveis_offline.py PASTA --esbmc BINARIO --out ARQUIVO.json [--verify]`

O que `compare` mede, por braço:
1. **Aceitação nas rejeitadas:** das hipóteses com destino `conversion_rejected`, quantas passam a converter, separadas pela origem medida na tarefa 2.
2. **Regressão de conversão:** das hipóteses com destino `esbmc_verdict` ou `esbmc_unfinished`, quantas deixam de converter. O esperado é zero.
3. **Com `--verify`, veredito preservado:** nas hipóteses com destino `esbmc_verdict`, o veredito do ESBMC no programa transformado comparado com o do programa original (mesmo resultado e, se falhou, mesma linha da hipótese).
4. **Com `--verify`, veredito das recém aceitas:** distribuição de `FAILED`, `SUCCESSFUL`, `TIMEOUT`, `CRASH` nos programas que só converteram depois da transformação, e em quantos a falha cai na linha da hipótese.
5. **Limite de A:** quantas funções chamadas ficaram sem stub por falta de anotação de retorno (soma de `no_return_type`).

- [ ] **Passo 1: testes que falham**

```python
def test_apply_arm_combines_a_and_b():
    out = apply_arm("A+B", SRC_WITH_HELPER_AND_SUSPECT, "target", "a // d")
    assert "nondet_int()" in out and "print(r)" not in out

def test_apply_arm_b_without_suspect_is_none():
    assert apply_arm("B", "def target() -> int:\n    return 1\n", "target", "a // b") is None

def test_compare_counts_newly_accepted_and_regressions(tmp_path):
    # tmp_path/repo com 2 hipóteses: uma rejeitada por erro em dependência real (A resolve),
    # outra com veredito cujo programa deixa de converter no braço B (regressão)
    out = compare([tmp_path / "repo"], fake_convert, None)
    assert out["arms"]["A"]["newly_accepted"] == 1 and out["arms"]["base"]["newly_accepted"] == 0
    assert out["arms"]["B"]["conversion_regressions"] == 1

def test_compare_reports_verdict_change(tmp_path):
    out = compare([tmp_path / "repo"], fake_convert, fake_verify)
    assert out["arms"]["A"]["verdict_preserved"] + out["arms"]["A"]["verdict_changed"] == 1
```

- [ ] **Passo 2: rodar e ver falhar**
- [ ] **Passo 3: implementar**

Seis processos do ESBMC em paralelo na conversão; dois na verificação completa, por causa da memória.

- [ ] **Passo 4: rodar e ver passar**

- [ ] **Passo 5: rodar a medição de conversão**

Rodar: `PYTHONPATH=src .venv/bin/python scripts/medir_niveis_offline.py artifacts/scan_amazon_2026-11-22 --esbmc ~/esbmc-master/build/src/esbmc/esbmc --out artifacts/scan_amazon_2026-11-22/niveis_offline.json`

Tempo estimado: menos de 15 minutos. Conferir à mão 5 programas transformados de cada braço (abrir, ler, ver se o alvo ficou intacto em A e se a expressão suspeita ficou em B).

- [ ] **Passo 6: rodar com `--verify`**

Tempo no pior caso: cerca de 43 hipóteses com veredito mais as recém aceitas, 3 braços, até 180 s cada, 2 em paralelo: algumas horas. Rodar com `setsid nohup ... & disown` e conferir no fim que nada ficou rodando.

- [ ] **Passo 7: ruff, mypy, suíte, mostrar o diff**

---

### Tarefa 6: registrar e levar a decisão a Fernanda

**Arquivos:**
- Modificar: `docs/experimentos/README.md` (linha nova na tabela e seção nova, no formato das rodadas anteriores)
- Criar: `docs/experimentos/niveis_offline_2026-11.md`

- [ ] **Passo 1: escrever o registro**

Conteúdo, nesta ordem: data, commit do pipeline e do ESBMC, comandos, pasta de saída; tabela por braço com as cinco medidas da tarefa 5; os cinco programas conferidos à mão de cada braço e o que se viu; o que a medição **não** diz (não houve reexecução no CPython, não houve bug conhecido, só aceitação e veredito do ESBMC); declaração de uso de IA.

- [ ] **Passo 2: apresentar a Fernanda a tabela e a pergunta da porta de saída**

Pergunta: quais níveis seguem para a fase 2? Critério sugerido, a confirmar por ela: um nível segue se aceita mais programas, tem zero regressão de conversão e não muda o veredito dos que já tinham veredito. Nível que muda veredito só segue depois de se entender por quê.

- [ ] **Passo 3: parar.** A fase 2 tem plano próprio, escrito depois dessa decisão.

---

## Revisão do plano contra o desenho

- Seção 1 do desenho (medição de 24/11): tarefas 1 e 2.
- Opção A: tarefa 3. Opção B: tarefa 4. Opção D: fica para a fase 2, porque precisa de LLM.
- Seção 5.5, etapas 1 a 3: tarefas 2, 5 e 6. Etapas 4 em diante: fases 2 a 5 do roteiro.
- Regra de `CONFIRMED` e medida de alarme falso nas versões corrigidas: não entram nesta fase, que não confirma nada; entram na fase 3.
- Pontos de atenção: 1 e 2 testados na tarefa 1; 3 na tarefa 4; 4 na tarefa 3; 5 na tarefa 5.
