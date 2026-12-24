# Diagnóstico do repositório para o recorte da qualificação (23/12/2026)

**Recorte avaliado:** *"o que o ESBMC acrescenta a uma LLM na detecção de bugs em Python (exceção e resultado errado): quantos alarmes falsos remove, quantos bugs reais perde e por quê."*

---

## Veredito crítico sobre o recorte

A pergunta central é boa e cientificamente defensável, mas **hoje o recorte completo ainda não se sustenta nos dados nem no código** por quatro lacunas concretas:

1. **Falta o braço intermediário ("LLM + execução em Python, sem ESBMC").** Sem ele, não dá para separar o que é ganho do ESBMC do que é ganho da simples execução no CPython (`concrete_replay`).
2. **Quase não há medição pareada de verificação na versão corrigida.** Nos 47 bugs CPS (`docs/pgene601/dados_do_artigo/rodadas/`), a checagem na corrigida nunca rodou (`control=None`). Na comparação de prompts de 22–23/12 (`artifacts/comparacao_prompts_2026-12-22/`), há detecção em 98 corrigidas, mas **zero execuções de ESBMC**.
3. **A metade "resultado errado" está fraca demais para entrar em pé de igualdade com "exceção".** O oráculo de valor só consegue confirmar (`VALUE_CONFIRMED`) ou rejeitar (`PROPERTY_REJECTED`) se receber a versão corrigida (`--fixed-sources`), e hoje há apenas **1 caso** em um checkpoint abortado de 4 arquivos (`artifacts/quali_quixbugs_2026-12-07/v2_checkpoint.json`) e 1 caso histórico de outubro sem JSON no disco (`final-2026-10-17`).
4. **Não existe conjunto de teste final limpo pronto.** Quase todos os datasets do repositório foram usados para ajustar o pipeline (inclusive `dataset/bugs_novos_2026-11-17/`, que já rodou em 17/11). O pacote pós-corte (`artifacts/bugs_novos_quali_2026-12-23/`) ainda está vazio.

> **Ponto de atenção científica (decisão sua + orientador):** nos dados reais já coletados, o ESBMC confirmou poucos bugs reais (7–8/47 nos CPS; 1/14 nos novos; 1/6 nas issues AWS, em parte) e deixou passar muitos falsos positivos de harness nos scans (8/8 nos 5 scans AWS de 19/12 antes da M18). Isso **não invalida o recorte** — pode ser o achado mais honesto do trabalho — desde que a qualificação trate a pergunta como avaliação empírica do custo-benefício real do ESBMC, e avalie deixar **resultado errado** como estudo exploratório/limitação caso o prazo de janeiro aperte.

---

## 1. O que está pronto, parcial e não feito

| Componente | Estado | Situação real | Arquivo que comprova |
|---|---|---|---|
| Detecção só LLM (versão com bug e corrigida) | **Pronto** | `--mode hybrid --v2-stage detection` roda nos dois lados; scripts de preparo existem (`CORRIGIDO=1`). | `src/main.py` (L742–1177), `scripts/preparar_deteccao_corrigidas.py`, `scripts/comparar_prompts.sh` |
| Motor `LLM + ESBMC + replay CPython` para exceções | **Pronto** | Fluxo completo (grounding AST, recorte, JSON de tipos, harness, ESBMC, replay confinado, self-healing, filtros M18/M20). | `src/research_pipeline/verify/loop.py`, `render.py`, `esbmc_run.py`, `replay.py`, `healing.py` |
| Modo `scan` em repositórios reais + registro de execução | **Pronto** | Grafo de chamadas, PageRank, pré-filtro, dedupe, `execucoes.jsonl`, relatórios MD/HTML e mapas de scans/issues. | `src/research_pipeline/scan/pipeline.py`, `docs/experimentos/MAPA_SCANS.md`, `ISSUES.md` |
| Juiz LLM de "causa certa" (sem conferência humana) | **Parcial** | Roda sobre detecção (`same_defect`/`related`/`different`), mas a folha cega de 50 casos ainda não foi preenchida (kappa não medido). | `scripts/julgar_causa.py`, `artifacts/comparacao_prompts_2026-12-22/conferencia_fernanda/folha.html` |
| Oráculo de valor (resultado errado) | **Parcial** | Implementado com `A15` + `--fixed-sources`, mas sem versão corrigida para em `VALUE_VIOLATION`, tem linguagem de pós-condição muito restrita e é ignorado/invisível no `scan`. | `src/research_pipeline/verify/value_oracle.py`, `spec.py` (L187–272), `verify/report_buckets.py` (L50–58) |
| Avaliação automática de versão corrigida e perda por etapa | **Parcial** | `v2_evaluator.py` não pontua rodadas na corrigida (`evaluation: null`); `avaliacao_funcoes.md` zera BugsInPy por falta de `expected_type`; `report.py` não calcula direto "falsos alarmes removidos" nem "bugs perdidos por etapa". | `src/research_pipeline/v2_evaluator.py` (L129–244), `verify/report.py` (L35–118), `artifacts/base_bugsinpy_2026-12-13/avaliacao_funcoes.md` |
| Contabilização de `REPRODUCED_CPYTHON` do motor | **Parcial (com bug)** | `levels.py` só classifica `REPRODUCED_CPYTHON` como `cpython_only` quando vem do agente; vindo do motor (`--cpython-fallback`), cai em `llm_only` (`limit: other`). | `src/research_pipeline/verify/levels.py` (L92–134), `verify/outcome.py` (L68–70) |
| Modo "LLM + execução em Python (sem ESBMC)" | **Não feito** | Não existe flag/modo para pular `oracle.convert` e `esbmc_run.check`; `--cpython-fallback` só roda *depois* de o ESBMC falhar/recusar. | `src/main.py` (L766, 818–819), `src/research_pipeline/verify/loop.py` (L203–221, 338–340, 419–426, 603–605) |
| Script ponta-a-ponta (`end-to-end`) na versão corrigida | **Não feito** | `preparar_deteccao_corrigidas.py` e `comparar_prompts.sh` fixam `--v2-stage detection`; não há script pronto para rodar ESBMC na versão corrigida. | `scripts/preparar_deteccao_corrigidas.py` (L57–61), `scripts/comparar_prompts.sh` (L92) |
| Conjunto de teste final limpo (pós-corte) | **Não feito** | Apenas `buscar.py` criado; `buscar.log` tem 0 bytes e não existe `candidatos.json`. | `artifacts/bugs_novos_quali_2026-12-23/buscar.py`, `buscar.log` |

---

## 2. Dá para rodar as 3 configurações em versão com bug e corrigida?

| Configuração | Versão com bug | Versão corrigida | O que falta |
|---|---|---|---|
| **1. Só LLM** | **Sim** (`--mode hybrid --v2-stage detection`) | **Sim** (`scripts/preparar_deteccao_corrigidas.py` ou `CORRIGIDO=1 scripts/comparar_prompts.sh`) | (a) Pontuação automática na corrigida (`evaluation` fica `null`); (b) fechar a conferência humana do juiz LLM (`folha.html`); (c) `scripts/pareado.py` não funciona para `detection` (só lê `CONFIRMED` nos 47 CPS). |
| **2. LLM + execução em Python (sem ESBMC)** | **Não** | **Não** | Criar um modo/flag novo (ex.: `--verify-backend cpython`) que: (a) pule `resolve_rules`, `oracle.convert` (`precheck`) e `esbmc_run.check`; (b) gere o harness de replay a partir do `InputSpec` da LLM com estratégia própria para imports/stubs (sem depender do oráculo do ESBMC); (c) rode `concrete_replay` (idealmente com `random_runs > 0`, hoje `0` no `loop.py`) + filtros `_filter_reproduced` e, se for valor, `value_oracle.check_fixed`; (d) corrija `levels.py` para não marcar `REPRODUCED_CPYTHON` como `llm_only`. |
| **3. LLM + execução + ESBMC** | **Sim** (`--mode hybrid --v2-stage end-to-end`) | **Parcial** (só chamando `main.py` à mão, com buracos) | (a) Dois desenhos distintos precisam ser separados: *mesmas hipóteses da com bug verificadas na corrigida* (sofre `GROUNDING_FAILED` quando o patch altera a linha, e exige cuidado com `--context-sources` em `src/main.py:809`) vs. *detecção + ESBMC direto na corrigida* (sem script pronto, `evaluation: null`, e sem `--fixed-sources` para valor errado); (b) resolver `expected_type: None` no BugsInPy (`avaliacao_funcoes.md` reporta `0/10`); (c) relatório consolidado pareado comparando as 3 configurações bug a bug (falsos alarmes removidos e bugs perdidos por motivo). |

---

## 3. O que existe hoje para detectar resultado errado e suas limitações

**Como funciona hoje:** com a variante `A15` ligada (`prompt_variants.py:137–151`), a LLM marca `failure_mode: "wrong_result"` (opcionalmente com `A24` para inferir intenção). A etapa de síntese pede `returns` e `postcondition` (`prompts/value_property_prompt.txt`), o `verify/render.py` (L429–469) adiciona `assert <postcondition>` no fim do driver, o ESBMC busca contraexemplo e o CPython reexecuta (`VALUE_VIOLATION`). Por fim, `verify/value_oracle.py` (L52–63, 180–213) substitui a função pela versão de `--fixed-sources` e roda **uma vez no CPython** com a mesma entrada: se a corrigida satisfaz o `assert`, vira `VALUE_CONFIRMED`; se também viola, vira `PROPERTY_REJECTED`.

| Limitação | Onde aparece no código / dados | Impacto no recorte |
|---|---|---|
| **Exige versão corrigida (`--fixed-sources`) para confirmar ou rejeitar** | `verify/value_oracle.py` (L58–63, 203–213) | Sem `--fixed-sources` (caso real/scan ou rodada na versão corrigida), nunca chega a `VALUE_CONFIRMED` nem `PROPERTY_REJECTED`; para em `VALUE_VIOLATION` sem distinguir propriedade certa de inventada. |
| **Linguagem de pós-condição muito restrita** | `verify/spec.py` (L187–272) | Proíbe subscrito (`result[0]`, `d['k']`), `/`, `//`, `%`, métodos/funções (além de `len` e `isinstance`), atributos de `result`, `old(x)`, condicionais inline e compreensões. Muitos bugs reais de valor não cabem nessa gramática. |
| **Tipos de retorno e funções excluídas** | `verify/spec.py` (L263–264), `verify/render.py` (L507–508) | Proíbe retorno `object` (instâncias do projeto, arrays NumPy, iteradores) e rejeita construtores (`__init__`) já no `precheck`. |
| **Desligado de quase todas as melhorias do pipeline** | `verify/loop.py` (L349, 400–402, 419, 603), `verify/routing.py` (L60–65), `verify/render.py` (L560) | Sem `--ladder`, sem `--cpython-fallback`, sem `dynamic`/`pinned`, sem corte pós-suspeita, sem geração de `pytest` e **sem passar pelos filtros de FP (`_filter_reproduced`)**. |
| **Quebrado/invisível no modo `scan`** | `scan/pipeline.py` (L413–420, 790–791), `verify/report_buckets.py` (L50–58), `verify/agent_scan.py` (L55–61) | `scan` só ativa valor se `verifiable=False` (diverge de `main.py`), joga `VALUE_VIOLATION` em `unconfirmed`, omite do `scan_summary.md` e falha com `AGENT_FAILED` no modo agente. |
| **Controle `check_fixed` frágil e pontual** | `verify/value_oracle.py` (L123–200) | Testa só a 1 entrada do contraexemplo no CPython (não prova a propriedade na corrigida); retorna `unavailable` se o patch mudar assinatura, imports, helper fora do arquivo, `async def` ou a ordem das chamadas `nondet_*`. |
| **Evidência experimental quase nula hoje** | `artifacts/quali_quixbugs_2026-12-07/v2_checkpoint.json`, `docs/experimentos/README.md` (L873) | Apenas 1 `VALUE_CONFIRMED` em checkpoint abortado (4 arquivos do QuixBugs) e 1 em rodada de outubro sem JSON no disco (`final-2026-10-17`: 1 `VALUE_CONFIRMED`, 5 `VALUE_VIOLATION`, 3 `PROPERTY_REJECTED` em 277 arquivos). Nos scans AWS: 2 `VALUE_VIOLATION`, 0 bugs reais. |

---

## 4. Conjuntos de bugs já usados para ajustar o pipeline (não servem como teste final)

| Conjunto | Tamanho | Tipo de bug | Usado em ajustes / já exposto? | Evidência | Serve como teste final? |
|---|---:|---|---|---|---|
| `dataset/bugs_reais/` (259 BugsInPy + 30 commits) | 289 (277 det.) | 176 valor, 109 exceção, 4 incerto | **Sim (muito).** Rodadas de out/2026, `amostra_deteccao`, `conjunto_dificil`, `piloto_2026-12-08`, `base_bugsinpy_2026-12-13`, `bugsinpy_2026-12-22`, `comparacao_prompts_2026-12-22` (M22–M26, V7/V8). Coorte manual (115) foi selecionada por quebrar no ESBMC. | `docs/audits/auditoria_1_bugsinpy_2026-11-16.md`, `docs/experimentos/README.md`, `melhorias_scan.csv` | **Não** |
| `dataset/disciplina_pgene601/` | 47 (21 proj.) | 100% exceção | **Sim.** Motivou ajustes de nov/2026 (`%u`, namespace, `bytearray`, replay de geradores/`os`, regra por função, parada de reparo). | `docs/audits/auditoria_5_historico_comparabilidade_2026-11-16.md`, `docs/experimentos/README.md` (L1803) | **Não** |
| `dataset/bugs_novos_2026-11-17/` | 14 (+3 pend.) | 100% exceção | **Já rodado em 17/11** (fora da amostra na época; 1/14 confirmado). Além disso: N pequeno, 0 de resultado errado, 10/14 sem teste no PR, 3 bugs de 2021/2025, sem `funcao_corrigida/`. | `docs/pgene601/artigo/dados_para_o_artigo.md` (§4), `docs/experimentos/scans/registro_scan_amazon_2026-11-22.md` (L282–295) | **Não** (já rodado e insuficiente) |
| `dataset/bugsinpy_completo/` — parte executada | 63 de 220 | Não classificado | **Sim.** Rodaram em `bugsinpy_deteccao_2026-12-22` (`novo_00`/`novo_01`) e `comparacao_prompts_2026-12-22` (`triagem`/`ensaio`), guiando V7/V8 e M23–M26. | `artifacts/bugsinpy_deteccao_2026-12-22/`, `artifacts/comparacao_prompts_2026-12-22/` | **Não** |
| `comparacao_prompts_2026-12-22.json` → `confirmacao` | 200 | Misto (sem `failure_kind` nos 102 novos) | **Misto.** 0 rodaram em dez/2026, mas **98 vêm de `bugs_reais`** (expostos em out/2026) e **102 vêm de `bugsinpy_completo`** (nunca rodados). Todos são BugsInPy (2020: risco de memorização pela LLM). | `docs/experimentos/amostras/comparacao_prompts_2026-12-22.json`, `auditoria_1_bugsinpy_2026-11-16.md` (§5.1) | **Parcial** (serve para validar prompts no BugsInPy; os 102 novos não rodaram, mas são de 2020) |
| `dataset/bugsinpy_completo/` — sobra + espalhado | 55 (44 + 11) | Não classificado | Nunca executados no pipeline, mas são BugsInPy (2020) e 11 tocam >8 funções. | `docs/experimentos/amostras/bugsinpy_completo_blocos_2026-12-22.json` | **Não ideal** (BugsInPy de 2020) |
| `dataset/sv_quixbugs_amostra/` | 4 | 100% valor | **Já rodado** em 07/12 (apesar do README dizer "Ainda não rodado"), N=4, benchmark clássico de 2017. | `artifacts/quali_quixbugs_2026-12-07/v2_checkpoint.json` | **Não** |
| `dataset/disciplina_pgene601/adafruit_valor/` | 4 | 100% valor | Nunca rodado no pipeline (só CPython sem LLM e sonda ESBMC v8.6). N=4, depende de datasheet externo. | `scripts/pgene601_check_datasheet_props.py`, `dataset/disciplina_pgene601/adafruit_valor/` | **Não** (só piloto pequeno) |
| Scans AWS e CPS | Vários repos | Sem gabarito | **Sim.** Motivaram M02–M20 (`INVENTED_NONE`, `INVENTED_KEY`, `DEPENDS_ON_LIBRARY`, `caller_handlers`, `--cpython-fallback`). | `docs/experimentos/melhorias_scan.csv`, `MAPA_SCANS.md` | **Não** (sem gabarito e usados em ajustes) |
| `dataset/v1_sintetico/` (70) e `dataset/code_smell/` (379) | 70 / 379 | Sintético / Smells | Legado V1 / fora do escopo de bugs. | `dataset/v1_sintetico/`, `dataset/code_smell/` | **Não** |
| `artifacts/bugs_novos_quali_2026-12-23/` | **0** | Exceção + valor (previsto) | **Vazio.** Só `buscar.py` e `buscar.log` (0 bytes). | `artifacts/bugs_novos_quali_2026-12-23/` | **Candidato a teste final** (após coletar) |

---

## 5. Números que podem (e os que não podem) ir para a qualificação

### 5A. Podem ir como resultados preliminares (sempre declarando as ressalvas)

| Bloco | Números verificados | Origem exata | Ressalvas obrigatórias |
|---|---|---|---|
| **47 bugs CPS (fim a fim, 3 repetições congeladas)** | `r1`/`r2`/`r3` (106/105/103 hipóteses): **Confirmado ESBMC 8, 7, 8 / 47**; **Apontado e reproduzido (CPython) 13, 11, 11 / 47** (5 só CPython em `r1`); recusas ESBMC em `r1`: **20 bugs**. Baselines nos 47: `mypy` 2/47 (padrão) e 5/47 (`--check-untyped-defs`), `pylint` 8/47 (padrão, 3 certos) e 2/47 (`-E`), `pytest` dos PRs 10/11 (36 sem teste). Custo `r1`: 560 chamadas, 11,4M tokens (~US$ 42 equiv.). | `docs/pgene601/dados_do_artigo/rodadas/congelado-2026-11-{16-r1,28-r2,28-r3}/v2_verify_report.json`, `docs/pgene601/dados_do_artigo/comparacao/` | Conjunto de desenvolvimento; **sem versão corrigida** (`control=None`); só exceção; ESBMC 8.6.0 (antigo); nível "apontado" (46–47/47) não discrimina. |
| **14 bugs novos CPS (fora da amostra)** | **1/14** confirmado limpo pelo ESBMC (`solis #448`, Wilson 95%: 1%–31%; Fisher vs 47: p=0,16 reprod., p=0,67 ESBMC). Baselines: `mypy` 2/14, `pylint` 5/14 (padrão, 3 certos) e 3/14 (`-E`). | `docs/pgene601/artigo/dados_para_o_artigo.md` (§3–§4), `docs/experimentos/scans/registro_scan_amazon_2026-11-22.md` (L282–295) | N muito pequeno; **os JSONs originais não estão mais em `artifacts/`** (só existem os resumos e `pylint_novos.json`); `--bound 20` vs `5` nos 47; só exceção. |
| **Scans reais (AWS + CPS) e issues abertas** | **AWS dez/2026 (10 scans concluídos, 504 hipóteses):** 17 `CONFIRMED`, 241 `LLM_ONLY` (47,8%), 2 `VALUE_VIOLATION`. **Falsos positivos no `CONFIRMED`:** 8/8 nos 5 scans AWS de 19/12; 8/9 no `botocore` antes de M07/M08; 5/5 nos primeiros CPS. **M18 offline:** filtrou **5/8 FPs (62,5%)** preservando `botocore#3917`. **Issues abertas:** 6 AWS (**1 `CONFIRMED` em parte**, 2 `LLM_ONLY`, 2 `held`, 1 leitura); 14 de scans CPS (3 ESBMC, 1 CPython, 10 leitura). **ESBMC-Python:** **53 issues abertas** (51 corrigidas, 1 com PR mergeado, 1 `not_planned`). | `artifacts/scan_*/scan_report.json`, `docs/experimentos/ISSUES.md`, `MAPA_SCANS.md`, `melhorias_scan.csv`, `docs/pgene601/artigo/dados_para_o_artigo.md` (§5.1–§5.3) | Sem gabarito (não mede recall global); cobertura parcial (20–60 funções/repo); commits e melhorias mudaram entre scans; M18–M22 ainda sem scan novo completo. |
| **Detecção + versão corrigida em 100/98 bugs BugsInPy (só LLM)** | Em 100 bugs (1 rep., juiz Opus 5.5): Sonnet `V0=22, V1=31, V2=33, V7=30, V8=40`; Opus `V0=36, V1=40, V2=50, V8=61`; Gemini `V0=39` (528 achados). **Nos 98 com versão corrigida:** `V2-opus` 49→0 mesmo defeito (mas achados **244→214**, 83/98 funções ainda com aviso); `V2-sonnet` 32→1 (achados **167→164**, 70/98 com aviso); `V8-sonnet` 38→0 (achados **132→126**, 66/98 com aviso). | `artifacts/comparacao_prompts_2026-12-22/triagem/tabela.txt`, `triagem/juiz/placar.json`, `triagem_corrigida/juiz/placar.json` | **Zero ESBMC** (só detecção); juiz LLM **sem conferência humana** (viés pró-Opus); 1 repetição; conjunto de triagem (desenvolvimento); risco de memorização do BugsInPy. |
| **Infraestrutura ESBMC (solvers e versões)** | QuixBugs SV-COMP (42 tarefas, 30s, v8.8): `bitwuzla` 6/42 e `boolector` 6/42 vs `z3` 3/42 e `cvc5` 2/42 (padrão SV-COMP: 9/42). Comparação `v8.8` vs `master 8.9.0` (307 programas): concordam em 244/307 (79,5%); tempo total 14.144 s → 7.771 s. | `artifacts/solvers_2026-12-11/oficial_v8.8_quixbugs.json`, `artifacts/esbmc_88_vs_master_2026-12-19/resultados.jsonl`, `resumo_2026-12-20.md` | Serve só como justificativa técnica de solver/engenharia; 33 de 63 diferenças `v8.8` vs `8.9` eram bug do nosso parser (M19), não regressão do ESBMC. |

### 5B. O que NÃO deve ir como resultado (e por quê)

| Artefato | Motivo para ficar de fora |
|---|---|
| `artifacts/quali_quixbugs_2026-12-07/` | Abortado por timeout (`saiu 124`, sem `v2_verify_report.json`), apenas 4 arquivos e 7/9 hipóteses. |
| `artifacts/base_bugsinpy_2026-12-13/` e `artifacts/bugsinpy_2026-12-22/` | Amostra minúscula (`n=10`), sem controle na corrigida (`control=None`), bug `0/10` em `avaliacao_funcoes.md` (`expected_type: None`), e `NameError` de `_esbmc_end_path` em 30/118 programas (M22). |
| `artifacts/piloto_2026-12-08/passagem/` | Braço `agente` está vazio (nunca rodou); `motor` tem `n=10` (1/10 `CONFIRMED`). Parte 1 (detecção em 48/50) foi superada pela comparação de 22–23/12. |
| `artifacts/bugsinpy_deteccao_2026-12-22/` | Só detecção, `evaluation: null` em todos os arquivos e `novo_01-sonnet` incompleto (26/43). |
| `docs/experimentos/fase-8/`, `fase-9/`, `final-2026-10-17` | Pipeline de outubro (ESBMC 8.5/8.6, antes das refatorações e filtros M01–M22); o JSON de `final-2026-10-17` não existe mais no disco. |

---

## 6. Próximas 5 tarefas, em ordem (pequenas)

| Ordem | Tarefa | Custo de API | Entrega objetiva |
|---|---|---|---|
| **1** | **Fechar a decisão de recorte e o protocolo escrito** — decidir (com orientador) se *resultado errado* entra na quali como estudo piloto pequeno/limitação ou se o núcleo fica em *exceções*, e registrar antes da coleta a regra do conjunto de teste e a definição de alarme falso na versão corrigida. | Zero | Documento curto em `docs/quali/protocolo.md` fechado pela autora. |
| **2** | **Implementar o braço "LLM + execução em Python (sem ESBMC)" e corrigir as métricas** — criar flag (ex.: `--verify-backend cpython`) sem chamar ESBMC, corrigir `verify/levels.py` (`REPRODUCED_CPYTHON` do motor), corrigir a contagem quando `expected_type` é ausente e adicionar saída pareada das 3 configurações (alarmes falsos removidos e bugs perdidos por motivo) com testes unitários. | Zero | Código + testes passando offline; comando pronto para bug e corrigida nas 3 configurações. |
| **3** | **Conferir a amostra cega do juiz LLM e congelar o prompt** — Fernanda preenche `artifacts/comparacao_prompts_2026-12-22/conferencia_fernanda/folha.html` (50 casos) para calcular o kappa humano do juiz e congelar o prompt/modelo da etapa de detecção. | Zero | Kappa calculado e prompt congelado para o experimento principal. |
| **4** | **Coletar e rotular o conjunto de teste limpo pós-corte** — rodar `artifacts/bugs_novos_quali_2026-12-23/buscar.py` (PRs recentes com teste, fora dos projetos já usados), filtrar pela regra da Tarefa 1 e gerar `funcao_com_bug/`, `funcao_corrigida/`, `arquivo_com_bug/` e `arquivo_corrigido/` (ex.: 40–60 bugs, marcando exceção vs. resultado errado). | Zero | Dataset novo congelado em `dataset/bugs_quali_2027/` (nunca usado para ajustar o pipeline). |
| **5** | **Congelar commit + ESBMC e rodar o experimento pareado nas 3 configurações** — sobre a mesma detecção (buggy e fixed), rodar (1) só LLM, (2) LLM + CPython e (3) LLM + CPython + ESBMC no conjunto limpo (com estimativa de tokens/cota aprovada antes) e auditar os números por script. | Pago (autorizar antes) | Tabela central da qualificação: alarmes falsos removidos, bugs reais perdidos e motivo de cada perda. |

---

*Nota de transparência: diagnóstico produzido por inspeção direta do código-fonte, datasets, logs e relatórios JSON/MD existentes no repositório em 23/12/2026, sem alterar código e sem executar chamadas de API ou experimentos. Todas as decisões de recorte, escopo e prioridades permanecem com a autora.*
