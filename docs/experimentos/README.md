# Registro de experimentos

Rodada de 10/11/2026, em andamento: [varredura do pymodbus com Codex](scans/scan_pymodbus_codex_2026-11-10.md).

Rodada de 10/11/2026: [varredura do pyserial e revisão dos resultados](scans/scan_pyserial_2026-11-10.md). A investigação dos crashes está em andamento.

Rodada de 12/11/2026: [varredura do Adafruit CircuitPython GPS pela CLI `llm-esbmc`](scans/scan_cps_gps_2026-11-12.md). 2 confirmados pelo ESBMC, ambos com alcance a verificar.

Toda rodada do pipeline entra aqui: o que foi, quando, com qual código, com qual comando, onde está a
saída e o que deu. As saídas ficam em `artifacts/v2/<pasta>` (fora do git); este registro é a parte
versionada. Rodada nova = linha nova na tabela e seção nova abaixo, antes de discutir o resultado.

Os arquivos de cada rodada ficam em `fase-N/<pasta>/`: relatório, checkpoint (as respostas da LLM,
que permitem recalcular tudo sem chamá-la de novo), resultados do agente, telemetria, log e um
`resumo.json`. Os programas e harnesses gerados ficam só em `artifacts/` (cerca de 225 MB). Rodada
nova: `python scripts/archive_runs.py <pasta> --fase N`.

Código: o commit vigente quando a rodada começou. "+ não commitado (→ X)" quer dizer que a rodada usou
uma mudança que só depois virou o commit X.

Comando base da V2 (variações indicadas em cada rodada):

```
PYTHONPATH=src .venv/bin/python src/main.py --mode hybrid --v2-stage end-to-end \
  --input <entrada> --ground-truth dataset/bugs_reais/ground_truths.json \
  --verification-sources dataset/bugs_reais/arquivo_com_bug \
  --backend claude_cli --model claude-sonnet-5-5 --synth-backend claude_cli --synth-model claude-sonnet-5-5 \
  --bound 5 --timeout 180 --output-dir artifacts/v2/<pasta>
```

ESBMC: `/usr/local/bin/esbmc` 8.5.0 (release oficial). Limite de memória `ulimit -v 8000000`.

## Linha do tempo da V2

Cada fase é uma mudança no pipeline; as rodadas embaixo dela são as que mediram aquela versão. As
fases 1 a 3 usavam o motor antigo, em que a LLM escrevia o harness inteiro e não havia reexecução no
CPython: os "confirmados" daquela época (`confirmed_driver`, `confirmed_on_abstraction`) **não são
comparáveis** com os `CONFIRMED` de hoje. As auditorias de 09/09 e 28/09 acharam harnesses com
asserção tautológica e confirmações só na abstração, e por isso a confirmação passou a exigir que o
código original quebre no CPython (fase 4).

| Fase | Período | Mudança no pipeline | Commits principais |
|---|---|---|---|
| 1 | 01 a 09/09 | modo `scan`: a LLM sintetiza o harness inteiro (escalar, driver, recorte); filtros de tautologia | b0a112e, fc9a07f, fea37e1, 6ee8821, 831c344 |
| 2 | 10 a 22/09 | `hybrid` vira o pipeline V2 principal; dataset auditado; backends Gemini, Claude CLI e Ollama; só categorias formais | 8d05475, b5a726d, 423df64, 50f0fdf |
| 3 | 25 a 28/09 | detecção em estágios e com evidência; 4 estratégias de harness como categoria; rejeita artefatos do verificador | de3c35f, d9a2455, 064af9e |
| 4 | 29/09 | **motor `verify`**: a LLM só dá tipos em JSON, harness montado pelo código, stubs de biblioteca, reexecução no CPython; agente experimental | 4d73e76, 1811867, 6d534cd, 2b7aef1, 6dc6845 |
| 5 | 29 a 30/09 | cobertura do harness: regras gerais de recorte; correções da revisão | 76135ea, 1095afa |
| 6 | 01/10 | oráculo do ESBMC decide o que vira stub; limites maiores e troca de solver; reexecução com o contraexemplo; agente vira nível 2 | f7819c2, 463b0fd, 58e052b, 2aa34a6 |
| 7 | 01 a 04/10 | dataset com 289 bugs; `failure_kind` e `crash_expressions`; **sem categoria**: a LLM decide o que vai ao ESBMC; triagem | 55a653e, abe21dc, 5a8b31c, 01a289f, 1a4b70f, 190e3a4, 02d5785 |
| 8 | 05 a 06/10 | harness: imports aninhados, oráculo lê constante e classe base; aterramento aceita `if ...:`; ponteiro nulo em modelo; retomada refaz falhas de infraestrutura | ae3e7c7, 48a3b67, 4160200, fcf3611 |

### Fase 1: modo `scan`, a LLM escreve o harness (01 a 09/09)

| Data | Pasta | Modelo | Entrada | Resultado |
|---|---|---|---|---|
| 02/09 | `local_validation` | deepseek-r1-7b, glm-4.7-flash, qwen2.5-coder-7b, qwen3-coder-30b (Ollama) | `dz_real_01` | teste de viabilidade com modelos locais |
| 05/09 | `driver-slice-117-rerun` | gpt-4o-mini, síntese via Codex | 117 hipóteses do gabarito (`--v2-stage synthesis`) | 66 `confirmed_driver`, 15 na abstração, 20 seguros, 2 harness inválido |
| 08/09 | `end-to-end-117` | gpt-4o-mini, síntese via Codex | 104 arquivos, ponta a ponta | 100 hipóteses: 71 `confirmed_driver`, 14 na abstração |

Conclusão da época: números altos, mas a auditoria seguinte mostrou que muitos harnesses testavam uma
abstração escrita pela LLM, não o código real.

### Fase 2: `hybrid` como V2 principal, vários backends (10 a 22/09)

| Data | Pasta | Modelo | Entrada | Resultado |
|---|---|---|---|---|
| 11/09 | `e2e-smoke-gpt4o-mini` | gpt-4o-mini | 3 arquivos | 2 hipóteses, 2 confirmadas (teste de encanamento) |
| 11/09 | `e2e-gemini-smoke` | gemini-3.6-flash | 3 arquivos | 4 hipóteses, 3 confirmadas (teste de encanamento) |
| 11/09 | `e2e-gemini-40` | gemini-3.6-flash | 40 arquivos | incompleta (cota); 11 funções analisadas |
| 11/09 | `e2e-gemini-40-lite` | gemini-3.1-flash-lite | 40 arquivos | 70 hipóteses: 36 driver, 5 nativas, 10 na abstração, 12 seguras |
| 20/09 | `e2e-gemini-40-retry` | gemini-3.6-flash | 40 arquivos | incompleta (cota) |
| 21/09 | `e2e-claude-cli-40` | Claude via CLI | 40 arquivos | só detecção (48 funções, 46 achados) |
| 21/09 | `e2e-gemini-40-v2` | gemini-2.5-flash | 40 arquivos | detecção parcial (20 funções) |
| 22/09 | `e2e-ollama-40` | qwen2.5-coder:7b local | 40 arquivos | só detecção (37 funções, 71 achados) |
| 22/09 | `e2e-gemini-2026-09-22` | gemini-2.5-flash | 121 arquivos | detecção parcial (15 funções) |
| 22/09 | `e2e-gpt-4o-mini` | gpt-4o-mini | 97 arquivos | 147 hipóteses: 43 inconclusivas, 24 harness inválido, 29 na abstração, 9 driver, 6 nativas |

Conclusão: com o dataset auditado, as confirmações caíram e o "harness inválido" e o "inconclusivo"
dominaram; vários backends pararam por cota.

### Fase 3: detecção em estágios e estratégias de harness (25 a 28/09)

| Data | Pasta | Modelo | Entrada | Resultado |
|---|---|---|---|---|
| 27/09 | `e2e-2026-09-27-codex-single` | Codex CLI | 97 arquivos | incompleta |
| 27/09 | `e2e-2026-09-27-gpt-4.1-mini-single` | gpt-4.1-mini | 97 arquivos | incompleta (19 funções) |
| 28/09 | `e2e-2026-09-27-gpt-4o-mini-single` | gpt-4o-mini | 97 arquivos | 135 hipóteses: 34 inconclusivas, 33 harness inválido, 25 na abstração, 8 driver, 6 nativas |
| 28/09 | `e2e-2026-09-28-gpt-4o-mini-two-stage` | gpt-4o-mini | 97 arquivos, detecção em 2 estágios | interrompida (111 funções, 57 achados) |
| 28/09 | `fp12-new-pipeline`, `fp12-gpt4o-mini`, `fp12-gpt4o-mini-rerun`, `fp12-gpt4o-mini-full`, `fp12-invalid-gpt4o-mini-fixed` | gpt-4o-mini | subconjunto para investigar falsos positivos | a mais completa (`-full`): 20 hipóteses, 9 harness inválido, 3 driver, 2 na abstração |

Conclusão: o harness escrito pela LLM continuava inválido ou abstrato demais; decisão de trocar o motor.

### Fase 4: motor `verify` (29/09)

A LLM passa a dar só tipos em JSON; o código monta o harness; confirmação exige reexecução no CPython.
"Oráculo" = hipóteses tiradas do gabarito (mede só a verificação).

| Data | Pasta | O que foi | Resultado |
|---|---|---|---|
| 29/09 | `verify-2026-09-29-gpt-4o-mini-oracle` a `-r5` | ajustes sucessivos do motor, gpt-4o-mini, hipóteses do gabarito | r5 (125 hipóteses): 0 `CONFIRMED`, 7 `NOT_CONFIRMED`, 65 `UNSUPPORTED`, 26 dependência, 14 especificação |
| 29/09 | `agent-arm-smoke`, `agent-arm-2026-09-29-oracle` | agente (Claude Code + plugin ESBMC) nos casos em que o motor parava | 49 casos: 4 `CONFIRMED` (6 depois da reavaliação de 01/10) |
| 29/09 | `exp-2026-09-29-oracle-repair`, `exp-oracle-repair-rep2`, `-rep3` | reparo guiado pelo erro do ESBMC, 3 repetições | 3, 2 e 3 `CONFIRMED` |
| 29/09 | `exp-2026-09-29-oracle-resample`, `exp-oracle-resample-rep2`, `-rep3` | linha de base: pedir de novo sem o erro | 2, 2 e 1 `CONFIRMED` |
| 29/09 | `exp-2026-09-29-oracle-fixed` | controle nas versões corrigidas | 0 `CONFIRMED` |
| 29/09 | `verify-2026-09-29-gpt-4o-mini-e2e` | ponta a ponta com o motor novo | função 101, expressão equivalente 42; 1 `CONFIRMED` |

### Fase 5: cobertura do harness (29 a 30/09)

| Data | Pasta | O que foi | Resultado |
|---|---|---|---|
| 29/09 | `exp-oracle-repair-cobertura.pre-review` | regras gerais de recorte, antes da revisão de código | parcial: 3 `CONFIRMED` |
| 30/09 | `exp-oracle-repair-cobertura` | idem, depois das correções da revisão | 125 hipóteses: 3 `CONFIRMED`, 6 `NOT_CONFIRMED`, 72 `UNSUPPORTED`, 21 dependência |
| 30/09 | `exp-oracle-fixed-cobertura` | controle nas versões corrigidas | 0 `CONFIRMED` |
| 29/09 | `e2e-gpt-4o-mini-cobertura`, `e2e-gpt-5.5-cobertura` | ponta a ponta com a cobertura nova | incompletas (a de gpt-5.5 parou na detecção, 28 funções) |

Conclusão: a cobertura do harness não aumentou as confirmações (3 → 3); 11 "recusas do ESBMC" eram
erro do recorte ou dos stubs.

### Fase 6: oráculo do ESBMC e agente como nível 2 (01/10)

| Data | Pasta | O que foi | Resultado |
|---|---|---|---|
| 01/10 | `engine-2026-10-01` | especificações gravadas de 30/09 passadas pelo harness novo, sem LLM | 125 hipóteses: 3 `CONFIRMED`, 9 `NOT_CONFIRMED`, 76 `UNSUPPORTED`; com veredito 17 (eram 11) |
| 01/10 | `engine-fixed-2026-10-01` | controle nas versões corrigidas | 0 `CONFIRMED` |
| 01/10 | reavaliação de `agent-arm-2026-09-29-oracle` | harnesses do agente com a reexecução nova | `CONFIRMED` 4 → 6 |

Detalhes: `docs/historico/harness_oraculo_esbmc_2026-10-01.md`.

## Fases 7 e 8 (04 a 06/10)

| Data | Pasta (`artifacts/v2/`) | O que foi | Código | Resultado principal |
|---|---|---|---|---|
| 04/10 | `triage-2026-10-04-sonnet-20` | teste do prompt sem categoria, 20 bugs | 01a289f | função 12/20, linha 3/20; segurou 6 de 8 que quebram |
| 04/10 | `agent-control-fixed-2026-10-04` | controle do agente nas versões corrigidas | 01a289f | 0 confirmações falsas (2 testáveis) |
| 04/10 | `triage-2026-10-04-sonnet-20-prompt2` | mesmo, com exceção de biblioteca valendo | + não commitado (→ 190e3a4) | mandou 4 de 5 que quebram; função 9/20 |
| 04/10 | `smoke-2026-10-04` | encanamento sem LLM, etapa 0 | 02d5785 | 204/289 prontos; 65/82 alcançáveis |
| 04/10 | `smoke-2026-10-04-esbmc` | encanamento sem LLM, etapa 1 (tipos chutados) | 02d5785 | 0 erros internos |
| 04 a 05/10 | `full-2026-10-04-sonnet` | **rodada grande**, nível 1, 277 arquivos | 02d5785 (+ retomada → ae3e7c7) | função 178/277, linha 82/277; 22 vereditos; 5 confirmados |
| 05/10 | `replay-2026-10-05-imports` | imports dentro de funções, sem LLM | + não commitado (→ 48a3b67) | erro de módulo some; +2 vereditos |
| 05/10 | `replay-2026-10-05-bases` | classe base ausente, sem LLM | + não commitado (→ 48a3b67) | erro de classe base some; 0 vereditos novos |
| 05 a 06/10 | `agent-2026-10-05-sonnet` | agente em 28 casos escolhidos pelo gabarito | 48a3b67 | 2 confirmados; 12/28 com veredito |
| 06/10 | `full-2026-10-05-regrounded` | rodada grande refeita nas 35 "expressão não encontrada" | + não commitado (→ 4160200) | 25 aterram de novo; +1 confirmado (falso alarme) |
| 06/10 | `agent-2026-10-05-sonnet-reverify.json` | reavaliação dos harnesses do agente, sem agente | + não commitado (→ fcf3611) | confirmados 2 → 4 |
| 06/10 | `control-fixed-2026-10-06` | controle do nível 1 nas versões corrigidas | + não commitado (→ 4160200, fcf3611) | 1 confirmação na versão corrigida (ir_real_03) |
| 06/10 | `replay-2026-10-06-nullrule` | regra do ponteiro nulo nos "seguro" do nível 1 | fcf3611 | nenhum veredito mudou |
| 06/10 em diante | `agent-2026-10-06-e2e` | **agente em todas as 156 travadas**, sem filtro | fcf3611 | parado em 82 de 156: 4 confirmações, nenhuma no bug do gabarito |

## Rodadas

### triage-2026-10-04-sonnet-20

- **Objetivo:** primeiro teste real do prompt V2 sem categoria (a LLM decide `verifiable`).
- **Entrada:** 20 bugs sorteados (semente 42): 10 que quebram (6 locais, 4 modeláveis) e 10 que não
  quebram (7 resultado errado, 3 não modeláveis). Lista: nm_real_25, bip_luigi_33, av_real_02,
  oob_real_09, bip_youtube_dl_21, bip_spacy_1, bip_pandas_142, bip_keras_3, bip_keras_25,
  vm_real_06, ip_real_24, bip_fastapi_9, tm_real_02, bip_tornado_5, bip_ansible_5, bip_ansible_3,
  bip_httpie_4, bip_pandas_102, bip_pandas_106, bip_pandas_35.
- **Comando:** base, com `--input` nos 20 arquivos de `funcao_com_bug/`.
- **Resultado:** função 12/20, linha 3/20 (6/20 depois do gabarito com `crash_expressions`). Dos 8
  que quebram e foram achados, mandou 2 e segurou 6 ("vem de biblioteca"). Verificação: 0 de 5 com
  veredito. 29 chamadas da LLM, 0 falhas.
- **Conclusão:** o prompt funciona, mas segura exceção de biblioteca; motivou 190e3a4.

### triage-2026-10-04-sonnet-20-prompt2

- **Objetivo:** mesmo teste com o prompt ajustado (exceção de biblioteca documentada conta).
- **Resultado:** mandou 4 de 5 que quebram; o que manda costuma ser outra quebra da mesma função.
  Função 9/20 (variação da LLM). Verificação: 1 de 11 com veredito.
- **Conclusão:** o gargalo é achar a linha exata; os mesmos 20 bugs inspiraram o ajuste, então o
  ganho aqui é otimista.

### agent-control-fixed-2026-10-04

- **Objetivo:** controle de confirmação falsa do nível 2 nas versões corrigidas.
- **Entrada:** os 6 bugs que o agente confirmou em 30/09; em 4 a linha do bug não existe na versão
  corrigida, então só `nm_real_12` e `ip_real_14` testam algo.
- **Comando:** `scripts/v2_agent_arm.py --report <entrada> --verification-sources dataset/bugs_reais/arquivo_corrigido`.
- **Resultado:** 0 confirmações falsas. `ip_real_14`: o ESBMC acusou `ZeroDivisionError` e o CPython
  não reproduziu (a reexecução barrou um falso positivo).

### smoke-2026-10-04 e smoke-2026-10-04-esbmc

- **Objetivo:** validar o encanamento nos 289 bugs antes da rodada grande, sem LLM.
- **Comando:** `scripts/v2_verify_smoke.py --out ...` (etapa 0) e com `--esbmc /usr/local/bin/esbmc --timeout 60` (etapa 1).
- **Resultado:** etapa 0: 204 prontos, 69 não suportados, 12 dependência, 4 aterramento (limites
  conhecidos: `async`, classe aninhada, nível de módulo). Etapa 1: 0 `PIPELINE_ERROR`; os vereditos
  não valem como resultado (tipos chutados).

### full-2026-10-04-sonnet (rodada grande)

- **Objetivo:** primeiro número ponta a ponta do pipeline sem categoria, nível 1.
- **Entrada:** `dataset/bugs_reais/funcao_com_bug` (277 arquivos; os 12 de contexto de patch ficam fora).
- **Comando:** base; lançado com `setsid nohup`, retomado com `--resume` depois do limite da
  assinatura (37 hipóteses) e de um timeout de rede (1 hipótese).
- **Resultado:**
  - detecção: arquivo 181/277, função 178/277 (64%), linha 82/277 (30%); 0 erros de detecção;
  - triagem (bugs achados na linha): mandou 43/45 dos que quebram, segurou 24/36 dos que não quebram;
  - verificação: 232 hipóteses, 22 com veredito do ESBMC, 5 `CONFIRMED` em 4 bugs (av_real_01,
    oob_real_01, oob_real_02 e bip_thefuck_11, este uma quebra fora do gabarito);
  - travadas: contexto do harness 115, LLM com expressão inexistente 44, ESBMC 49 (linguagem 27,
    falha interna 13, tempo 5, outros 4).

### replay-2026-10-05-imports e replay-2026-10-05-bases

- **Objetivo:** medir correções do harness sem LLM, reaproveitando os tipos da rodada grande.
- **Comando:** `scripts/v2_replay_specs.py artifacts/v2/full-2026-10-04-sonnet/v2_verify_report.json --esbmc /usr/local/bin/esbmc --timeout 180 --only <ids>`.
- **Resultado:** imports: 15 hipóteses, o erro de módulo some em todas, 2 ganham veredito. Classes
  base: 5 hipóteses, o erro some, todas param no limite seguinte do ESBMC.

### agent-2026-10-05-sonnet

- **Objetivo:** medir se mais contexto (agente, nível 2) destrava casos.
- **Entrada:** 28 hipóteses travadas no nível 1 que apontam a linha do bug do gabarito e são
  alcançáveis (escolha usa o gabarito: serve para medir o ganho de contexto, não como resultado
  ponta a ponta).
- **Comando:** `scripts/v2_agent_arm.py --report <entrada> --model claude-sonnet-5-5 --out ...`.
- **Resultado:** 12/28 com veredito, 2 `CONFIRMED` (ip_real_14, nm_real_14); 5 `ESBMC_MISSED`.
- **Reavaliação** (`agent-2026-10-05-sonnet-reverify.json`, `scripts/v2_agent_reverify.py`, com a
  regra do ponteiro nulo): 4 `CONFIRMED` (+ bip_luigi_21, bip_pandas_33). Falsos negativos do
  ESBMC restantes: av_real_03, bip_thefuck_4, tm_real_09, tm_real_10.

### full-2026-10-05-regrounded

- **Objetivo:** refazer as 35 hipóteses descartadas como "expressão não encontrada" com o
  aterramento que aceita `if ...:` e `;`.
- **Comando:** cópia de `full-2026-10-04-sonnet`, sem os 35 vereditos, e `--resume`.
- **Resultado:** 25 aterram; 1 vira `CONFIRMED` (ir_real_03, falso alarme: ver controle abaixo);
  as outras param no harness ou no ESBMC. Total do nível 1: 23 vereditos, 6 `CONFIRMED`.

### control-fixed-2026-10-06

- **Objetivo:** controle de confirmação falsa do nível 1 nas versões corrigidas.
- **Comando:** `scripts/v2_replay_specs.py artifacts/v2/full-2026-10-05-regrounded/v2_verify_report.json --sources dataset/bugs_reais/arquivo_corrigido --strict-sources`.
- **Resultado:** 1 `CONFIRMED` na versão corrigida: ir_real_03. A função recebe `pattern` e
  `pattern_len` separados e o chamador sempre passa `len(pattern)`; o harness os gera incoerentes.
  Limitação: a função é verificada sem o contrato de quem chama.

### replay-2026-10-06-nullrule

- **Objetivo:** ver se a regra do ponteiro nulo muda vereditos "seguro" do nível 1.
- **Resultado:** nenhuma das 9 hipóteses mudou. (O `scripts/v2_reverdict.py` não serve para isso: ele
  reexecuta sem os valores do contraexemplo e não refaz a leitura do ESBMC.)

### agent-2026-10-06-e2e (parado em 82 de 156)

- **Objetivo:** número ponta a ponta honesto do nível 2: agente em todas as hipóteses travadas no
  nível 1, sem usar o gabarito na escolha.
- **Entrada:** 156 hipóteses (as 184 travadas distintas menos as 28 já feitas em `agent-2026-10-05-sonnet`).
- **Comando:** `scripts/v2_agent_arm.py --report artifacts/v2/agent-2026-10-06-e2e/input_report.json --model claude-sonnet-5-5 --out artifacts/v2/agent-2026-10-06-e2e`.
- **Observação:** processos `esbmc` órfãos do agente acumularam memória (21 de 23 GB) e foram
  encerrados com `kill -9` em 06/10; corrigido em `procs.run_group` (o pipeline adota e mata os
  órfãos), que também pega os laços de espera que o agente deixava em segundo plano.
- **Resultado (parado em 06/10, 82 de 156):** UNSUPPORTED 29, UNVALIDATED 17, AGENT_FAILED 13,
  CONFIRMED 4, NOT_CONFIRMED 4, ESBMC_ERROR 4, MISSING_DEPENDENCY 4, ESBMC_TIMEOUT 3, ESBMC_MISSED 3,
  OTHER_FAILURE 1. As 4 confirmações (bip_fastapi_10, bip_matplotlib_16, bip_matplotlib_6,
  bip_youtube_dl_3) não estão na linha do bug do gabarito.
- **Decisão:** parado porque não acrescentava à métrica principal. Daqui em diante as mudanças de
  harness são medidas num conjunto fixo de casos difíceis, não em rodadas completas.

## Fase 9 (06/10): validação dos vereditos e variantes do prompt de detecção

Mudança no pipeline: ferramentas de validação (`scripts/v2_validate.py`), modo só detecção
(`--v2-stage detection`), variantes do prompt (`--v2-variants`), amostra fixa de 50 bugs para
comparar prompts (`dataset/bugs_reais/amostra_deteccao.json`) e conjunto fixo de 20 casos difíceis
para medir o harness (`dataset/bugs_reais/conjunto_dificil.json`). Branch `feat/validacao-deteccao`.

### Validação de `full-2026-10-05-regrounded` (`validation.json` na pasta da fase 8)

- **Comando:** `scripts/v2_validate.py artifacts/v2/full-2026-10-05-regrounded --control artifacts/v2/control-fixed-2026-10-06/report_0of1.json --mutants` (código 4a4d790).
- **Função preservada (V1):** 0 alteradas em 23 vereditos com programa. A primeira passada acusou 7,
  todos trocas do próprio recorte (`re.findall` virando o stub `_esbmc_re_findall`; `email.utils`
  virando `email_utils`); a checagem passou a aceitar esses nomes de stub (commits dd8303d e 4a4d790).
  A passada antiga ficou em `validation-v1-rigida.json`.
- **Vacuidade (V2):** 3 `NOT_CONFIRMED` eram vazios (o ESBMC não alcança a linha): as 3 hipóteses de
  `urljoin` (bip_youtube_dl_13 e 21), agora `NOT_CONFIRMED_VACUOUS`.
- **Controle (V3 natural):** 5 confirmações só na versão com bug; 1 nas duas (ir_real_03, falso alarme
  já conhecido); nenhuma só na corrigida.
- **Mutantes (V3):** 13 gerados, 0 contados. Os perto de linhas inalcançáveis não podem ser pegos, e
  nos outros a busca do CPython (4 entradas) não reproduz o que o ESBMC acha. Inconclusivo: é a
  Tarefa 1 do plano do orquestrador (busca aleatória no CPython).

### Variantes do prompt na amostra de 50 (`fase-9/comparacao-variantes.json`)

- **Comando:** `scripts/run_detection_variants.sh 2026-10-06-amostra dataset/bugs_reais/amostra_deteccao.json <variante>` (Claude Sonnet via `claude_cli`, cerca de 15 min por rodada); avaliação por `scripts/v2_union_detection.py --sample`, regra "causa ou quebra".
- A amostra: 30 resultado errado, 11 exceção local, 4 modeláveis, 4 não modeláveis, 1 incerto.

| Variante | Pasta (`artifacts/v2/`) | Função | Linha | Achados | Fora do bug |
|---|---|---|---|---|---|
| A0 base, rodada 1 | `full-2026-10-04-sonnet` (filtrada) | 34 | 15 | 60 | 44 |
| A0 base, rodada 2 | `det-2026-10-06-amostra-A0-r2` | 34 | 17 | 64 | 46 |
| A1 reportar sem contexto | `det-2026-10-06-amostra-A1` | 40 | 21 | 86 | 60 |
| A2 checklist de entradas | `det-2026-10-06-amostra-A2` | 40 | 20 | 82 | 57 |
| A3 até 5 hipóteses | `det-2026-10-06-amostra-A3` | 35 | 16 | 59 | 42 |
| A4 união das 2 bases | (as duas A0) | 36 | 19 | 76 | 55 |
| **A5 = A1 + A2** | `det-2026-10-06-amostra-A1,A2` | **44** | **24** | 101 | 72 |
| A6 qualquer comportamento errado | `det-2026-10-06-amostra-A6` | 35 | 16 | 55 | 37 |

- A base varia de 15 a 17 entre rodadas; A1 e A2 passam disso, e juntas (A5) somam: linha de ~16 para
  24 (+50%), função de 34 para 44, ao custo de mais achados fora do bug (de ~45 para 72), que a
  triagem e o ESBMC filtram.
- A3 não muda nada. A6 não acha mais, mas tem o menor ruído (37) e 7 de resultado errado contra 5 e 6
  da base: diferença pequena demais para 50 casos.
- Rodar a base duas vezes (A4) dá menos que A1 sozinho e custa o dobro.
- **Decisão:** A5 (A1 + A2) é a candidata a prompt padrão; a rodada completa com ela fica para o fim
  da etapa do harness, para medir detecção e confirmação juntas uma vez só.

## Fase 10 (06/10): orquestrador de harness e busca no CPython

Mudança no pipeline: a reexecução no CPython ganhou uma passada aleatória com semente fixa
(`concrete_replay(random_runs=, seed=)`); o braço dinâmico (`verify/dynamic.py`) roda essa busca no
programa já gerado de um caso travado; a rota (`verify/routing.py`) escolhe os braços pelo motivo do
travamento; o orquestrador (`verify/orchestrator.py`, `scripts/v2_orchestrate.py`) aplica a rota
sobre um relatório pronto. Código aff456c. `FUZZ_FOUND` é evidência dinâmica, contada à parte de
`CONFIRMED`. Especificação e plano: `docs/desenho/{specs,planos}/2026-10-06-orquestrador-harness*`.

- **Rota dos 229 resultados distintos de `full-2026-10-05-regrounded`** (sem rodar nada): limite do
  ESBMC 140 (só a busca), falta de contexto 64 (agente Claude Code, depois a busca), harness ruim 10
  (agente API, depois Claude Code, depois a busca), já com veredito 15.

| Data | Pasta (`artifacts/v2/`) | O que foi | Resultado |
|---|---|---|---|
| 06/10 | `orq-2026-10-06-dyn-20` | só a busca, nos 20 casos difíceis (4 s) | 3 `FUZZ_FOUND` na linha do bug: dz_real_02, ip_real_22, oob_real_12 |
| 06/10 | `orq-2026-10-06-dyn-20-control` | o mesmo nas versões corrigidas | 0 na linha do bug |
| 06/10 | `orq-2026-10-06-dyn-all` | só a busca, em todos os resultados | 25 `FUZZ_FOUND`, 6 na linha do bug |
| 06/10 | `orq-2026-10-06-dyn-all-control` | o mesmo nas versões corrigidas | 16 `FUZZ_FOUND`, 1 na linha do bug (ip_real_17, que quebra nas duas) |
| 06/10 | `orq-2026-10-06-full-20` | rota completa nos 20 (agente API por `claude_cli`, agente Claude Code Sonnet; cerca de 30 min) | os agentes rodaram em 5 casos e não confirmaram nenhum; resultado igual ao `dyn-20` |

- **Comando:** `scripts/v2_orchestrate.py artifacts/v2/full-2026-10-05-regrounded/v2_verify_report.json --only-file dataset/bugs_reais/conjunto_dificil.json --arms dynamic[,api_agent,claude_agent] --out ...`; controle com `artifacts/v2/control-fixed-2026-10-06/report_0of1.json --verification-sources dataset/bugs_reais/arquivo_corrigido`.
- **Busca, comparando versão com bug e corrigida por hipótese:** 5 achados na linha do bug só na
  versão com bug (dz_real_02, ip_real_14, ip_real_22, oob_real_05, oob_real_12). Em dz_real_02 e
  oob_real_12 a versão corrigida roda e não quebra ali (evidência mais forte); nas outras 3 a versão
  corrigida não roda no CPython. ip_real_14 já era confirmado pelo agente; os outros 4 nenhum harness
  tinha alcançado. 15 achados fora da linha do bug aparecem nas duas versões: vêm dos stubs ou de
  outra quebra, não do bug.
- **Agentes nos 5 casos que a rota manda para eles:** ESBMC estourou o tempo (ansible_16), recusou
  construções (keras_33, keras_38, nm_real_04) ou o agente perdeu a expressão (dz_real_02). Nesta
  amostra o agente não acrescentou; o ganho do orquestrador veio da busca.
- **Correção da revisão (07/10):** os 6 achados na linha do bug vêm da busca exaustiva que já existia
  (5 na primeira execução); rodando de novo sem a passada aleatória, todos se repetem. A passada
  aleatória só acrescentou 2 achados fora da linha, que também aparecem nas versões corrigidas. O
  ganho veio de rodar o CPython nos casos travados, o que antes não acontecia, e não da passada nova.
  Na rodada, a passada aleatória ainda dividia o prazo com a exaustiva e quase não rodava (corrigido
  depois).
- **Correção da rota (07/10):** dos 140 casos que a rota mandava só para a busca, 62 eram recusa do
  ESBMC; 51 eram o harness por código desistindo (função aninhada, `*args`, decorador, stub sem tipo)
  e 17 falhas de aterramento, que um agente escrevendo o harness pode contornar. A rota passou a
  mandar esses 68 ao agente; harness já julgado ruim deixou de ir à busca. Rota nova nos 229:
  limite do ESBMC 72, falta de contexto 64, harness por código 51, aterramento 17, já com veredito 15,
  harness ruim 10.
- **`timeout900-2026-10-07`** (07/10): as 5 hipóteses `ESBMC_TIMEOUT` de novo com 900 s
  (`scripts/v2_replay_specs.py ... --timeout 900 --only <5 ids> --shard i/5`, `ulimit -v 4500000`).
  ip_real_22, oob_real_12 e oob_real_06 passaram a esgotar a memória; oob_real_03 na linha do bug deu
  OTHER_FAILURE (CPython quebra na linha 33, fora da hipótese); a outra hipótese de oob_real_03 deu
  CONFIRMED fora da linha do bug (a mesma quebra aparece na versão corrigida). Métrica principal
  inalterada (7): o limite é o tamanho da fórmula (strings livres em conjuntos), não o tempo.
- **Entrada fixada (`verify/pinned.py`, 08/10):** o ESBMC verifica só o caminho da entrada que a
  busca no CPython achou. Nos 20 casos difíceis (`orq-2026-10-08-pinned-20` com 180 s e
  `orq-2026-10-08-pinned-20-t600` com 600 s por solver): ip_real_22 e oob_real_12 estouram o tempo
  mesmo com a entrada fixada (o CPython reproduz a quebra com ela); oob_real_03 não tem entrada que
  quebre na linha do bug. Métrica principal inalterada (7). No ip_real_22 a causa foi isolada: um
  `for` sobre lista global com `in` aplicado a `None` não termina no ESBMC-Python, enquanto a mesma
  verificação sem o laço termina em 2 s (reprodutor 18 em `docs/projeto/possiveis_problemas`).
- **Achado do CPython só conta contra o controle:** `--control` no `v2_orchestrate.py` conta os achados
  na linha do bug que a versão corrigida não repete.

- **Auditoria do preparo do harness (08/10, base `72a1989`):** varredura das 229 hipóteses distintas e
  sondas locais no ESBMC 8.5.0, sem API. Métrica principal permanece 7. SMT durante execução
  simbólica terminou o reprodutor 18 em 10,26 s; padrão não terminou em 35 s. O ganho não se repetiu
  no `ip_real_22` completo nesse prazo. Literais diretos nos dois candidatos e recorte por escopo
  não demonstraram novas confirmações. Comandos, resultados e caminho de melhorias em
  [harness-audit-2026-10-08](fase-10/harness-audit-2026-10-08/README.md).

## Auditoria dos 7 confirmados e regressão do harness (09/10)

Motivo: uma segunda opinião apontou que o `CONFIRMED` do pipeline une uma violação do ESBMC de um
tipo de exceção (propriedade global, linha 0) com uma reexecução no CPython que levanta esse tipo na
linha do bug, possivelmente com outra entrada; o ESBMC 8.5.0 não imprime os valores do contraexemplo
nesses programas (e `--no-slice` derruba o ESBMC), então a entrada exata não pode ser reconstruída.

- **Localização formal** (`scripts/v2_audit_confirmed.py`, `fase-10/audit-2026-10-09`): numa cópia do
  programa verificado, a instrução da hipótese fica dentro de
  `try/except <Exceção>: __ESBMC_assert(False, "AUDIT_TARGET")`; uma falha de `AUDIT_TARGET` prova que
  a exceção nasce naquela instrução. Testado antes num par com bug e seguro.

| Bug | Nível | Exceção | Linha provada pelo ESBMC | Stub ou modelo na linha | Comportamento possível na biblioteca real |
|---|---|---|---|---|---|
| av_real_01 | 1 | AssertionError | sim (o `assert` da linha 14 falha) | nenhum | sim |
| oob_real_01 | 1 | IndexError | sim | `re.findall` vira lista qualquer | sim: `re.findall` devolve `[]` quando nada casa |
| oob_real_02 | 1 | IndexError | sim | nenhum | sim |
| bip_pandas_33 | agente | ValueError | sim | `Arr.min` do agente | sim: `min()` de array vazio do NumPy levanta o mesmo `ValueError` |
| ip_real_14 | agente | ZeroDivisionError | sim | `np.ceil` do agente; objeto montado sem o `__init__` real | provável: depende de `batch_size * stride` poder ser 0 no construtor real |
| nm_real_14 | agente | TypeError | sim | `to_bytes` do agente | sim: o `to_bytes` do Scrapy levanta `TypeError` com `None` |
| bip_luigi_21 | agente | AttributeError | **não**: o ESBMC acusa ponteiro nulo dentro do modelo de `list.insert`, e há duas chamadas `insert` no caminho | nenhum | sim |

  **Critério estrito: 6 de 7** com a linha provada pelo ESBMC; bip_luigi_21 fica como evidência mais
  fraca (ESBMC e CPython concordam no caminho, sem prova de qual `insert`). ip_real_14 tem a ressalva do
  construtor.
- **Regressão** (`fase-10/regress-2026-10-09`): as 23 hipóteses com veredito do ESBMC de
  `full-2026-10-05-regrounded`, reverificadas com o código atual e as mesmas especificações: 23 de 23
  com o mesmo veredito. As mudanças das fases 9 e 10 não alteraram o nível 1.

- **Experimento A, perfil do solver** (`scripts/v2_solver_profiles.py`, `fase-10/solver-profiles-2026-10-09`,
  09/10): os 14 programas de `full-2026-10-05-regrounded` que o ESBMC aceitou mas não terminaram
  (`ESBMC_TIMEOUT` e `ESBMC_ERROR`), com o perfil atual e com `--z3 --smt-during-symex --smt-symex-guard`,
  `--unwind 5 --multi-property`, 300 s. Nenhum passou a ter veredito. Nos 5 de tempo esgotado, o perfil
  novo estoura de novo em 2 (ip_real_22, oob_real_06) e o Z3 para com erro interno em 3 (`Sorts
  struct_type_pointer_struct and (_ BitVec 64) are incompatible`); nos 9 inconclusivos, os dois perfis
  saem sem veredito em segundos, e o Z3 dá `rm and fp sorts expected` em bip_keras_25 e bip_tornado_5.
  A pista do reprodutor 18 (10 s com esse perfil) não se repete nos casos reais.

## Fase 11 (12/10): técnicas de prompt sobre o A5 e ESBMC master

### Variantes A7 a A11 na amostra de 50

Mudança no pipeline (sem commit até a data): variantes novas em `llm/prompt_variants.py`, schema por
variante (`llm/schema.py`, `v2_findings_schema`), opção `--context-sources` (A11 lê o contexto do arquivo
completo da versão com bug).

- **Comando:** `scripts/run_detection_variants.sh 2026-10-12-amostra dataset/bugs_reais/amostra_deteccao.json A1,A2,A9 A1,A2,A7 A1,A2,A11 A1,A2,A8 A1,A2,A10` (Claude Sonnet via `claude_cli`); avaliação por `scripts/v2_union_detection.py --sample`, regra "causa ou quebra".

| Variante | Pasta (`artifacts/v2/`) | Função | Linha | Fora do bug |
|---|---|---|---|---|
| A5 (base, fase 9) | `det-2026-10-06-amostra-A1,A2` | 44 | 24 | 72 |
| A5 + A7 raciocínio antes do JSON | `det-2026-10-12-amostra-A1,A2,A7` | 42 | 22 | 80 |
| A5 + A8 três exemplos sintéticos | `det-2026-10-12-amostra-A1,A2,A8` | 44 | 22 | 73 |
| A5 + A9 causa e local da quebra | `det-2026-10-12-amostra-A1,A2,A9` | 45 | 25 | 121 |
| A5 + A10 docstring mantida | `det-2026-10-12-amostra-A1,A2,A10` | 46 | 25 | 89 |
| A5 + A11 contexto do arquivo | `det-2026-10-12-amostra-A1,A2,A11` | 43 | 24 | 82 |

- Nenhuma passa da variação da base entre rodadas (cerca de 2). A9 quase dobra o ruído porque cada
  achado com local da quebra vira dois.
- **Decisão (proposta):** A5 continua o prompt final. A detecção com o Sonnet está no teto das técnicas de
  prompt testadas; o gargalo segue na verificação.

### Reprodutores do ESBMC-Python no master (333d07cc8a)

- **Comando:** `docs/projeto/possiveis_problemas/rodar.sh ~/esbmc-master/build/src/esbmc/esbmc` (build com Z3).
- 14 de 18 dão o resultado esperado (01 a 11, 13, 17 aceito; 12 parcial). Continuam: 14 (`async`),
  15 (#8257), 16 (`*xs` com tamanho desconhecido) e 18 (`in` em `Optional[str]` com None dá NULL pointer
  em `strstr`).

### Reverificação da rodada completa com o master

- **Comando:** `scripts/v2_replay_specs.py artifacts/v2/full-2026-10-05-regrounded/v2_verify_report.json --esbmc ~/esbmc-master/build/src/esbmc/esbmc --timeout 180 --out artifacts/v2/esbmc-master-2026-10-12 --shard i/4`.
- 232 hipóteses: CONFIRMED 6 → 1, UNSUPPORTED 115 → 145, ESBMC_TIMEOUT 5 → 9.
- Causas: (1) o master gera checagens de memória nos modelos em C (oob_real_02: 535 propriedades contra 4 no
  8.5.0; 277 s); (2) desde o #7902 uma função `-> bytes` só é aceita se devolver `bytes([...])` ou
  `nondet_bytes(n)`, e os stubs devolviam `b"ab"`/`b""` (10 recusas). Até `return b"ab"` é recusado:
  regressão (reprodutor 23 em `docs/projeto/possiveis_problemas`).
- Flags: `--no-pointer-check --no-align-check` acha o `IndexError` do oob_real_02 em 14 s.
  `--no-bounds-check` não serve: troca o `IndexError` do Python por `out-of-bounds read in list`. (Uma
  versão anterior desta nota dizia que as três flags juntas achavam o `IndexError` em 109 s; a leitura
  estava errada, o `IndexError` era do log sem flags.) A rodada `artifacts/v2/esbmc-master-flags-2026-10-12`
  usou as três flags e não vale.
- Correção no harness: stub `-> bytes` devolve `nondet_bytes(2)` (`verify/render.py`); `--esbmc` do
  script aceita flags.

### Reverificação com as flags certas

- **Pasta:** `artifacts/v2/esbmc-master-flags2-2026-10-12`. **Comando:** o de cima com
  `--esbmc "~/esbmc-master/build/src/esbmc/esbmc --no-pointer-check --no-align-check"`.
- 8.5.0 → master: CONFIRMED 6 → 7 (oob_real_03 novo, fora da linha do bug), ESBMC_TIMEOUT 5 → 1,
  UNSUPPORTED 115 → 142. Nenhuma confirmação do 8.5.0 se perdeu, então juntar as duas versões
  (portfólio) não acrescenta nada. **Métrica principal: 7, sem mudança.**
- Os UNSUPPORTED a mais são casos que antes falhavam por outro motivo (18 eram dependência ausente,
  7 erro do ESBMC) e agora param numa recusa do frontend. Nenhum era confirmado.
- Os bugs de origem dos reprodutores das issues #8247 a #8258 não mudaram: cada um para numa barreira
  anterior que não estava no reprodutor (tabela "Casos do dataset afetados" em
  `docs/projeto/possiveis_problemas/README.md`).

### ip_real_22 e oob_real_12 com mais desenrolamento

- Os dois davam ESBMC_MISSED por `unwinding assertion` com a reexecução reproduzindo o bug. Rodados
  com `--unwind 10`, `--unwind 25` e `--incremental-bmc --max-k-step 40`, 600 s cada.
- ip_real_22: com 10, falha em 1 s no laço do `__python_str_lower` (`string.c` linha 511), antes da
  linha do bug; com 25 e com o incremental, estoura 600 s. oob_real_12: com 10, falha em 5 s nos laços
  de `strlen`, `__memcpy_impl` e no laço 20 do programa; com 25 e com o incremental, estoura 600 s.
- Nenhum chega à linha do bug. Métrica continua 7. O custo está nos laços de string dos modelos em C.

### Harness: receptor construído com argumentos

- vm_real_02: o `Schema.validate` chama `Schema(type(s), error=e)`, e o harness trocava o `__init__`
  real por um sem parâmetros, então o próprio programa ficava inválido (`__init__() takes 1 positional
  argument but 2 were given`). Correção (`verify/grounding.py`, `verify/render.py`): quando o módulo
  constrói a classe com argumentos, o `__init__` real fica e o estado não determinístico vai para uma
  subclasse `_Receiver` (transformação `receiver_subclass`). Teste em `tests/test_verify_review_fixes.py`.
- Rodada: `artifacts/v2/esbmc-master-subclass-2026-10-12` (`--only` nas 3 hipóteses do vm_real_02).
  Continua UNSUPPORTED, agora pelo ESBMC (`Variable args not found`). Em sequência vêm `**kw`,
  `self.__class__.__name__` e tipo como valor: reprodutores 19 a 22.
- Testes: 551 passaram (`tests/test_verify_*.py`, `tests/test_prompt_variants.py`, `tests/test_v2_*.py`).

## Fase 12 (13/10): contornos no harness sugeridos pela segunda opinião

Prompt em `docs/historico/segunda_opiniao_2026-10-12.md`, respondido pelo Codex (gpt-6-astra): 11 ideias,
estimativa de 2 a 5 bugs a mais. Regra nova: reescrever a função vale se preservar o comportamento,
porque a confirmação continua exigindo que o código original quebre no CPython na linha do bug.

Mudanças (lote 1), todas com teste que falha sem a mudança:

- Tuplas: entrada ou retorno desempacotado em N nomes com tipo escalar vira `tuple[T, ..., T]`
  (`spec.shape_unpacked`). Bug achado no caminho: o programa de sondagem antes da LLM usava `int` em
  tudo e recusava esses casos sem chamar a LLM (9 hipóteses); corrigido em `loop._placeholder_spec`.
- Membros de objetos: o que os auxiliares usam numa entrada repassada entra no objeto gerado
  (`grounding._forwarding_chain`).
- Anotação de tipo nos parâmetros da função alvo e dos auxiliares que recebem as entradas, escrita no
  lugar sem mudar linhas (`render._annotate_inputs`). Anotação não executa no CPython; a auditoria de
  preservação compara só o corpo.
- Replay: `random` entra nos módulos permitidos (`verify/sandbox.py`).
- Ideia 11 (exceções antes dos modelos em C) testada no ip_real_22 e descartada: com `stderr = None`
  fixado e `--unwindset 2:50`, ainda estoura 500 s.

Rodadas (ESBMC master 333d07cc8a, `--no-pointer-check --no-align-check`, sem LLM):

- `artifacts/v2/esbmc-master-lote1full-2026-10-12` (232 hipóteses): UNSUPPORTED 141 → 130,
  CONFIRMED 7 → 7 (nenhuma perdida), UNVALIDATED 3 → 7, SPEC_FAILED 3 → 7 (membros novos pedem tipo da
  LLM), ESBMC_TIMEOUT 1 → 3 (os dois luigi, que antes paravam na recusa).
- `artifacts/v2/esbmc-master-dz03-2026-10-13` (com `random` liberado): dz_real_03 CONFIRMED em 2
  hipóteses (`bb4c66bf`, `97f127f1`): `ZeroDivisionError` na linha do gabarito, tipos preenchidos 0,
  função preservada. Antes: `symbolic_type_excp`; destravou pela anotação de tipos.
- Controle `artifacts/v2/esbmc-master-dz03-control-2026-10-13` (versão corrigida): sem
  `ZeroDivisionError` (`97f127f1` dá `IndexError` e `CroniterBadCronError`; `bb4c66bf` não acha a
  expressão, que mudou na correção).
- **Métrica principal: 7 → 8** (dz_real_03).

## Fase 13 (13 e 14/10): regras do harness a partir dos bugs na linha do gabarito

**Critério novo de prioridade:** contar bugs com hipótese na linha do gabarito e que quebram
(`at_bug_line` e `should_reach_esbmc`), não hipóteses destravadas. São 45 hipóteses em 33 bugs ainda
não confirmados (lista em `scratchpad/alvos.tsv` da sessão). As ideias 1 e 2 do Codex (`*args`,
função em variável) quase não tocam nesses bugs: os 9 `opfunc` do youtube_dl_4 apontam para outra linha.

**Exploração por agentes (sem editar o repositório):** 5 agentes, um por grupo de barreira, editaram
cópias dos programas gerados até o ESBMC achar a violação na linha do bug, anotando a regra geral de
cada edição. Resultado com edições à mão: A (atributos) 6/7, B (nomes e imports) 6/8, C (erros de tipo do
ESBMC) 7/8, D (laços e falsos negativos) 5/6, E (variados) 4/5. Também acharam cerca de 20 limitações
novas do ESBMC master (atributo e `in` em None não checados, método de usuário chamado `remove`, `get`,
`copy` ou `append` despachado como método de lista ou dict, `isinstance` que não distingue classes
vazias, entre outras); falta passar para `docs/projeto/possiveis_problemas`.

**Regras implementadas (todas com teste):**

- `oracle.py`: `NameError: name 'x' is not defined` de nome importado de modelo parcial da stdlib
  (`datetime` sem `timedelta`) vira membro recusado, com stub.
- `compat.py` `cut_after_suspect` (só cópia do ESBMC): o que vem depois da instrução de topo que contém o
  suspeito é apagado; função sem retorno anotado termina ali, com retorno anotado ganha
  `_esbmc_end_path()` (um `__ESBMC_assume(False)` no fim dobrava o tempo de um laço no 8.5). Não vale
  para função recursiva nem gerador.
- `compat.py` `remove_unused`: funções, classes e métodos que nada nomeia saem (na cópia do ESBMC também
  `__repr__`/`__str__`); roda também no grounding antes de planejar stubs, para que decoradores de
  métodos inalcançados (`Substitution(...)`) não peçam stub.
- `compat.py` `none_guards`: na instrução suspeita, antes do que ela avalia sempre, levanta o que o
  CPython levanta quando o valor é None (AttributeError para atributo; TypeError para `in`, índice,
  `len`/`int`/`float`, ordenação e aritmética). Mesma linha (`guarda; instrução` ou `if guarda and
  bool(teste):`), sem guarda em entrada tipada como não-None nem no receptor do método.
- `replay.py`/`replay_worker.py`: strings constantes curtas da função alvo entram no domínio de `str`
  da reexecução.
- Cadeias de atributos (`self.a.b.c()`): donos aninhados em `object_members`, elo intermediário sem tipo
  vira `object`, uma classe por nível (internas primeiro), só para cadeias que saem de entrada `object`.
- Atributo do receptor que só é chamado (`self.write(x)`) vira método stub no shell.

Rodadas (ESBMC master 333d07cc8a, `--no-pointer-check --no-align-check`, sem LLM, specs gravadas de
`full-2026-10-05-regrounded`):

- `artifacts/v2/esbmc-master-lote2-alvos-2026-10-14` (45 hipóteses na linha, só as 4 primeiras regras):
  CONFIRMED novos em oob_real_03 (`57916072238c`, IndexError no segundo `pop`, destravado pelas strings
  constantes: a reexecução nunca sorteava `'-u'`) e oob_real_05 (`6178dac8e931`, IndexError em
  `src_txt[-1]`, destravado pelo corte). Tipos preenchidos 0 nos dois.
- Controle `artifacts/v2/esbmc-master-lote2-control-2026-10-14` (versão corrigida): oob_real_03 dá
  OTHER_FAILURE (IndexError na linha 49, `stderr.split('\n')[-3]`; o `pop` da linha do bug fica em
  `try/except IndexError`); oob_real_05 GROUNDING_FAILED (a correção troca `src_txt[-1]` por
  `src_txt[-1:]`).
- **Métrica principal: 8 → 10** (oob_real_03, oob_real_05).
- `artifacts/v2/esbmc-master-lote2full-2026-10-14` (232 hipóteses, todas as regras), contra
  `esbmc-master-lote1full-2026-10-12`: UNSUPPORTED 130 → 120, MISSING_DEPENDENCY 40 → 36, CONFIRMED 7 → 15
  hipóteses, NOT_CONFIRMED 9 → 13, nenhuma confirmação anterior perdida. Na linha do gabarito, novos:
  tm_real_10 (`6e9d7c84fc8b`, AttributeError em `metrics.configure_http_handler(self)`: o retorno em
  bytes de `generate_latest()` não tem o método; destravado pelas cadeias de atributos) e ip_real_22
  (`91509f265939`, AttributeError com `command.stderr` None). 5 PIPELINE_ERROR por um `pass` escrito
  dentro de classe já removida pela poda (corrigido, com teste); refeitas em
  `esbmc-master-lote2-pe-2026-10-14`: bip_luigi_18 e 19 passam a UNVALIDATED (o ESBMC acha violação),
  dz_real_03 `330ff664aa17` CONFIRMED (IndexError, outra hipótese do mesmo bug).
- Controle `artifacts/v2/esbmc-master-lote2full-control-2026-10-14`: tm_real_10 GROUNDING_FAILED (a
  correção chama o método no coletor, a expressão some). ip_real_22 **não conta**: o bug do gabarito é
  resultado errado (falta tratar `sudo`), e a quebra achada é outra (stderr None) na mesma linha.
- **Métrica principal: 10 → 11** (tm_real_10).
- Lote 3 (mesmo dia): guarda de divisão por zero (retirada depois: o master já checa `/` em float,
  conferido no reprodutor descartado 21 de `possiveis_problemas`), corte também nos blocos internos (dentro de laço fica só a primeira passada,
  subaproximação) e contêiner aninhado com 1 item (2 por nível estourava o tempo com 3 níveis).
  `artifacts/v2/esbmc-master-lote3full-2026-10-14` (232): CONFIRMED 15 → 17 hipóteses (nm_real_06
  ValueError e dz_real_03 IndexError, ambas fora da linha do gabarito), PIPELINE_ERROR 5 → 0, nenhuma
  perdida. dz_real_02 passa a converter e estoura o tempo. Métrica inalterada (11).
- **Lote 4 (14/10), objetivo: mais hipóteses chegando ao ESBMC.** Na lote3full só 49 das 232 tinham
  veredito do ESBMC; 118 paravam em UNSUPPORTED (76 por erro de conversão do ESBMC, 42 por recusa do
  harness), em uns 30 padrões. Regras genéricas novas, todas com teste:
  - `grounding.py` `_hoist_nested`: alvo definido dentro de outra função é copiado para o fim do módulo;
    os nomes que ele pega da função de fora (via `symtable`) viram parâmetros só-palavra-chave, o corpo
    fica igual. Fica de fora quem usa `nonlocal` ou classe que pega nomes de fora. 8 das 10 hipóteses
    aninhadas passam a ser montadas.
  - `slicing.py` `_drop_external_decorators`: decorador de biblioteca stubada vira linha em branco
    (`Substitution`, `Appender`, `cache_readonly`, `contextmanager`).
  - `slicing.py` `_name_spread_arguments`: `lib.f(*a, **k)` vira `lib.f(_star0=a, _kw0=k)`; o stub ignora
    os argumentos e os valores continuam avaliados.
  - `grounding.py` `_inline_inherited`: membro herdado de classe base do mesmo arquivo é copiado para o
    fim da classe do receptor (3 dos 4 casos de herança).
  - `slicing.py` `_flatten_result_members`: `np.finfo(x).tiny` vira o stub `np.finfo__tiny(x)`.
  - `compat.py` `rename_builtin_named_methods` (só cópia do ESBMC): método do usuário com nome de
    método de lista, dict ou str (`get`, `pop`, `copy`, `append`, ...) vira `esbmc_<nome>`, com as
    referências por `Classe.m`, `self.m` e o receptor do driver. Sondado no master: `get`, `pop`, `copy`,
    `update` e `clear` dão `Dictionary variable not found`; `append`, `insert`, `sort`, `split` e
    `replace` são tratados como os da lista ou str.
  - `compat.py` `remove_unused`: na cópia do ESBMC, valor calculado no corpo da classe
    (`_re = re.compile(...)`) que nada lê também sai (`Cannot infer type for class attribute`).
  - `artifacts/v2/esbmc-master-lote4full-2026-10-14` mediu só as 3 primeiras (as outras entraram com a
    rodada já em curso): chegam ao ESBMC 49 → 50, UNSUPPORTED 118 → 108, CONFIRMED 17 → 12. As 5
    confirmações perdidas viraram ESBMC_TIMEOUT (dz_real_03 x3, bip_thefuck_11, oob_real_03) com a
    máquina carregada por testes e sondas em paralelo; refeita sem carga em
    `esbmc-master-lote5full-2026-10-14` (abaixo). As aninhadas destravadas param agora em nome que falta
    (`Object "m" not found`, `Function "convert" not found`).
  - `artifacts/v2/esbmc-master-lote5full-2026-10-14` (as 8 regras, sem outra carga na máquina): chegam ao
    ESBMC 49 → 54, UNSUPPORTED 118 → 105, MISSING_DEPENDENCY 36 → 44 (aninhadas que agora param em nome
    que falta). CONFIRMED novos: bip_matplotlib_16, bip_matplotlib_17 e io_real_01 (ZeroDivisionError
    em `1e6 / tiny`, destravado pelo `np.finfo__tiny`), os três **fora** da linha do gabarito.
    Perdas aparentes: av_real_01 virou UNVALIDATED por bug da regra de renomeio (o `def get` da classe
    de objeto virou `esbmc_get`, mas não a chamada `params.get(...)` em variável anotada com a classe;
    a remoção de não usados apagou o método). Corrigido, com teste. E 4 timeouts (oob_real_02,
    oob_real_03, dz_real_03, bip_thefuck_11) com programas idênticos aos da lote3 (só saiu a função
    auxiliar de divisão por zero, não usada).
  - Recheck num processo só (`esbmc-master-lote5-recheck-2026-10-14`): av_real_01 e oob_real_02
    CONFIRMED, dz_real_03 1 de 3 hipóteses CONFIRMED (as outras 2 estouram), bip_thefuck_11 estoura.
    Esses casos ficam perto dos 180 s e oscilam entre rodadas; nenhuma perda por regra. **Métrica: 11.**
- **Agente LLM pela API do Claude (15/10).** `verify/llm_client.py` ganhou o backend `anthropic`
  (Messages API, sem `thinking` explícito; resposta cortada em `max_tokens` vira erro), e
  `v2_orchestrate.py` a opção `--api-agent-everywhere` (todo caso sem veredito formal vai ao
  `api_agent`; a rota normal manda quase tudo ao Claude Code, que usa a assinatura). O agente grava os
  tokens de cada chamada em `llm_usage.jsonl`. Alvo: 39 hipóteses na linha do gabarito, em 37 bugs fora
  da métrica, sem veredito formal na lote5 (`agent_targets.json`).
  - Piloto `artifacts/v2/agent-anthropic-pilot-2026-10-14` (5 casos, `claude-sonnet-5-5`, ESBMC master):
    33 chamadas, **US$ 0,79** (US$ 2 / 10 por milhão de tokens). 1 veredito novo (ESBMC_MISSED), 1
    timeout, 3 ainda recusados pelo ESBMC depois das 8 rodadas. Depois disso as notas do agente
    (`verify/esbmc_python_notes.md`) ganharam as armadilhas medidas no master (nomes de método de
    lista ou dict, `**kwargs`, atributo de resultado de stub, função aninhada, valor de classe calculado).
  - Rodada `artifacts/v2/agent-anthropic-lote5-2026-10-15/part{0,1,2}` (39 hipóteses, 3 processos):
    240 chamadas, **US$ 11,96** (o dobro da estimativa). Final: UNSUPPORTED 18, AGENT_FAILED 5 (harness
    que não parseia ou sem o alvo), ESBMC_MISSED 4, CONFIRMED 3, MISSING_DEPENDENCY 2, OTHER_FAILURE 2,
    UNVALIDATED 2, ESBMC_TIMEOUT 2, NOT_CONFIRMED 1. Das 3 confirmações:
    - **oob_real_10** (`554b072a0396`, `_wrap_text_to_colwidths`): IndexError em `list_of_lists[0]` com
      a lista vazia, como no gabarito; corpo do alvo intacto. Controle à mão: o mesmo harness com o
      corpo da versão corrigida (`if len(list_of_lists): ... else: num_cols = 0`) roda sem erro no
      CPython. **Conta: métrica 11 → 12**, a primeira pela camada do agente.
    - ip_real_21 (`2629816a29ef`) **não conta**: o gabarito espera KeyError; o TypeError vem de
      `len(that)` numa classe `Other` que o agente inventou sem `__len__`.
    - bip_pandas_10 (`2f90e86be25f`) **não conta**: o bug do gabarito é resultado errado.
  - Falta automatizar o controle do agente na versão corrigida (hoje feito à mão) e barrar stubs
    inventados que causam a própria exceção (caso ip_real_21).
- **15/10, as duas checagens automatizadas** (`verify/agent_arm.py`, sem custo de API):
  - `STUB_INDUCED`: a confirmação cai quando a exceção nasce dentro de uma classe ou função que só
    existe no harness (o replay agora guarda a mensagem e a linha mais interna do traceback) ou quando a
    mensagem nomeia uma classe inventada (`object of type 'Other' has no len()`).
  - `FIXED_ALSO_FAILS` (só avaliação): o alvo é trocado pela versão de `--fixed-sources`
    (padrão `dataset/bugs_reais/arquivo_corrigido`, vazio no modo scan) e reexecutado com as mesmas
    entradas da quebra; se a função corrigida levanta a mesma exceção, a confirmação cai.
  - Re-checagem das 3 confirmações da rodada acima (harness salvo, ESBMC master, sem LLM):
    oob_real_10 continua CONFIRMED, controle `not_reproduced`; bip_pandas_10 vira STUB_INDUCED
    (`TypeError raised inside the stub ndarray.__len__`); ip_real_21 dá UNVALIDATED com as flags
    `--no-pointer-check --no-align-check`, e a regra da mensagem o barraria. Métrica segue 12.
  - Suíte rápida: 791 passed.
- **15/10, passo 3: braço `llm_input`** (`verify/llm_input.py`, rota `solver` = dynamic → llm_input →
  pinned). Quando a busca no CPython não acha a quebra, o LLM propõe a sequência de valores nondet; ela
  só vale se o replay do código original, com exatamente esses valores, quebra na expressão suspeita
  (até 3 rodadas, com o resultado do replay como retorno). O pinned usa a entrada da busca ou do LLM.
  - OpenAI sem crédito (`credit_balance_exhausted`) em 15/10: braço não rodou com LLM ainda.
  - Parte gratuita nos 11 ESBMC_TIMEOUT de `esbmc-master-lote5full-2026-10-14`
    (`artifacts/v2/llm-input-timeouts-2026-10-15/free`, `--arms dynamic,pinned --timeout 180`):
    7 FUZZ_FOUND, 6 viram CONFIRMED pelo pinned (dz_real_03 ×3, oob_real_02, oob_real_03,
    bip_thefuck_11); na linha do gabarito: dz_real_03, oob_real_02, oob_real_03, já contados.
    dz_real_02 quebra na linha do gabarito no CPython, mas o pinned estoura 180 s, e também 900 s
    (`dz02_t900`): fica como evidência dinâmica, sem prova formal.
  - Sobram para o LLM: bip_scrapy_18 e nm_real_25 (busca não achou nada), oob_real_06 e um dz_real_03
    (busca achou outra exceção).
  - Rodada com LLM via Codex CLI (OpenAI sem crédito; Codex cobra no plano, não por token):
    `artifacts/v2/llm-input-timeouts-2026-10-15/codex`, `--arms dynamic,llm_input,pinned --api-backend codex`,
    4 casos, 11 propostas. **0 quebras na linha**: 6 propostas vazias ou curtas demais, 3 rodam sem erro,
    2 levantam outra exceção (KeyError em oob_real_06, ZeroDivisionError em outra linha do dz_real_03).
    Causa no nm_real_25: o harness dá a `start_line` uma classe que sempre tem `method`, então o
    AttributeError da hipótese não existe para nenhuma entrada; o limite é o modelo do objeto, não o valor.
    **Métrica segue 12.**
  - Suíte rápida: 794 passed.

## Fase 14 (15/10): harness congelado e rodada final

- **Congelamento:** tag `harness-freeze-2026-10-15` (commit 88ad57a). Daqui em diante, nenhuma regra
  nova no harness antes de terminar a rodada final.
- **Rodada final** `artifacts/v2/final-2026-10-15` (em andamento):
  - detecção com o prompt A5 (`--v2-variants A1,A2`) e spec pelo Claude Code CLI (Sonnet 5.5, assinatura,
    sem custo de API), 277 arquivos (os 12 de contexto de patch ficam fora);
  - ESBMC master 333d07cc8a com `--no-pointer-check --no-align-check` (`esbmc.sh` na pasta), limite 180 s,
    `ulimit -v 8000000`;
  - comando: `run.sh` na pasta (comando base com as variações acima);
  - depois: orquestrador com `dynamic,llm_input,pinned` e o agente, LLM pelo Codex CLI, controle na
    versão corrigida.

- **15/10, regras depois do congelamento** (patch `docs/historico/regras_pos_congelamento_2026-10-15.patch`,
  ainda fora do master): decoradores do projeto tirados da cópia do ESBMC, `x = a if c else lambda`
  reescrito como if/else, autorreferência não conta como uso. Medição sem LLM nos specs gravados
  (`artifacts/v2/rules-after-freeze-2026-10-15/full`, 2 shards, timeout 180) contra o lote 5:
  CONFIRMED 13 → 20 e ESBMC_TIMEOUT 11 → 4, mas as viradas são timeouts do lote 5 (máquina carregada);
  nenhuma confirmação nova vem das regras. **Métrica segue 12**, nenhuma perda. ip_real_22 confirma na
  linha, mas com AttributeError (`command.stderr` None); o gabarito é resultado errado, então não conta.
  Testes das 3 regras escritos no patch (o da autorreferência falha no código antigo).
- **Rodada final retomada** com `run.sh --resume` depois de cair na detecção (183/277).
- **15/10, rodada final terminada com lacunas.** A detecção completou (277 arquivos, 541 hipóteses), mas
  o limite da assinatura do Claude acabou no meio da verificação: 209 hipóteses ficaram `PIPELINE_ERROR`
  ("claude -p saiu com código 1"). Retomada em cópia `artifacts/v2/final-2026-10-15-codex` (checkpoint
  copiado, fingerprint com `synth_backend: codex`, `run.sh --resume`): o spec dessas hipóteses passou a
  vir do Codex CLI, as demais mantêm o spec do Sonnet (**spec misto**). O limite do Codex também acabou:
  **114 hipóteses ainda `PIPELINE_ERROR`**. Nível 1: CONFIRMED 24, 93/541 com veredito do ESBMC.
- **Orquestrador sem LLM** (`--arms dynamic,pinned`, controle `--fixed-sources`, timeout 180,
  `orq_free/`): `confirmed_at_bug` 8, `fuzz_found_at_bug` 4.
  - Na linha e contando: av_real_01, dz_real_03 (já contados), **av_real_02** (novo: `assert self.stream
    is not None`, AssertionError, o tipo do gabarito) e **dz_real_02** (novo, pelo `pinned`: ZeroDivisionError
    em `float(not_parsed)/float(num_substrings)` com a entrada achada pelo dinâmico; antes dava timeout. A
    correção protege exatamente esse caso).
  - Na linha, mas sem contar: bip_scrapy_15 (gabarito UnicodeError do idna; o achado é AttributeError com
    `netloc` None), av_real_07 e ip_real_22 (gabarito resultado errado).
  - Só evidência dinâmica na linha: ip_real_14 (já contado pelo agente), ip_real_17, bip_pandas_162,
    ip_real_05 (resultado errado).
- **Métrica: 12 → 14** (união com as rodadas anteriores: + av_real_02, + dz_real_02). Os outros 10 dos 12
  vieram do agente/nível 1 de rodadas anteriores e ainda não foram refeitos aqui.
- **Pendente** (precisa de limite de LLM): refazer as 114 hipóteses (`run.sh --resume` na pasta codex),
  braços `llm_input` e `api_agent` pelo Codex.

## Fase 15 (16/10): spec com contexto dos chamadores (item 3 do plano geral), sem rodada

- **Objetivo:** item 3 do plano geral, sem rodada. O pedido de spec passa a mostrar as chamadas reais da
  função, as referências sem chamada (`partial(f, ...)`) e fatos de uso das entradas, e um tipo
  contrariado pelo uso (`int` com `.groups()`, escalar subscrito) volta ao LLM pelo laço de reparo antes
  do ESBMC. Flag nova `--spec-context {none,callers}`, padrão `callers`.
- **Commit:** (o da Fernanda, se ela commitar).
- **Comando:** `timeout 10m .venv/bin/python -m pytest -q tests --ignore=tests/test_verify_esbmc_integration.py`
  → 945 passed (921 antes do item, 24 testes novos).
- **Linha de base:** a regra "tipo contrariado pelo uso é rejeitado" fica no bloco de contexto, não em
  `input_spec_prompt.txt`, que voltou ao texto de antes do item (mesmo sha256). Com `--spec-context none`
  o prompt de sistema e o pedido são idênticos aos de antes do item 3 (teste
  `test_without_context_the_system_prompt_is_the_pre_item_3_one`).
- **Retomada:** o hash do prompt do spec não muda mais, mas o `config` do fingerprint ganhou
  `spec_context`, e a comparação é do dicionário inteiro; então `artifacts/v2/final-2026-10-15-codex`
  continua **não retomável** com este código, nem com `--spec-context none`.
- Medição adiada para o item 6 (`--spec-context none` contra `callers`).

## Fase 16 (16/10): variantes A13 e A14 (item 4 do plano geral), sem rodada

- **Objetivo:** item 4 do plano geral, sem rodada. `llm/example_pool.py` (pool do gabarito, similaridade
  Jaccard por AST, exclusão do projeto do bug), variantes A13 e A14 em `llm/prompt_variants.py`, campos
  `quoted_line` e `trigger` no esquema com A14, `--example-pool`/`--example-k` no `main.py`, impressão
  digital ampliada só para A13 e A14, `scripts/print_detection_prompt.py` e `BACKEND`/`MODEL` em
  `scripts/run_detection_variants.sh`.
- **Commit:** (o da Fernanda, se ela commitar).
- **Sem rodada:** nenhuma chamada a LLM. A comparação fica para o item 6 do PLANO_GERAL.
- **Pool real:** 227 dos 289 itens entram como exemplo; varredura dos 289 sem nenhum exemplo do mesmo
  projeto. Inspeção de `bip_pandas_84` com A1,A2,A13,A14: cerca de 3.425 tokens de entrada.
- **Comando:** `timeout 10m .venv/bin/python -m pytest -q tests --ignore=tests/test_verify_esbmc_integration.py`
  → 966 passed (945 antes do item, 21 testes novos).

## Fase 17 (16/10): gabarito com causas do patch e linhas da quebra (item 1 do plano geral), sem rodada

- **O que mudou:** depois da revisão da Fernanda na tabela `docs/historico/revisao_linha_da_quebra_2026-10-15.md`,
  `scripts/propose_crash_lines.py apply` gravou em `ground_truths.json`, `manifest.json`, `manifest_full.json`
  e `coleta_bugsinpy/labels.json`.
- **Resultado:** 289 itens alterados. Todos os 289 têm `cause_expressions` (242 `patch`, 47 `patch_revisado`).
  58 têm `crash_expressions` (`llm_patch_revisado`); nos outros aceitos a quebra é a própria linha da causa.
  Quebras em dúvida (8) e rejeitadas (5) ficaram de fora. Reaplicar não muda nada (0 itens).
- **Comando:** `PYTHONPATH=src .venv/bin/python scripts/propose_crash_lines.py apply`; testes
  `tests/test_v2_evaluator.py tests/test_propose_crash_lines.py` → 43 passed.
- **Métrica:** não medida (item 6). Continua 14 até a rodada final.

## Fase 18 (16/10): revisão dos itens 2 a 5 em bugs reais, correções do item 5 e ESBMC v8.6, sem rodada de LLM

- **Item 2 (sondas):** dz_real_03 com o spec gravado da rodada final, sem LLM: CONFIRMED com as 12 regras e
  com as 10 das sondas (sem a proteção manual de `None` na linha do bug).
- **Item 3 (spec com contexto):** nos 708 specs gravados da rodada final, a checagem de uso barraria 46
  (18 funções; ex.: `list[int]` com `.map()` no av_real_03). Efeito na confirmação só no item 6.
- **Item 5 (oráculo de valor), duas correções com teste:** a propriedade pode ler campos de entradas
  `object` (`command.script`; 87 dos 170 bugs de resultado errado analisados leem campos de parâmetro), e o
  replay testa variações das constantes de texto (`'xls'`, `'lsx'`, `'ls x'`), porque o contraexemplo do
  ESBMC não mostra o valor de `nondet_str()` (reprodutor 45; rascunho de issue em
  `docs/projeto/rascunhos_issues/rascunho_issue_nondet_str.md`). av_real_07 com propriedade escrita à mão:
  **VALUE_CONFIRMED** (entrada `'xls'`: com bug True, corrigido False).
- **Gabarito:** `dataset/harness_bugs_reais/elegiveis_0909` regenerado (o commit 1abeab7 deixou o
  subconjunto desatualizado; `test_committed_eligible_subset_matches_a_fresh_build` falhava).
- **ESBMC v8.6** (release de 15/10) em `~/esbmc-releases/v8.6`, `esbmc.sh` com `--no-pointer-check
  --no-align-check`; escolhido para o item 6. Sondas: desliga as mesmas 2 regras do master 333d07cc8a.
- **Comando:** `timeout 10m .venv/bin/python -m pytest -q` → 1087 passed.
- **Métrica:** não medida (item 6). Continua 14.

## Fase 19 (16/10): texto do contraexemplo pelo pytest do ESBMC e ESBMC v8.6 como padrão, sem rodada de LLM

- **Texto escondido (5b):** quando o ESBMC acha a violação, o replay não reproduz e a entrada tem
  `nondet_str()`, o pipeline roda o ESBMC de novo com `--generate-pytest-testcase --pytest-values-only`
  (parando na primeira violação, sem unwinding assertions) e dá os textos do `witness` ao replay como
  sementes (`verify/string_witness.py`). Na v8.6: `s != 'ab'` dá `"ab"`; o harness do av_real_07 dá
  `"llls"` em 1,7 s. Substitui o contorno de copiar cada letra para um `int` com `--no-slice`.
- **ESBMC padrão:** `DEFAULT_ESBMC` (`verification/esbmc_runner.py`) = `~/esbmc-releases/v8.6/esbmc.sh`
  (v8.6 com `--no-pointer-check --no-align-check`), sobrescrito por `LLM_ESBMC`; substitui
  `/usr/local/bin/esbmc` (8.5) no `main.py`, no agente e nos scripts. No programa do laço protegido, a 8.5
  levava 175 s e dava falso positivo; a 8.6 sem as flags estoura 300 s, com as flags termina em 24 s com
  `VERIFICATION SUCCESSFUL`.
- **Comando:** `timeout 9m .venv/bin/python -m pytest -q tests/test_verify_esbmc_integration.py` → 25 passed
  em 2 min 55 s (antes passava de 10 min com a 8.5).
- **Métrica:** não medida. Continua 14.

## Fase 20 (16 e 17/10): passos 1 a 3 do item 6, sem rodada de LLM

- **Passo 1, auditoria** (`docs/historico/auditoria_semana1_2026-10-16.md`): funil por bug da rodada final
  (`scripts/v2_funnel.py`, `artifacts/v2/funil-2026-10-16/`). Nos 111 bugs de exceção: 38 com a hipótese fora
  da linha, 31 nunca verificados por falta de limite do LLM, 26 recusados pelo ESBMC, 5 confirmados. Controle
  com a versão corrigida (`scripts/v2_audit_control.py`, regra: cai só se a corrigida levanta a mesma
  exceção): nenhuma confirmação da métrica cai; fora da linha, 10 de 17 quebram igual na corrigida.
  ESBMC v8.6 sozinho: **ip_real_17** passa a CONFIRMED na linha (controle: "correção muda o comportamento").
- **Passo 2, piloto manual** (`docs/historico/piloto_semana2_2026-10-16.md`, `artifacts/v2/piloto-manual/`):
  19 bugs travados, 4 agentes. 13 chegam à exceção na linha do bug com o CPython confirmando no original
  (12 com o controle), 84 obstáculos (4,4 por bug), 17 falsos vereditos do ESBMC v8.6 com reprodutor.
- **Passo 3, recorte e harness** (spec `docs/desenho/specs/2026-10-17-recorte-e-harness-design.md`): R1
  guardas mortas (`verify/dead_guards.py`), R2 métodos especiais sem gatilho, R3 sem chamada órfã, R4
  atributos de classe sem uso, R5 anotação `None`, R6 anotações em texto, R7 `compat_chr` (wrapper tipado) e
  `compat_str` (`str`).
- **Medição do passo 3** (35 hipóteses na linha, 29 bugs, specs gravados, v8.6; base = commit a1fccb4 numa
  cópia): veredito do ESBMC 7 → 8 (ip_real_16), 4 bugs avançam um obstáculo (bip_keras_33, bip_pandas_133,
  ip_real_14, ip_real_07), confirmações 1 → 1, nenhuma perda. Saída em `artifacts/v2/semana3-base/` e
  `artifacts/v2/semana3-novo/`. A primeira versão da R7 (`compat_chr = chr`) fazia o ip_real_07 regredir
  ("Variable chr not found") e foi trocada.
- **Revisão independente** do código do passo 3: 3 críticos e 9 importantes (R1 gerava código inválido com
  decorador ou acento e confundia uma variável local `TYPE_CHECKING` com a constante; R2/R3 podiam tirar um
  `__getstate__` chamado por um `__eq__` mantido; R4 tirava campos de `@dataclass` e membros de `Enum`; R7
  trocava parâmetros chamados `compat_str` e gerava código inválido em import de uma linha só). Todos
  corrigidos, cada um com teste que falhava antes; a medição não muda (7 → 8).
- **Comando dos testes:** suíte em duas partes, 1109 + 25 passed.
- **Métrica:** 14, mais ip_real_17 como candidato (15) a confirmar na rodada final.

## Fase 21 (17/10): comparação de prompts na amostra de 50 (passo 4.1 do item 6)

- **Comando:** `BACKEND=claude_cli MODEL=claude-sonnet-5-5 scripts/run_detection_variants.sh 2026-10-17-amostra
  dataset/bugs_reais/amostra_deteccao.json A1,A2 A1,A2,A9 A1,A2,A13 A1,A2,A14`, cerca de 16 min por variante.
- **Avaliação:** bugs da amostra com pelo menos um achado na linha do bug (`v2_evaluator.at_bug_line`,
  gabarito novo com causa e quebra).

| Variante | Pasta (`artifacts/v2/`) | Bugs na linha (50) | Exceção (20) | Achados | Fora da linha |
|---|---|---|---|---|---|
| **A5 = A1 + A2** | `det-2026-10-17-amostra-A1,A2` | **24** | **16** | 97 | 68 |
| A5 + A9 causa e quebra separadas | `det-2026-10-17-amostra-A1,A2,A9` | 22 | 15 | 163 | 124 |
| A5 + A13 exemplos parecidos | `det-2026-10-17-amostra-A1,A2,A13` | 19 | 14 | 85 | 61 |
| A5 + A14 linha citada | `det-2026-10-17-amostra-A1,A2,A14` | 15 | 12 | 71 | 53 |

- A13 e A14 reduzem o ruído, mas perdem 5 e 9 bugs, acima da variação entre rodadas iguais (cerca de 2,
  Fase 9). A9 quase dobra os achados fora da linha sem achar mais.
- **Decisão:** a rodada final usa A5, mais A15 para os bugs de resultado errado.

## Fase 22 (17 a 19/10): rodada final do item 6 (passos 4.2 e 4.3)

- **Pasta:** `artifacts/v2/final-2026-10-17/` (`run.sh`, `run.log`, `status.log`, `v2_verify_report.json`,
  `funil/`, `controle/`). Código do commit 7a3ab0e (os commits seguintes só mexem em docs e na disciplina).
- **Comando:** `run.sh`, que repete `src/main.py --mode hybrid --v2-stage end-to-end --v2-variants A1,A2,A15
  --backend claude_cli --model claude-sonnet-5-5 --synth-backend claude_cli --synth-model claude-sonnet-5-5
  --fixed-sources dataset/bugs_reais/arquivo_corrigido --esbmc-command ~/esbmc-releases/v8.6/esbmc.sh
  --bound 5 --timeout 180 --resume` até não sobrar `PIPELINE_ERROR`, com 30 min entre tentativas.
- **Andamento:** detecção em 277 arquivos (101 funções caíram no limite da assinatura e foram refeitas), 742
  hipóteses. Quatro tentativas de verify bastaram (a última em 19/10, 16:19); o limite da assinatura, o
  notebook suspenso e quedas do Wi-Fi (timeouts do `claude -p`) explicam os dois dias. Defeito no `run.sh`:
  a parada procurava o texto `"PIPELINE_ERROR"`, que o resumo do relatório sempre traz com valor 0, e o laço
  seguiu à toa até ser parado à mão; a condição agora é `"status": "PIPELINE_ERROR"`.
- **Vereditos (742):** UNSUPPORTED 288, GROUNDING_FAILED 116, MISSING_DEPENDENCY 108, NOT_CONFIRMED 47,
  UNVALIDATED 43, CONFIRMED 40, SPEC_FAILED 37, OTHER_FAILURE 26, ESBMC_ERROR 13, ESBMC_MISSED 10,
  VALUE_VIOLATION 5, ESBMC_TIMEOUT 5, PROPERTY_REJECTED 3, VALUE_CONFIRMED 1, PIPELINE_ERROR 0. Veredito do
  ESBMC em 170 de 701.
- **Funil por bug** (`scripts/v2_funnel.py`, 289 bugs): confirmado 13, ESBMC rodou sem confirmar 30, ESBMC
  recusou 98, harness não montado 6, hipótese fora da linha 107, sem hipótese 23, fora da rodada 12, cortado
  pelo limite do LLM 0.
- **Confirmados na linha nesta rodada:** av_real_01, av_real_02, av_real_07, dz_real_03, ip_real_17,
  ip_real_22, nm_real_11, nm_real_21, oob_real_01, oob_real_02, oob_real_03, oob_real_05, tm_real_10.
  - **Contam três novos:** ip_real_17 (TypeError em `to_native_str(http.RESPONSES.get(int(status)))` com
    status desconhecido; a correção dá o valor padrão "Unknown Status"), nm_real_11 (TypeError em
    `len(self) >= self.limit` com `limit` None; a correção guarda com `if self.limit`) e **nm_real_21**,
    primeira confirmação pelo oráculo de valor (A15): `get_index` devolve None quando nada casa, a
    propriedade é `resultado is not None` e a versão corrigida, que sempre devolve a lista, roda limpa com a
    mesma entrada.
  - **Não contam:** av_real_07 e ip_real_22. O gabarito é resultado errado e a quebra achada é outra na
    mesma linha (TypeError e AttributeError com valor None), a mesma regra da Fase 14.
- **Controle com a versão corrigida** (`scripts/v2_audit_control.py`, `controle/auditoria.json`): nenhuma
  confirmação na linha quebra igual na mesma linha da corrigida. Em ip_real_17 (NameError de `http`),
  nm_real_11 (`super().__setitem__` sem a base `OrderedDict`), tm_real_10 (método do coletor ausente no
  stub) e dz_real_03 (`CroniterBadCronError` não definido) a corrigida não encaixa no programa de replay:
  controle inconclusivo, decidido pela leitura do patch. Em oob_real_03 a corrigida dá IndexError na
  linha 49, outra linha, como na Fase 13.
- **Não reconfirmados nesta rodada** (seguem na métrica pela união, como na Fase 14): bip_luigi_21,
  bip_pandas_33, dz_real_02, ip_real_14, nm_real_14, oob_real_10, quase todos vindos do agente ou do
  orquestrador, que esta rodada não usa.
- **Métrica: 14 → 17** (+ ip_real_17, nm_real_11, nm_real_21).
- **Falta do passo 4.3:** o orquestrador sem LLM (braços dinâmico e com entrada fixada) sobre este relatório,
  para a comparação da QP3.

## Fase 23 (19/10): ESBMC master, comparação, gabarito, grounding e piloto do self-healing

- **ESBMC master `5d17828`** (`~/esbmc-master`): os 45 reprodutores de `docs/projeto/possiveis_problemas/`
  dão o mesmo veredito do `df93f12`. O master grava a string do contraexemplo como lista de códigos com NUL
  (`[97, 98, 0, ...]`); `verify/string_witness.py` passou a decodificar. A regra `builtin_named_methods`
  desliga sozinha no master (reprodutor 27 corrigido).
- **Comparação hipótese × gabarito** (`v2_evaluator.expressions_equivalent`): aceita cabeçalho de `for`/`with`
  e comando composto com corpo, e não casa mais só o primeiro comando de um bloco. Rodada final: 147 → 153
  bugs com hipótese na linha; métrica de confirmados igual (13 na rodada, 17 na união).
- **Gabarito revisado com a Fernanda** (7 casos): bip_luigi_26 e nm_real_17 ganham linha de quebra e viram
  exceção; tm_real_08 sai de `incerto`; bip_fastapi_10 ganha nota de código faltante; bip_thefuck_14 e
  ip_real_34 viram `behaviour_change` (fora do denominador; etapa `mudanca_de_comportamento` no funil).
  Amostra de 50 → 48: A5 24 e 26, união das 15 rodadas 31. bip_luigi_26 era achado em todas as 15 rodadas.
- **Bugs que nenhum prompt achou** (20 da amostra): 17 de resultado errado; 7 precisam da intenção (testes ou
  issue), 5 de semântica de biblioteca, 4 de código fora da função, 3 visíveis (inconsistência interna).
- **Grounding** (116 falhas na rodada final): só cerca de 22 eram alucinação do LLM. Três consertos sem LLM
  (`target_function` volta ao nome real; função definida em vários ramos escolhida pela expressão; cabeçalho
  `for`/`with` sem corpo): 42 das 116 passam, e 7 bugs na linha voltam à verificação (bip_cookiecutter_1,
  bip_fastapi_16, bip_httpie_4, bip_pandas_63, dz_real_04, oob_real_06, vm_real_03).
- **Self-healing** (`verify/healing.py`, `verify/esbmc_knowledge.py`, `--heal`), piloto em
  `artifacts/v2/self-healing-piloto-2026-10-19/`: só o master, sem LLM, não muda nenhum dos 10 casos; com
  `--heal error+kb --heal-rounds 2` em 4 casos, 5 obstáculos contornados e 0 veredito (2 erros internos do
  ESBMC, `%r` dentro do corpo, outra recusa). Todos terminam `LLM_ONLY`.
- **Revisão da literatura** aplicada ao pipeline: https://claude.ai/artifact/W812dGmbGxBt2KJvZDkMV5
- **Testes:** 1191 passam.

## Fase 24 (19/10): juiz por AST, alucinação da detecção (passo 2 do PLANO_2026-10-19)

- **Pasta:** `artifacts/v2/alucinacao-2026-10-19/` (`alucinacao.md`, `alucinacao.json`).
- **Comando:** `python scripts/v2_hallucination.py artifacts/v2/det-2026-10-*-amostra-*/ --out artifacts/v2/alucinacao-2026-10-19`.
  Sem LLM e sem ESBMC. Uma hipótese alucina quando a função não está no arquivo que o LLM viu, a expressão não
  está na função, ou a exceção alegada não pode vir das operações da expressão (só ZeroDivisionError,
  IndexError, KeyError e AttributeError são julgados; expressão com chamada nunca é julgada, porque a chamada
  pode levantar qualquer coisa por dentro).
- **Resultado (15 rodadas, 1263 hipóteses na amostra de 48):** 44 alucinadas (3,5%): 35 expressões que não
  existem, 9 exceções impossíveis, nenhuma função inventada. Filtrar quase não muda a precisão (A5: 33% → 35%
  e 32% → 32%) e perde tm_real_05 em 2 rodadas.
- **Leitura:** o LLM quase não inventa código; a precisão de cerca de 30% vem de hipóteses plausíveis e erradas.
  Um filtro por AST não resolve; precisa de um juiz semântico (passo 7).

## Fase 25 (19-20/10): self-healing ajustado e os 7 bugs recuperados (passos 3 e 4 do PLANO_2026-10-19)

- **Ajustes do self-healing (literatura em https://claude.ai/artifact/W812dGmbGxBt2KJvZDkMV5):** erro interno do
  ESBMC para o conserto e vira `ESBMC_ERROR` ("tool bug"); o LLM pode simplificar o corpo da função alvo desde
  que a expressão suspeita fique, e o replay no CPython roda o corpo original (`loop.with_original_replay`);
  orçamento de `--heal-rounds` rodadas por obstáculo (mensagem nova do ESBMC é progresso), até 3x no total.
- **Piloto nos mesmos 4 casos** (`artifacts/v2/self-healing-piloto-2026-10-19/braco2b/`, `--heal error+kb
  --heal-rounds 2`): bip_keras_4 chega a CONFIRMED depois de 4 consertos, mas a quebra é AttributeError de
  `self.optimizer` None, não o TypeError do gabarito (`compute_gradients` só aceita `var_list` nomeado), e a
  versão corrigida quebra igual: **não conta**. bip_youtube_dl_4 passa do `%r` com a simplificação do corpo e
  para em `Dictionary variable not found: str`; bip_cookiecutter_1 termina ESBMC_ERROR (`vector::_M_range_check`);
  bip_pandas_154 passa 5 obstáculos e termina LLM_ONLY. **Bugs novos na métrica: 0.**
- **Os 7 bugs que o grounding recuperou** (`artifacts/v2/passo4-recuperados-2026-10-19/`, `--live-spec --heal
  error+kb --heal-rounds 2`, 9 hipóteses): LLM_ONLY 5, ESBMC_TIMEOUT 2, ESBMC_ERROR 1, PIPELINE_ERROR 1
  (dz_real_04: os guards de None entravam com `;` antes de um cabeçalho `for`; corrigido em `compat.none_guards`).
  **Bugs novos na métrica: 0.**
- **Leitura:** o self-healing passa obstáculos (no piloto, 1 hipótese chega a veredito), mas a fila de recusas
  do ESBMC-Python é longa; a métrica continua 17.
- **Testes:** 1208 passam.

## Fase 26 (20/10): juiz por LLM, A12, A16 e lote 1 de self-healing (passos 5b, 6, 7 e 7b do PLANO_2026-10-19)

Commit do código: d7c18ff. Régua: amostra de detecção, 48 bugs; base A5 (`det-2026-10-17-amostra-A1,A2`): 26/48,
96 hipóteses, precisão 32%.

- **Juiz por LLM com evidência** (`scripts/v2_judge.py artifacts/v2/det-2026-10-17-amostra-A1,A2 --out
  artifacts/v2/juiz-2026-10-20-A5`, claude_cli, claude-sonnet-5-5): o juiz precisa construir uma entrada concreta.
  Limiar 0: 96 hipóteses, 26 bugs, 32%; 0,3: 81, 23, 35%; 0,5: 71, 18, 31%; 0,7: 58, 13, 26%. O filtro corta
  bugs reais quase na mesma proporção das hipóteses erradas: **não ajuda**.
- **A12, chamadores do arquivo completo** (`scripts/run_detection_variants.sh 2026-10-20-amostra
  dataset/bugs_reais/amostra_deteccao.json A1,A2,A12`): 22/48, 73 hipóteses, precisão 36%, 0 bugs fora da união
  das rodadas anteriores. Só 26 de 54 unidades têm chamador no próprio arquivo.
- **A16, checklist de consistência interna** (`... 2026-10-20b-amostra ... A1,A2,A16`): 20/48, 88 hipóteses,
  precisão 27%, 0 bugs novos, 11 bugs da união perdidos.
- **Lote 1 de self-healing** (`scripts/v2_replay_specs.py artifacts/v2/final-2026-10-17/v2_verify_report.json
  --esbmc ~/esbmc-master/esbmc.sh --timeout 180 --only vm_real_05,nm_real_03,tm_real_11,oob_real_11,ip_real_16
  --live-spec --heal error+kb --heal-rounds 2 --out artifacts/v2/lote1-2026-10-20`): LLM_ONLY 3 (ip_real_16
  `Cannot resolve attribute 'values' on Subscript result`; vm_real_05 módulo não suportado; nm_real_03 `list
  indices must be integers or slices, not str` depois de simplificar o corpo), NOT_CONFIRMED 1 (tm_real_11: o
  healer definiu `Request` e o ESBMC rodou sem violação), OTHER_FAILURE 1 (oob_real_11: NameError no replay).
  **Bugs novos na métrica: 0.**
- **Timeout do oob_real_06:** limite do solver (merge_configs recursiva com dicts aninhados), não da flag.
- **Leitura:** a variação entre prompts (20 a 26 de 48) é da ordem do ruído entre rodadas; nenhuma técnica de
  prompt ou de pós-filtro passou a A5. A métrica continua 17.

## Fase 27 (20/10): self-consistency, ruído entre rodadas e onde o LLM não acha

- **Três repetições da A5 no mesmo código** (`scripts/run_detection_variants.sh 2026-10-20-sc<i>
  dataset/bugs_reais/amostra_deteccao.json A1,A2`, i = 1, 2, 3, em paralelo, claude_cli, cerca de 16 min cada):
  22, 23 e 24 de 48 bugs na linha, precisão 29% a 31%. Com as rodadas de 06/10 (24) e 17/10 (26), a faixa de
  ruído da A5 é **22 a 26**. A12 (22) e A16 (20) ficam dentro ou abaixo dela: nenhuma variante de prompt é
  distinguível da A5.
- **Self-consistency** (Wang et al., ICLR 2023; `scripts/v2_self_consistency.py`, hipóteses iguais = mesmo
  arquivo, função e expressão): nas 3 de hoje, 1 de 3 (união) dá 26 bugs com 144 hipóteses e 28%; 2 de 3 dá 23,
  91 e 30%; 3 de 3 dá 15, 50 e 36%. Com as 5 rodadas da A5, a união chega a 28 e 3 de 5 dá 24 com 33%.
  **Não passa a faixa de uma rodada.**
- **Teto de todas as rodadas da amostra (18):** 31 de 48. Por tipo de falha do gabarito: exceção local 11/12,
  exceção não modelável 3/4, exceção modelável 4/6, **resultado errado 13/26**. 13 dos 17 bugs que nenhuma
  rodada acha são de resultado errado (sem exceção).
- **Leitura:** para bugs que quebram com exceção, a detecção já acha 18 de 22 em alguma rodada; o buraco é
  bug de resultado errado, que depende da intenção da função.

## Fase 28 (22/10): teste A/B do harness de agente, sem mudança de código

- **Pergunta:** o agente com o plugin do ESBMC faz rodar os bugs em que o motor de regras parou em
  `UNSUPPORTED`, sem mudar o comportamento no caminho do bug?
- **Casos:** 5 bugs reais em que a rodada final (Fase 22) deu `UNSUPPORTED`: nm_real_12, bip_thefuck_4,
  ip_real_15, bip_pandas_7, nm_real_08.
- **Pasta:** `artifacts/v2/teste-ab-2026-10-22/` (fora do git). Código: branch `feat/harness-de-agente` antes da
  Tarefa 1 do plano (só commits de documentação desde `87f88c2`). Modelo `claude-sonnet-5-5` via `claude -p`
  (assinatura). ESBMC: `~/esbmc-master/esbmc.sh`, que nessa noite apontava para o `build` com Z3; às 22:14 esse
  binário foi recompilado com um patch local de `async`, então parte da rodada usou o master `7da3564` limpo e
  parte o master com o patch. Nenhum dos 5 alvos é `async def`.
- **Braço A** (agente isolado, como o pipeline): NOT_CONFIRMED 3, AGENT_FAILED 1 (bip_thefuck_4, tempo
  esgotado), UNSUPPORTED 1 (nm_real_08, erro interno do ESBMC `json.exception.type_error.302`).
- **Braço B** (agente com as configurações dela, plugin e `/esbmc-plugin:audit`): ESBMC_MISSED 1 (nm_real_12:
  ESBMC diz seguro, CPython reproduz o bug), NOT_CONFIRMED 2, AGENT_FAILED 1, UNSUPPORTED 1.
- **Métrica final: 0 bugs confirmados nos dois braços.** Alcance: o ESBMC deu veredito com o corpo preservado em
  3 de 5 nos dois braços, contra 0 de 5 do motor de regras.
- **Consultor** (`C/<id>/opiniao.md`, um `claude -p` por caso explicando por que travou): prontos nm_real_12 e
  ip_real_15; bip_thefuck_4 estourou 1500 s; bip_pandas_7 e nm_real_08 não rodaram (`consult.py` supõe
  `attempts` não vazio). Sondas refeitas em 22/10 no master `7da3564` limpo com Bitwuzla, mesmo resultado:
  - nm_real_12: com o corpo idêntico e uma lista real no driver, SUCCESSFUL (falso negativo, issue #9078); com
    guard de `None`, FAILED com `AttributeError`.
  - ip_real_15: com os métodos reordenados e o corpo idêntico, **FAILED** (`before == 1` na primeira linha),
    bug confirmado na unidade, não ponta a ponta.
  - Limites novos: `possiveis_problemas` 48 (atributo aninhado de campo `None`), 49 (`defaultdict(dict)`, issue
    #9093) e 50 (desempacotar retorno de função definida depois).
- **Leitura:** o agente destrava mais casos que o motor de regras, mas sem bug confirmado ainda; os bloqueios
  restantes são limites do ESBMC (falso negativo do `None`, conversões) e harness que reescreve o corpo.

## Fase 29 (27/10): Tarefa 10 passo 2, braço de agente com o portão de fidelidade (S1)

- **Pergunta:** com o portão (sonda `__ESBMC_unreachable()` e segunda tentativa quando o harness é vazio ou
  altera o corpo), o agente faz o ESBMC rodar os 5 casos do A/B sem mudar o comportamento no caminho do bug?
- **Casos:** os 5 da Fase 28 (nm_real_12, bip_thefuck_4, ip_real_15, bip_pandas_7, nm_real_08), fora da amostra.
- **Pasta:** `artifacts/v2/tarefa10-passo2-2026-10-27/` (fora do git). Código: commit `702c38a` (inclui o S1, `8693889`). Modelo
  `claude-sonnet-5-5` via `claude -p` (assinatura). ESBMC: master `4a356e33eb` (`build-bw`, Bitwuzla) pelo
  `~/esbmc-master/esbmc.sh`.
- **Comando:** `scripts/v2_agent_arm.py --report artifacts/v2/teste-ab-2026-10-22/mini_report.json --backend claude
  --model claude-sonnet-5-5 --project-skills --log-rounds --retry --differential --pytest --agent-timeout 1500`.
- **Métrica final: 0 bugs confirmados** (Fase 28: 0).
- **Preservação:** na 1a tentativa o agente alterou o corpo da função em 4 de 5 casos; com o motivo devolvido,
  a 2a tentativa preservou o corpo nos 4. Corpo preservado no fim: 5 de 5 (Fase 28: 3 de 5). Nenhum seguro vazio.
- **Vereditos:** nm_real_12 ESBMC_MISSED (ESBMC seguro, CPython `AttributeError`); ip_real_15 NOT_CONFIRMED com a
  linha alcançável; bip_thefuck_4, bip_pandas_7 e nm_real_08 UNSUPPORTED por erro interno do ESBMC.
- **Reprodutores novos** (`docs/projeto/possiveis_problemas/` 54 a 59, reduzidos dos harnesses): 54 `g(1, **d)`
  aborta; 55 `g(**{"a": 1})` dá `TypeError` falso; 56 atributo criado em outra instância esconde `AttributeError`;
  57 string nondet global lida em função aborta; 58 alias de função chamado dentro de argumento aborta; 59 alias
  de método sem anotação dá falso FAILED. Nenhuma issue aberta: ela avalia antes.
- **Caderno (passo 3, revisado com ela em 27/10):** dos 5 candidatos, 1 regra aprovada (os 2 do nm_real_12:
  anotar com a classe, sem aspas, os atributos que começam em None; contorno do reprodutor 48). Recusados os 3 do
  nm_real_08: um troca o harness por um programa sem relação e dois tiram o `**kwargs` ou parte do corpo do alvo.
- **Leitura:** com o harness fiel, o obstáculo que sobra é o ESBMC (3 erros internos, 1 falso negativo), não a
  reescrita do corpo. No nm_real_12 o `PamdRule` real não chama `super().__init__`, então o `AttributeError` é do
  código real e o ESBMC o perde (reprodutor 56).

## Fase 30 (28/10): Tarefa 10 passo 4, braço de agente na amostra de 30 (1a medição de S2)

- **Pergunta:** com o portão de fidelidade (S1), as regras 10 e 11 e a segunda tentativa, quantos bugs da amostra
  de 30 o agente faz o ESBMC confirmar com o corpo da função intacto?
- **Casos:** `dataset/bugs_reais/amostra_harness.json` (30 hipóteses).
- **Pasta:** `artifacts/v2/tarefa10-passo4-2026-10-28/` (fora do git), com `relatorio.md` gerado por
  `scripts/v2_run_report.py`. Código no início: commit `eacaa0d` (skill `regras-harness` versão 3). Modelo
  `claude-sonnet-5-5` via `claude -p` (assinatura). ESBMC: master `4a356e33eb` (`build-bw`, Bitwuzla).
- **Comando:** `scripts/v2_agent_arm.py --sample dataset/bugs_reais/amostra_harness.json --backend claude --model
  claude-sonnet-5-5 --project-skills --log-rounds --retry --differential --pytest --agent-timeout 1500`.
- **Ressalvas:** a rodada caiu no caso 8 com o reinício da sessão e foi retomada; o replay ganhou a tradução
  das funções `__ESBMC_*` (`5be80a0`) no meio dela, porque roda em processo separado. Sem o controle da versão
  corrigida: o script não passava o arquivo (ligado depois, em `154485d`). Os 2 ESBMC_MISSED eram só limite de
  laço; no código de hoje seriam `BOUND_INCONCLUSIVE` (`b31bf1f`).
- **Métrica final: 3 bugs do gabarito confirmados** (Fase 29: 0 em 5): nm_real_23 (`TypeError` em
  `tag in html_classes_from_tag`), oob_real_02 (`IndexError` em `command.script.split()[1]`) e av_real_02
  (`AssertionError` em `assert self.stream is not None`). Um 4o CONFIRMED, ip_real_33, é outra exceção (`TypeError`
  com um inteiro no lugar de um caminho de arquivo): entrada provavelmente inválida, vai para auditoria manual.
- **Vereditos:** 4 CONFIRMED, 15 UNSUPPORTED, 3 UNVALIDATED, 3 AGENT_FAILED, 2 ESBMC_MISSED, 1 ESBMC_TIMEOUT,
  1 STUB_INDUCED (bip_thefuck_3, barrado pelo controle de stub), 1 NOT_CONFIRMED.
- **Preservação:** corpo intacto em 24 de 30, alterado em 3, não medido em 3 (agente sem harness). Segunda
  tentativa em 13 casos. ESBMC travou na última chamada do agente em 3.
- **Pytest:** nenhum dos 4 confirmados teve pytest do ESBMC ("harness shape not recognised"); o teste a partir
  do replay entrou depois, em `154485d`.
- **Caso `gamma` (ir_real_01):** UNVALIDATED porque o stub usou `__ESBMC_sqrt` e o replay não a conhecia. Reavaliado
  com `5be80a0`, vira CONFIRMED (`OverflowError` com `x = 249.5`), mas o `math.gamma(249.5)` do Python também
  levanta `OverflowError` e o bug do gabarito é de resultado errado: não conta.
- **Triagem dos não confirmados (reprodutores 60 a 66):** lista dentro de dict, `or` com atributo inexistente
  (e um falso negativo silencioso, o 62), `__getitem__` com tupla num atributo (segfault), lambda em método,
  parâmetro reatribuído a `dict.get()`, desempacotar `__getitem__` de atributo. Rascunhos em
  `possiveis_problemas/issues/`, nada postado. Dois casos de limite: o `fast_float` precisa de limite 33 num laço
  do próprio harness; o `luigi` para no `list.insert` sobre lista de tamanho simbólico (nem com 200 passa).
- **JSON inválido na detecção:** 0 em 1.080 chamadas do `claude_cli` (`llm_telemetry.json` das pastas
  `artifacts/v2/det-*`, medido em 28/10). A estratégia de filtrar e pedir de novo não é necessária.
- **Falta (S6):** refazer com o plano A (`154485d`) e a versão corrigida ligada; o braço do motor de regras
  (reavaliado com `scripts/v2_agent_reverify.py`) ainda não foi rodado na amostra.

## S5, plano B (28/10): grafo de chamadas, sem rodada

- **O que entrou** (`docs/desenho/planos/2026-10-28-s5-plano-b-grafo.md`), tudo desligado por padrão:
  `--scan-rank pagerank` (centralidade na ordenação do scan, Zimmermann e Nagappan, ICSE 2008); variante A20
  (fatia dos chamadores: só as linhas de que os argumentos dependem e os `if`/`while`/`for`/`try` ao redor,
  LLMxCPG, USENIX Security 2025); `--graph-tool` no braço de agente (`python3 graph.py callers|callees|class|where`,
  LocAgent, ACL 2025; CKGFuzzer, ICSE 2025; só no backend `claude`); `--scan-smells` (ciclos e hubs entre módulos
  pelo grafo, Arcan; Feature Envy com métricas no prompt e julgamento do LLM, iSMELL, ASE 2024).
- **Como medir no S6:** A20 entra na comparação pareada do S3 contra A5 e A19; `--graph-tool` vira uma variante do
  S2 na amostra de 30; `--scan-rank pagerank` e `--scan-smells` só no piloto do scan (AWS). Smells não têm
  gabarito: o `scan_smells.json` sai marcado como exploratório.
- **Revisão independente:** um crítico (o agente não tinha permissão para rodar `graph.py`) e seis importantes
  (a fatia perdia o `if` que protege a chamada, pegava a chamada errada numa linha com duas, sumia com método de
  docstring na coluna 0; Feature Envy contava módulos e listas locais; o julgamento não retomava; a retomada
  recusava rodadas antigas), todos corrigidos com teste. Suíte: 1.298 testes.

## S5, plano C (29/10): a extensão, sem rodada

- **O que entrou** (`docs/desenho/planos/2026-10-29-s5-plano-c-extensao.md`): `--scan-verify agent` (as
  hipóteses do scan vão ao agente do harness, com o grafo consultável, em vez do motor de regras);
  `--scan-focus "texto"` (preferência de quem usa no prompt de detecção, dentro de um bloco marcado como dado);
  o scan escreve `relatorio.md` com confirmados, barrados pelos controles, suspeitas que o ESBMC não verifica e
  suspeitas não confirmadas; plugin do Claude Code em `extension/` com o comando `/verificar-repo`, que simula,
  pede confirmação e só então gasta.
- **Primeira rodada real:** o piloto AWS depois do congelamento (PyAthena `converter.py`, `--scan-limit 5`).

## S6, item 1 (29/10): S2 de novo, com a versão corrigida e com o grafo

- **Pergunta:** com o plano A inteiro e o controle da versão corrigida ligado, quantos bugs da amostra o braço
  de agente confirma (Fase 30: 3 de 30)? E o grafo consultável (`--graph-tool`) muda isso?
- **Casos:** `dataset/bugs_reais/amostra_harness.json` (30 hipóteses; as 30 têm arquivo em
  `dataset/bugs_reais/arquivo_corrigido/`, o padrão de `--fixed-sources`).
- **Comando** (igual à Fase 30): `scripts/v2_agent_arm.py --sample dataset/bugs_reais/amostra_harness.json
  --backend claude --model claude-sonnet-5-5 --project-skills --log-rounds --retry --differential --pytest
  --agent-timeout 1500 --out <pasta>`, mais `--graph-tool` na segunda rodada.
- **Pastas** (fora do git, só no notebook onde rodou): `artifacts/v2/s6-s2-base-2026-10-29/` (commit
  `4a4f9a0`) e `artifacts/v2/s6-s2-grafo-2026-10-29/` (o commit está no `commit.txt` da pasta; o plano D
  entrou no master durante a base e não toca nada que o braço de agente carrega). Estado de cada uma em
  `artifacts/v2/s6-s2-status.txt`.
- **Queda de rede:** 8 casos da base e 12 do grafo ficaram sem sessão (`API Error ... EAI_AGAIN`), registrados
  como AGENT_FAILED; corrigido em `7214ebd` (vira PIPELINE_ERROR e a retomada refaz) e retomados na mesma noite
  (`commit_retomada.txt`). Depois da retomada, nenhum caso com erro de rede nas duas pastas.
- **Métrica final: 4 bugs do gabarito confirmados nas duas** (Fase 30: 3): nm_real_23, oob_real_02, av_real_02 e,
  novo, oob_real_05. O grafo não mudou o número.
- **Controle da versão corrigida:** barrou ip_real_33 na base (FIXED_ALSO_FAILS), o caso que a Fase 30 contou
  como confirmado e mandou para auditoria; no grafo ele ficou AGENT_FAILED.
- **Vereditos, base:** 4 CONFIRMED, 1 CONFIRMED_SIMPLIFIED (dz_real_02), 1 FIXED_ALSO_FAILS, 1 BEHAVIOUR_CHANGED,
  2 BOUND_INCONCLUSIVE, 10 UNSUPPORTED, 5 AGENT_FAILED, 3 NOT_CONFIRMED, 1 ESBMC_MISSED, 1 ESBMC_TIMEOUT,
  1 UNVALIDATED. **Grafo:** 4 CONFIRMED, 1 CONFIRMED_SIMPLIFIED (oob_real_14), 1 BEHAVIOUR_CHANGED,
  1 STUB_INDUCED, 1 BOUND_INCONCLUSIVE, 13 UNSUPPORTED, 4 AGENT_FAILED, 2 NOT_CONFIRMED, 2 UNVALIDATED,
  1 OTHER_FAILURE (depois da segunda retomada).
- **Auditoria manual do oob_real_05 (black/17):** corpo de `lib2to3_parse` copiado sem mudança; com `""` o
  CPython levanta `IndexError` em `src_txt[-1] != "\n"`, a falha do gabarito; a versão corrigida (`src_txt[-1:]`)
  roda limpa com a mesma entrada; o pytest do replay reproduz. Conta como confirmado.
- **Triagem dos AGENT_FAILED:** na base, os 5 são do agente (mexeu na expressão suspeita ou renomeou o alvo,
  contra a regra 1). No grafo, 2 eram limite de gasto da assinatura ("You've hit your monthly spend limit"),
  outra mensagem de sessão sem modelo: também vira PIPELINE_ERROR agora, e os dois foram refeitos
  (`commit_retomada2.txt`): ip_real_20 UNVALIDATED, ip_real_33 AGENT_FAILED (expressão suspeita alterada); os
  outros 3 também são do agente. A métrica final não mudou.

## A5 em inglês (31/10): linha de base do prompt que vai ser congelado

- **Pergunta:** os prompts de detecção passaram para inglês em 27/10 (`7be8ace`); a A5 em inglês fica na faixa
  de ruído da A5 em português (22 a 26 de 48, Fase 27)?
- **Comando:** `scripts/run_detection_variants.sh 2026-10-31-en-r<i> dataset/bugs_reais/amostra_deteccao.json A1,A2`,
  i = 1, 2, em paralelo, claude_cli, Sonnet 5.5, commit `957461d`; avaliação por `scripts/v2_self_consistency.py`
  (48 bugs, regra "na linha").
- **Resultado:** **23 e 22 de 48**, 82 e 92 hipóteses, precisão 33% e 28%. Dentro da faixa da A5 em português
  (22 a 26, precisão 29% a 32%). União das 6 rodadas da A5 (2 em inglês, 4 em português): 29.
- **Decisão:** congelar com a A5 em inglês. O S3 (variantes contra a A5) vira experimento da Fase 3, sobre a
  versão congelada.

## Nível "reproduzido só no CPython" (31/10): medido nos harnesses do S6, sem LLM

- **Pergunta:** quando o ESBMC não chega a um veredito (UNSUPPORTED, ESBMC_TIMEOUT, ESBMC_ERROR,
  BOUND_INCONCLUSIVE), o CPython sozinho, com o corpo original, reproduz o bug? Decisão da Fernanda em 31/10:
  ficar com CPython + LLM + AST onde o ESBMC não roda, contado à parte dos confirmados pelo ESBMC.
- **Regra:** veredito `REPRODUCED_CPYTHON` quando o corpo do alvo é o original e o smoke (até 400 entradas no
  CPython, antes do ESBMC) levanta a exceção na expressão suspeita; passa pelos mesmos controles dos
  confirmados (stub inventado, versão corrigida com as mesmas entradas, diferencial) e gera o pytest do replay.
  Um veredito do ESBMC (seguro ou violação) nunca é trocado. Nível `cpython_only` no `levels`, seção própria no
  relatório, abaixo dos confirmados.
- **Comando:** `scripts/v2_agent_reverify.py artifacts/v2/s6-s2-{base,grafo}-2026-10-29 --out ...` (agora com
  `--fixed-sources`), resultado em `artifacts/v2/s6-cpython-reverify-2026-10-31/`. Sem chamada de LLM. ESBMC:
  `build-bw` recompilado em 31/10 às 20:46 sobre a master `d520a903ae` (o S6 de 29/10 usou o binário anterior);
  código do pipeline em `e594670`.
- **Métrica final:** confirmados pelo ESBMC continuam **4 nos dois braços**. O nível novo soma **1 bug do
  gabarito em cada**: oob_real_14 (`lines[0]`, IndexError) na base e dz_real_02
  (`float(not_parsed)/float(num_substrings)`, ZeroDivisionError) no grafo; cada um tinha saído
  CONFIRMED_SIMPLIFIED no outro braço. bip_luigi_21 sobe nos dois, mas fora da linha do gabarito.
- **Controles:** 7 candidatos em cada braço, 5 barrados em cada. Base: STUB_INDUCED (nm_real_25, nm_real_04,
  bip_scrapy_18), FIXED_ALSO_FAILS (tm_real_10), BEHAVIOUR_CHANGED (dz_real_04). Grafo: STUB_INDUCED
  (nm_real_25, bip_pandas_162), FIXED_ALSO_FAILS (tm_real_10, bip_spacy_2), BEHAVIOUR_CHANGED (dz_real_04).
- **Ressalva:** evidência de execução, sem prova formal.
- **Auditoria manual (31/10), os dois contam:** oob_real_14 (distro): corpo idêntico ao original; `lines = []`
  levanta IndexError em `lines[0]`; entrada real (o chamador passa `uname -rs` quebrado em linhas, vazio quando o
  comando não imprime nada, issues #304 e #264 do projeto); a correção acrescenta `if not lines: return {}`.
  dz_real_02 (dateparser): corpo idêntico; uma opção de divisão vazia dá `num_substrings = 0` e
  ZeroDivisionError; a correção protege exatamente essa divisão; o ESBMC recusou por não modelar o resultado do
  `enumerate`. Os dois pytest do replay reproduzem.

## Self-healing ligado por padrão (02/11)

- **Decisão da Fernanda:** o self-healing faz parte do fluxo normal, não de um comando à parte. Até aqui o
  `--heal` vinha desligado (`none`) e só rodava quando alguém passava a flag; agora o padrão é `error+kb` (o LLM
  recebe a mensagem do ESBMC, as regras aprovadas do caderno e a documentação e os testes do checkout do ESBMC)
  em `--mode hybrid` e no scan. `--heal none` desliga. O braço de agente já se corrige sozinho com o ESBMC.
  O `/self-healing` da extensão continua como ferramenta manual para estudar um caso e aprovar lições.

## Congelamento b (02/11): versão que vale para as rodadas

- **Tag:** `v2-congelado-2026-11b`. Substitui a `v2-congelado-2026-11` (que fica como marco): entraram os itens
  da seção Depois (k-induction, funções aninhadas, smells ferramenta + LLM, self-healing interativo com caderno
  compartilhado) e a amostra dos 30 achados fora da linha para rotular. Cada item passou por revisão
  independente, com as correções registradas nos commits.
- **ESBMC:** o mesmo, master `d520a903aef7f9585355e07e1fb92cb16982c588`, `~/esbmc-master/build-bw`, 8.6.0.
- **Testes:** 1403 passando.
- **Próximas rodadas:** smells no PySmell (200 candidatos), disciplina PGENE601 (47 bugs), item 14 (bug semeado),
  Fase 3.

## Self-healing interativo e caderno compartilhado (02/11), sem rodada

- **O que entrou:** comando `/self-healing` da extensão (`extension/commands/self-healing.md`): uma reescrita por
  vez numa cópia do harness, com explicação; `scripts/check_preserved.py` desfaz a que muda o corpo da função alvo
  ou da de fora; a lição só entra no caderno (`verify/skills/reparos-aprendidos/SKILL.md`) com o "sim" da
  Fernanda, por `scripts/add_repair.py`, que confere o formato. O self-healing do lote (`verify/healing.py`) passa a
  receber as regras aprovadas no prompt, e a versão delas entra no `config_label` (a retomada do scan não mistura
  versões do caderno). Desenho em `docs/desenho/specs/2026-11-02-self-healing-interativo-design.md`.
- **Conferido sem LLM:** `check_preserved.py` nos 3 primeiros `UNSUPPORTED` do S6 base
  (`artifacts/v2/s6-s2-base-2026-10-29`) dá `preservado`, igual ao `target_preserved` gravado na rodada.
- **Falta:** medir o efeito do caderno no lote (Fase 3, gasta LLM).

## Smells: ferramenta aponta, LLM filtra (02/11), sem rodada

- **Pergunta:** o LLM tira os alarmes falsos de uma ferramenta de smell sem perder os reais (iSMELL, Wu et al.,
  ASE 2024, DOI 10.1145/3691620.3695508)? Desenho em `docs/desenho/specs/2026-11-02-smells-ferramenta-llm-design.md`.
- **Linha de base, medida sem LLM** no PySmell rotulado à mão (`dataset/code_smell/pysmell_manual.jsonl`, 2570 itens,
  150 smells; Chen et al., SATE 2016, DOI 10.1109/SATE.2016.10): as duas heurísticas da ferramenta, juntas, apontam
  1056 itens, 139 smells reais e 917 alarmes falsos (precisão 13%, recall 93%).
- **O que entrou:** `research_pipeline.smells.filter` (uma chamada por trecho de código com todos os apontamentos
  dele; o LLM só pode tirar; sem resposta válida fica a decisão da ferramenta, contada em `llm_errors`);
  `scripts/smell_filter_pysmell.py` (medição; sem `--yes` só conta as chamadas: 1056 candidatos, 216 sem código,
  787 chamadas; sorteio de 200: 157 chamadas); no scan, `--scan-smells` passa os apontamentos do ruff
  (PLR0913, PLR0915, C901, PLR0904) pelo mesmo filtro e o `relatorio.md` ganha a seção de smells (exploratório).
  No PyAthena, a simulação mostra 199 apontamentos do ruff.
- **Falta:** a rodada de 200 candidatos, que gasta a assinatura (`claude_cli`): só com o ok da Fernanda.

## Funções aninhadas (02/11): entrada pela função de fora e validação, medido sem LLM

- **Pergunta:** quantas funções internas de um repo real o motor verifica, e por qual caminho? Item do Depois
  puxado antes da tag nova (decisão da Fernanda); desenho em
  `docs/desenho/specs/2026-11-02-funcoes-aninhadas-design.md`, plano em
  `docs/desenho/planos/2026-11-02-funcoes-aninhadas.md`.
- **O que entrou:** (a) quando cada definição no caminho chama a próxima, o motor entra pela função de fora e as
  variáveis capturadas recebem os valores do código real (transform `nested_entry_via_outer:`); (b) sem chamada
  direta (callback, função devolvida) segue o levantamento de 15/10. A validação (`target_preserved`, sonda do S1,
  diferencial) dava `False` para qualquer interna, mesmo intacta; agora localiza pelo caminho ou pelo nome
  levantado. O scan passa a selecionar internas não async; o prompt do agente diz onde a interna está definida.
- **Comando:** `python scripts/nested_grounding_census.py ~/alvos/PyAthena-limpo` (hipótese sintética na primeira
  divisão ou subscrito de cada interna), antes (`27df744`) e depois (commit da revisão).
- **Resultado:** 44 internas. Antes: 22 levantadas, 3 falhas, 13 async, 6 sem expressão-alvo. Depois:
  **5 pela função de fora**, 17 levantadas, as mesmas 3 falhas (2 passadas como callback ao retry, 1 em que o
  censo não acha a expressão), 13 async, 6 sem alvo. A primeira medição dava 10 pela função de fora; a revisão
  mostrou que 5 não valiam: 3 eram geradores ou só chamadas por outra interna (chamar a de fora não roda a linha)
  e 2 entravam pela de fora num formato que o motor marca como não suportado (agora caem no levantamento).
- **Revisão (02/11), corrigido:** a preservação passou a exigir também o corpo da função de fora (um harness que
  apagasse uma guarda dela saía CONFIRMED com corpo preservado); a cópia levantada pelo agente é a que conta,
  não a interna morta; geradores, coroutines no caminho, nome rebatizado depois do `def`, chamada só dentro de
  lambda e método chamado em outro objeto não entram pela de fora.
- **Alcance:** 0 casos nas amostras de 48 e 30 e nos 47 da disciplina; o efeito é no scan de repos reais.
- **Testes:** suíte inteira passando (ver commit).

## Congelamento (02/11): versão usada daqui em diante

- **Tag:** `v2-congelado-2026-11` (S4 do `docs/historico/planejamento/PLANO_2026-10-19.md`). Toda rodada da Fase 3, da
  disciplina PGENE601 e dos repos reais usa esta versão; mudança no pipeline depois disso vira variante medida
  contra ela.
- **ESBMC:** master `d520a903aef7f9585355e07e1fb92cb16982c588` (31/10), `~/esbmc-master/build-bw`, ESBMC 8.6.0,
  Bitwuzla por padrão.
- **Detecção:** prompt A5 em inglês (A1 + A2), Sonnet 5.5 via `claude_cli`; linha de base 23 e 22 de 48.
- **Verify:** bounds 5, 10, 20, incremental-BMC, k-induction; braço de agente com portão de alcançabilidade (S1),
  versão corrigida, diferencial e nível `REPRODUCED_CPYTHON` contado à parte.
- **Testes:** 1349 passando.

## k-induction depois do incremental-BMC (02/11), sem rodada

- **O que entrou:** quando os bounds 5, 10, 20 e o `--incremental-bmc` só param em unwinding assertion, o verify
  tenta `--k-induction` (sem `--unwind` nem `--unwindsetname`). Veredito seguro ou violação substitui o limite
  (`how["unwind"] = "k-induction"`); `UNKNOWN` mantém o `BOUND_INCONCLUSIVE` de antes. Decisão da Fernanda em
  02/11: tirar o item de "Depois" e entrar antes do congelamento.
- **Sonda no ESBMC** `d520a903ae` (`build-bw`), programas de 10 linhas com laço até 1000:
  divisão protegida depois do laço: `--unwind 20` para em unwinding assertion, `--incremental-bmc` UNKNOWN,
  `--k-induction` **SUCCESSFUL no passo indutivo, k = 2, 0,9 s**; ZeroDivisionError em i = 3: FAILED nos dois;
  ZeroDivisionError em i = 50 e invariante não indutivo (`total == i`): UNKNOWN (o `--max-k-step` padrão é 50;
  com 60 o bug aparece). Pela função `verify.esbmc_run.check` ponta a ponta: o primeiro vira `safe` via
  k-induction e o não indutivo segue no bound 20, como antes.
- **Alcance:** só muda casos que hoje terminam em `BOUND_INCONCLUSIVE`; o custo é uma execução a mais do ESBMC
  (até o timeout) nesses casos, sem chamada de LLM. Um seguro vindo da k-induction ainda passa pelo portão de
  alcançabilidade do S1.
- **Testes:** 1349 passando.

## Item 14, bug semeado no PyAthena (31/10): piloto, rodada não válida

- **Montagem:** cópia `~/alvos/PyAthena` com 3 guardas removidas (commits `666bbfb` seed 1, `_parse_utc_offset`;
  `6650167` seed 2, tipos map em `parser.py`; `a2097e2` seed 3, `=` ausente em `_parse_map_native`) e cópia
  limpa `~/alvos/PyAthena-limpo`. Scan com `--scan-only` nas 3 funções, 2 repetições por cópia, em paralelo,
  código `bcde343`, saída em `artifacts/semeado/`.
- **Resultado:** semeado r1 achou o **seed 3** (`REPRODUCED_CPYTHON`: ValueError em `pair.split('=', 1)` com
  `['a']`, ESBMC estourou 60 s, pytest gerado); as hipóteses dos seeds 1 e 2 deram `PIPELINE_ERROR` (limite de
  5 h da assinatura). Limpo r1: 1 hipótese, nada confirmado. As duas r2 falharam nas 3 detecções
  (`claude -p` código 1, mesmo limite).
- **Decisão:** não conta como medição. Refazer depois do congelamento, uma rodada por vez.

## S5, plano D (29/10): o scan pronto para repo real, sem rodada

- **O que entrou** (`docs/desenho/planos/2026-10-29-s5-plano-d-scan-real.md`, itens 9a a 9c do plano): a
  retomada do scan guarda cada veredito pelo `hypothesis_id` (antes, pela posição, que muda quando uma detecção
  refeita traz hipótese nova) e o fingerprint inclui o hash dos prompts e a configuração do verify; a seleção
  deixa de fora `examples/`, `docs/`, `setup.py` e funções `async`, que seguem no grafo como chamadores
  (`--scan-include-examples` traz os exemplos de volta); o `scan_report.json` conta o nível que decidiu cada
  hipótese, para o motor e para o agente; os confirmados do `relatorio.md` saem do mais para o menos verificado
  (teste, versão corrigida, diferencial real) e o relatório usa o caminho relativo ao repo.
- **Não muda** o braço de agente nem o motor: a rodada S6 em andamento segue válida.
- **Falta antes do piloto AWS:** o item 14 (bug semeado nos repos reais).

## Resultado consolidado (até 06/10)

Bugs do gabarito confirmados na linha (causa ou quebra), ESBMC mais CPython, função preservada:
**7** (av_real_01, oob_real_01, oob_real_02 pelo nível 1; bip_luigi_21, bip_pandas_33, ip_real_14,
nm_real_14 pelo agente). Confirmações fora do gabarito que dependem do contrato do chamador:
bip_thefuck_11, ir_real_03.

Evidência dinâmica (CPython quebra na linha do bug só na versão com bug, sem prova formal), fase 10:
dz_real_02, ip_real_22, oob_real_05, oob_real_12 (dz_real_02 e oob_real_12 com a versão corrigida
executada sem quebrar ali).

## PGENE601: comparação preliminar com mypy (03/11)

- **Corpus e versão:** os 47 casos de `dataset/disciplina_pgene601/`, no commit `6c13902`; mypy 2.1.0.
- **Comando:** `.venv/bin/python scripts/pgene601_mypy_baseline.py dataset/disciplina_pgene601 artifacts/pgene601/mypy-2026-11-03/mypy_cps.json`.
  A medição roda cada arquivo com e sem `--check-untyped-defs`, `--ignore-missing-imports` e `--follow-imports=skip`.
  Um caso conta como apontado quando mypy emite erro na linha do gabarito ou numa linha listada em `crash_expressions`.
- **Resultado:** sem `--check-untyped-defs`, mypy apontou 2/47 casos (`cps_pythoncan_1293` e `cps_gps_127`).
  Com a opção, apontou 5/47 (`cps_pythoncan_1293`, `cps_mavproxy_881`, `cps_blinka_434`, `cps_gps_127` e
  `cps_pyspartn_4`). Só em `cps_pyspartn_4` a mensagem correspondente deixa de aparecer na versão corrigida;
  em três casos a mesma mensagem permanece, e em `cps_pythoncan_1293` ela também não descreve a falha do gabarito.
  O mypy produziu 290 diagnósticos no modo padrão e 619 com a opção.
- **Arquivos de saída:** `artifacts/pgene601/mypy-2026-11-03/mypy_cps.json`, `mypy_version.txt` e `commit.txt`.
- **Limite desta etapa:** isso mede apontamentos estáticos nas linhas selecionadas e sua persistência na versão corrigida;
  não é uma execução dos testes de cada projeto. A comparação dos testes listados nas PRs está registrada abaixo.
  A rodada Claude + ESBMC também não está concluída: o relatório atual contém 118 `PIPELINE_ERROR` durante a síntese.

## PGENE601: comparação com os testes das PRs (03/11)

- **Método:** para cada PR com arquivo de teste Python listado em `artifacts/pgene601/e2-2026-11-02/pr_tests.json`,
  rodei esse arquivo no commit bugado e no commit corrigido registrados no gabarito. Como alguns testes foram
  introduzidos pela própria correção, copiei o teste e os dados listados pela PR do commit corrigido para a cópia do
  commit bugado. Usei worktrees isoladas em `/tmp` e Python 3.12.3. Comando: `python -m pytest -q -o addopts= <arquivos>`;
  nos três casos de Pymodbus, acrescentei `-n 0` para desativar os workers do xdist.
- **Cobertura:** havia 11 seleções com arquivo `.py` em 11 dos 47 casos. Uma PR lista somente um fixture `.arxml`, que
  não é executável pelo pytest; os outros 35 casos não têm teste Python da PR no manifesto.
- **Resultado:** em 10 casos, o teste falhou na versão com bug por um comportamento ligado ao defeito rotulado e passou
  na versão corrigida: `cps_pymodbus_2980`, `cps_opcua_1955`, `cps_cantools_804`, `cps_pythoncan_1599`,
  `cps_pymodbus_2921`, `cps_pymodbus_2977`, `cps_umqtt_1149`, `cps_pyrtcm_34`, `cps_pycomm3_331` e
  `cps_pyspartn_4`. O caso `cps_opcua_1955` detecta a sequência `65536` em vez de `1` por asserção; o teste não observa
  a exceção `struct.error` do gabarito.
- **Caso não contado:** `cps_gpiozero_716` também falhou no commit bugado e passou no corrigido, mas o teste esperava
  `ValueError` e recebeu `FileNotFoundError` porque o ambiente não tinha `/sys/class/thermal/thermal_zone0/temp`.
  Não contei isso como detecção do defeito rotulado.
- **Saídas:** `artifacts/pgene601/pytest-2026-11-03/pytest_results.json` contém os resultados completos por versão;
  `environment_versions.json` registra Python e pytest usados; `pr_tests.json` preserva o mapeamento das PRs.
- **Limite desta comparação:** são os arquivos de teste alterados/listados nas PRs, não as suítes completas dos projetos.
  O resultado mede somente os 11 casos com teste Python disponível. A rodada Claude + ESBMC segue incompleta, com
  118 `PIPELINE_ERROR` durante a síntese; portanto, ainda não há comparação final entre os três métodos.

## PGENE601: detecção do LLM na linha do gabarito (03/11), sem chamada nova

- **Pergunta:** nas rodadas já feitas sobre os 47 bugs, em quantos o LLM apontou a linha do gabarito, antes do ESBMC?
- **Medição:** regra "na linha" de `research_pipeline.v2_evaluator.at_bug_line`, hipóteses distintas por
  `hypotheses()` de `scripts/v2_self_consistency.py`, sobre o `v2_checkpoint.json` de cada pasta. Sem LLM.
- **Claude** (`artifacts/pgene601/e2e-2026-11-02`, Sonnet 5.5, A1+A2): 53 funções, 118 hipóteses distintas,
  **36 de 47 bugs na linha**, 40 hipóteses na linha, precisão 34%.
- **Codex** (`artifacts/pgene601/codex-2026-11-03`, gpt-6.1-sol, A1+A2): 53 funções, 232 hipóteses distintas,
  **39 de 47 bugs na linha**, 54 hipóteses na linha, precisão 23%.
- **Verificação, estado parcial (14h):** Codex com 36 hipóteses verificadas; 3 CONFIRMED, das quais 2 na linha do
  gabarito, as duas do mesmo bug (`cps_gpiozero_716`, ZeroDivisionError); a terceira (`cps_blinka_434`,
  `GPIO.cleanup(self._pin.id)`) está fora da linha. Claude: 118 PIPELINE_ERROR na síntese, rodada retomada às 14:02.
- **Leitura:** "na linha" mede só o apontamento do LLM, sem prova formal; mypy (5/47) e testes das PRs (10/11)
  estão nas seções acima.

## PGENE601: melhorias do pipeline, análise parcial (03/11)

- Os três harnesses GPS que excederam 180 s foram repetidos com limite de 300 s. Todos terminaram;
  dois mostraram o `IndexError` na expressão do defeito rotulado, e o outro mostrou uma `ValueError` diferente.
- A análise offline manteve os 39 bugs apontados com 222 das 232 hipóteses ao limitar a 12 por função,
  mas esse limite foi escolhido na mesma amostra e ainda não é uma regra validada.
- O reparo por LLM foi interrompido após Fernanda esclarecer que a LLM deve somente apontar o possível erro.
  Uma falha interna do ESBMC com tupla opcional foi reproduzida em programa mínimo; há um rascunho de issue,
  sem publicação.
  - **Decisão da Fernanda em 04/11:** o self-healing continua corrigindo o harness, como decidido em 02/11
    (`--heal error+kb` é o padrão em `--mode hybrid` e no scan); isso substitui a interrupção de 03/11.
- Método, comandos, logs e limitações: [resultados das melhorias](RESULTADOS_MELHORIAS_PIPELINE_PGENE601_2026-11-03.md).

## PGENE601: contraexemplo parcial após timeout, 3 casos GPS a 180 s (03/11)

- **Código:** working tree sobre `6c13902` com o patch de timeout parcial (Codex) e duas correções feitas antes da rodada:
  import de `ESBMC_TIMEOUT` em `verify/loop.py` (a falta dele dava `NameError` quando o replay não reproduzia;
  2 `PIPELINE_ERROR` da rodada Claude vieram daí) e leitura da saída do timeout sem `strip()` em `esbmc_runner.py`.
  7 testes novos; suíte com 1414 testes passando.
- **Comando:** `.venv/bin/python scripts/v2_replay_specs.py artifacts/pgene601/melhorias-2026-11-03/baseline_partial_report.json
  --esbmc ~/esbmc-master/esbmc.sh --timeout 180 --sources dataset/disciplina_pgene601/arquivo_com_bug
  --only 67e38056f77f,0f099ccc2b47,ea8f3d26e5fe --out artifacts/pgene601/melhorias-2026-11-03/partial-timeout-180`.
  ESBMC 8.6.0 `d520a903ae`, bound 5, sem chamada ao LLM (specs gravados). 18 min 49 s.
- **Resultado:** `67e38056f77f` (`int(raw[0])`) passou de `ESBMC_TIMEOUT` a `CONFIRMED` com `ValueError`, que não é o
  defeito do gabarito. `0f099ccc2b47` e `ea8f3d26e5fe` continuam `ESBMC_TIMEOUT`: o log parcial já tinha o `IndexError`
  em `raw[1]` aos 180 s, mas o replay usou a string `"0<4"`, tirada do programa, e parou num `ValueError` antes da
  linha do bug (`other_failure`). A extração das strings do witness só roda após `not_reproduced`, então não rodou.
- **Leitura:** o timeout parcial recupera veredito, mas nos casos do bug oficial o gargalo é obter a string concreta
  do witness; o contraexemplo do ESBMC não mostra o valor de `nondet_str` (#9091, fechada como "not planned").

## Catálogo `possiveis_problemas` e obstáculos PGENE601 no master `0945ac9` (03/11)

- **Binário:** master `0945ac9` (o mais recente no GitHub em 03/11), compilado pelo Codex em `/tmp/esbmc-master-0945ac9`.
- **Comandos:** `docs/projeto/possiveis_problemas/rodar.sh /tmp/esbmc-master-0945ac9/build/src/esbmc/esbmc
  "--no-pointer-check --no-align-check"` (5 min 30 s) e `artifacts/pgene601/melhorias-2026-11-03/recheck_esbmc_master.py`
  (13 harnesses de obstáculo, 60 s cada). Saídas em `artifacts/esbmc-master-0945ac9-2026-11-03/` e
  `artifacts/pgene601/melhorias-2026-11-03/esbmc-master-0945ac9/`.
- **Catálogo:** 54, 55 e 59 corrigidos (conferido com `assert` do valor certo e do trocado) e retirados, com os
  rascunhos; o 55 tinha sido reportado por outra pessoa na #9329. Os outros 21 têm o mesmo resultado de 27/10.
- **Obstáculos PGENE601, ainda falhando no master:** 5 SIGSEGV em `cps_mavproxy_1032`, reduzidos ao reprodutor 67
  (parâmetro de método sem anotação, chamado por `self.g(...)`, em `int(tnow - 1.5)`; o `time.time()` do caso real
  não é necessário). Sem contorno genérico: o harness teria de inferir o tipo do parâmetro de um método auxiliar,
  então vira rascunho de issue. `%` com precisão e operando não constante (`"%.1f" % x`; `"%f" % x` e
  `"%.1f" % 2.5` funcionam): `f"{x:.1f}"` funciona, mas o contorno exige provar que o operando é numérico, e nos
  dois casos MAVProxy os operandos vêm de stubs e subscritos. Tupla opcional (`Optional[tuple[float, float]]`
  anotado e elemento comparado): sem a anotação o ESBMC dá o veredito certo, conferido por mutação.
- **Modelo de `time.time()`:** devolve 0.0, 1.0, 2.0... em sequência (`models/time.py`); código que depende do
  valor do relógio só é explorado com tempo perto de zero.
- **Issues abertas em 03/11, aprovadas por Fernanda:** #9835 (47/46, `len` sem `__len__`), #9836 (56, falso negativo),
  #9837 (60), #9838 (61/62, `or` com atributo inexistente, falso negativo), #9839 (63, segfault), #9840 (64, lambda
  em método), #9841 (67, SIGSEGV de `cps_mavproxy_1032`), #9842 (68, `%.1f`), #9843 (69, `Optional[tuple]`, que
  substitui o rascunho do Codex). O reproducer de cada rascunho foi rodado no `0945ac9` antes de postar; as
  variações descritas nos rascunhos antigos foram medidas no `4a356e33eb`. 65 e 66 ficaram sem issue: têm contorno.

## Pipeline: melhorias de 03/11 (commits `be9a846`, `b5b7226`, `176ecb9`, `61d1c60`)

- **Timeout parcial** (`be9a846`): contraexemplo de exceção impresso antes do timeout vira `CONFIRMED` só com
  reprodução no CPython; SIGSEGV do ESBMC é erro da ferramenta, não erro reparável.
- **Erro do `claude -p`** (`b5b7226`): a mensagem de falha passa a trazer o motivo que o CLI grava no JSON do stdout.
  As 103 `PIPELINE_ERROR` da rodada Claude de 03/11 não tinham motivo registrado.
- **Witness por propriedade** (`176ecb9`): após `not_reproduced` ou `other_failure` com `nondet_str`, uma segunda
  extração com `--multi-property`. Nos dois programas GPS do bug oficial, a extração de uma propriedade deu
  `' \n..'` e `'\x08\x0e\x0f\x01'` (param no `ValueError` de `int(raw[0])`); a de todas as propriedades deu
  `"\t8\n"`, que leva ao `IndexError` em `raw[1]`. A rodada com o pipeline completo ainda não foi feita.
- **Parâmetro reatribuído** (`61d1c60`): regra `compat_rebound_parameter` para o 65 (`av_real_01`), com dois
  probes; no `d520a903ae` e no `0945ac9` os dois dão "recusa", então a regra fica ligada.
- Suíte: 1428 testes passando antes dos commits.

## Melhorias de 04 e 05/11 (25 itens, antes do novo congelamento)

- **Data:** 04 e 05/11/2026. **Base:** `dc64068` (branch `feat/harness-de-agente`). Feitas por agentes de IA
  (Claude) em cinco lotes, em worktrees isolados, e juntadas no checkout principal em 05/11; os commits deste
  registro são os que vêm logo depois de `dc64068`.
- **Lista e lotes:** `docs/historico/planejamento/PLANO_2026-10-19.md`, seção "Melhorias encontradas em 04/11". O que cada
  item mudou, os testes e as medições (com comando) estão em `docs/experimentos/melhorias_2026-11-04/lote_{A..E}.md`.
- **Medições:** só no ESBMC congelado `d520a903ae` e sem LLM paga. Destaques: parar no limite da assinatura
  (código de saída 3, retomável); guarda de atributo `None` mantida porque sem ela 3 confirmações se perdem
  (lote C); 23 hipóteses com falha em outra linha da mesma função em `final-2026-10-17`, cobrindo 19 bugs
  (lote E, contagem à parte, métrica principal igual: 12); `async def` de módulo verificada com `asyncio.run`
  (lote B, item 17b).
- **Fora:** itens 4 (57, 61/62) e 10 sem contorno que preserve o corpo no d520 (61/62 e o `Optional[tuple]`
  foram corrigidos no ESBMC master, #9838 e #9843); item 12 sem veredito novo medido (máquina carregada).
- **Efeito em rodadas antigas:** o fingerprint novo (lote E e `--heal`) recusa o `--resume` de checkpoints
  feitos antes, entre eles `artifacts/pgene601/codex-2026-11-03` (ainda `running`).
- **Suíte:** ver o resultado no fim da sessão de 05/11 (registrado no commit).

## Lições automáticas no caderno de reparos (05/11)

- **Decisão de Fernanda (05/11):** toda lição nova entra no caderno de reparos
  (`src/research_pipeline/verify/skills/reparos-aprendidos/SKILL.md`) sozinha, sem esperar aprovação. Vale para
  os modos `hybrid` e `scan` do `src/main.py`: no motor, quando um reparo do self-healing faz o ESBMC chegar a um
  veredito num programa que ele recusava; no agente do scan, quando uma rodada recusada é seguida de uma que chega
  a veredito. Os filtros são os mesmos do `scripts/v2_repair_candidates.py`: não entra caso `STUB_INDUCED`, caso
  em que o teste diferencial deu `alterada`, harness com o corpo da função alvo diferente do original, nem reparo
  que simplificou o corpo da função alvo.
- **O que fica registrado em cada lição automática:** origem `automatica`, a mensagem de erro do ESBMC que o
  reparo resolveu, a mudança em forma de diff, o caso (id da hipótese e rodada), a pasta de saída da rodada, a
  data e uma chave. A mesma mudança para o mesmo erro (sem contar números de linha e caminhos) não entra duas
  vezes.
- **Para desligar:** `--no-auto-lessons` mantém o caderno fixo. A opção entra na impressão digital da rodada, então
  um `--resume` nunca mistura os dois modos.
- **Cuidado ao comparar resultados:** agora o resultado depende da ordem dos casos, porque um caso pode usar uma
  lição aprendida num caso anterior da mesma rodada (ou de uma rodada anterior). Todo experimento deve informar o
  `notebook_version` (gravado em cada caso, é a versão do caderno que aquele caso leu) e a ordem em que os casos
  rodaram. Para medir sem esse efeito, use `--no-auto-lessons`.

## Conferência de "função alvo mantida" menos rígida (05/11)

- **Decisão de Fernanda (05/11):** a conferência de que o harness manteve a função alvo igual ao original era
  rígida demais (qualquer diferença na árvore do código contava como "corpo alterado"). Ela passa a aceitar só
  diferenças que comprovadamente não mudam o que o código faz no caminho do bug. Feito por um agente de IA
  (Claude) no checkout principal, sem commit, sem ESBMC e sem LLM paga.
- **Onde:** um só normalizador em `src/research_pipeline/verify/preservation.py`, usado pela validação do motor
  (`validation.target_preserved`, também usado por `scripts/check_preserved.py`), pelo braço do agente
  (`target_preserved` do resultado, que alimenta `UNVALIDATED`/`CONFIRMED_SIMPLIFIED` e as lições via
  `teaches_repair`), pela checagem da função de entrada de alvo aninhado, pelo aviso `body_changed` das rodadas
  do agente, pela checagem de patch do self-healing e pelas chaves de alinhamento do teste diferencial.
- **Agora aceito:** (1) anotações de tipo em parâmetros, retorno e variáveis locais (`x: int = 0` vale como
  `x = 0`; `x: int` sozinho só some se `x` já recebe valor na função, porque sozinho ele tornaria `x` local);
  (2) docstrings, também de funções e classes internas; (3) `pass` ao lado de outros comandos; (4) troca
  consistente de nome de variável local (uma troca um para um em cada escopo, inclusive variáveis de list
  comprehension e de closures); (5) as reescritas do catálogo `compat.py`, aplicadas ao original antes de
  comparar; (6) as trocas que o fatiador faz por construção ao colocar stubs: `lib.f(a).x` virando
  `lib.f__x(a)`, `lib.f(*a)` virando `lib.f(_star0=a)`, `compat_str` virando `str` quando o módulo só importa
  `compat_str`, e `import` dentro da função removido quando o harness define aquele nome no nível do módulo.
- **Continua recusado:** comando removido, acrescentado ou fora de ordem; condição, operador, constante ou limite
  de laço trocado; `raise` ou `assert` removido; chamada trocada por valor; guarda ou `__ESBMC_assume` novo
  dentro da função; troca de nome que junta duas variáveis numa só, que usa um nome global já lido, que troca
  nome de parâmetro, ou em função que usa `locals()`, `vars()`, `eval`, `exec`, `globals()`, `dir()`, `global`,
  `nonlocal`, `match` ou classe interna.
- **Casos ambíguos, deixados recusados para Fernanda decidir:** anotações em função interna com decorador (o
  decorador pode ler as anotações; 2 casos de `_period_array_cmp`); anotações em corpo de classe interna
  (dataclass usa); `import` dentro de `try`; a mesma variável reaproveitada em vários laços e renomeada só em
  alguns (não é troca um para um; casos de `Network.from_config`); `yield from` reescrito como laço; `'%s' % x`
  reescrito à mão como `'' + x` sem prova de que `x` é texto (2 casos); `compat_str` trocado por `str` em módulo
  que define `compat_str` num `try` de Python 2.
- **Medição antes e depois (sem ESBMC, só a conferência, nos programas guardados em `artifacts/`):**
  - braço do agente: 73 harnesses recusados antes, 52 depois (21 passaram a ser aceitos; em 8 dos 52 a
    função alvo não foi encontrada). Os 21 aceitos: 7 só anotações, 1 só docstring interna, 6 só `import` interno virando
    stub, 5 combinações de anotações, docstrings e `import`, 2 regra `compat_rebound_parameter` com troca de nome
    (`cli_bool_option`, nas rodadas s6-s2-base e s6-s2-grafo). Entre os 44 que seguem recusados com a função
    presente, as diferenças mais comuns são: comando acrescentado (17 casos), comando removido (14), valor ou
    chamada trocado por constante (14), troca de nome que não é um para um (11), desempacotamento de tupla
    dividido em vários comandos (8), condição trocada (7), mensagem de exceção trocada (6), `raise`/`assert`
    removido (6), argumentos `*args`/`**kwargs` removidos de chamada (6). Um caso pode ter várias.
  - motor (programas de replay das rodadas V2): 86 recusados antes, 6 depois. Os 80 aceitos: 38 por `import`
    interno virando stub, 22 por `np.finfo(float).tiny` virando `np.finfo__tiny(float)`, 16 por `compat_str`
    virando `str`, 4 por `*args` nomeado como `_star0`. Os 6 que seguem recusados ganharam guarda ou `try`
    novo dentro da função (`cli_bool_option` 2, `url_concat` 1, `HashExpander.do` 2, `get_new_command` 1).
  - nenhum caso aceito antes passou a ser recusado (243 do agente e 849 do motor).
- **Conferência à mão de 3 aceitos:** `LinuxHardware.get_cpu_facts` (`dc76a7e3d21a`, só anotações), linha do bug
  `sockets[physid] = int(val)` igual, dentro das mesmas guardas (`for line in get_file_lines(...)`,
  `elif key == 'physical id'` etc.); `Network.from_config` (`8e58760d102e`, docstrings e `import` interno),
  `raise ValueError('Improperly formatted model config.')` igual, dentro de `for input_data in node_data` e dos
  mesmos `if len(input_data) == 3` / `elif == 4`; `cli_bool_option` (`91c7494248a2`), `param = params.get(param)`
  virou `value = params.get(param)` e todos os usos seguintes trocaram junto, `assert isinstance(..., bool)` e os
  dois `return` iguais. No motor, `nonsingular` muda só a linha `np.finfo(float).tiny`, que vira o stub do
  fatiador.
- **Comando:**
  `git archive 3eee7a1 src | tar -x -C <pasta>` e então
  `.venv/bin/python scripts/v2_preservation_recount.py --src <pasta>/src` (antes) e
  `.venv/bin/python scripts/v2_preservation_recount.py` (depois).
- **Testes:** `tests/test_verify_preservation.py` (um teste aceito por categoria aceita e um recusado por
  categoria recusada); cada teste falha em pelo menos uma de 24 mutações do normalizador.
- **Atenção ao comparar com rodadas antigas:** `target_preserved` guardado nos JSONs antigos foi calculado com a
  regra rígida; reler com a regra nova pode mudar `UNVALIDATED` ou `CONFIRMED_SIMPLIFIED` desses casos.

## Congelamento c (05/11): versão que vale para os experimentos

- **Tag:** `v2-congelado-2026-11c`. Substitui a `v2-congelado-2026-11b`: entraram as 25 melhorias de 04 e 05/11,
  as lições automáticas do caderno de reparos, a conferência de "função alvo mantida" menos rígida e o tratamento
  das chamadas inválidas no pytest gerado pelo ESBMC (último commit de código: `428454f`).
- **ESBMC:** master `451f54cab68f22261aad0f53ea8236261d8384a5`, `~/esbmc-master/build-bw`, 8.6.0 (o master
  remoto estava nesse commit em 05/11). Já inclui as correções das issues #9835, #9836, #9838 e #9840 a #9843.
  O binário anterior está em `~/esbmc-bin/esbmc-d520a903ae`.
- **Testes:** 1599 passando, em seis pedaços (230, 233, 211, 381, 160 e 384).
- **Catálogo `possiveis_problemas`:** `rodar.sh` neste ESBMC deu o mesmo resultado descrito no README do
  catálogo; nenhum reprodutor passou a dar o resultado esperado.
- **Atenção:** com as lições automáticas, cada rodada pode acrescentar regras em
  `verify/skills/reparos-aprendidos/SKILL.md`, e o resultado de um caso passa a depender dos casos rodados antes.
- **Próximas rodadas:** disciplina PGENE601 (47 bugs, prazo 08/12), item 14 (bug semeado), smells no PySmell
  (200 candidatos).

## Extensão em inglês e sem `/self-healing` (05/11), sem rodada

- **Decisão da Fernanda:** o self-healing fica só dentro do fluxo (padrão `--heal error+kb` no pipeline; no
  `/verify-repo`, o agente corrige o harness pela mensagem do ESBMC e grava as lições no caderno), sem comando
  separado. O comando `/self-healing` saiu de `extension/commands/`; `scripts/add_repair.py` e
  `scripts/check_preserved.py` continuam para aprovar uma lição à mão.
- **Inglês:** `/verificar-repo` virou `/verify-repo` e o README da extensão foi traduzido. Não muda o pipeline
  congelado (a extensão só chama `src/main.py`); `tests/test_extension_command.py` passa.

## PGENE601 no congelamento c (05/11 e 06/11)

- **Rodada perdida (`artifacts/pgene601/congelado-c-2026-11-05`):** a detecção dos 47 bugs terminou (123 hipóteses),
  mas a pasta `~/esbmc-master/build-bw` foi apagada por volta das 22h22 de 05/11 (causa desconhecida). As 123
  verificações saíram sem ESBMC (105 `ESBMC_ERROR` "ESBMC não encontrado no PATH"). Resultado inválido; a pasta
  fica como registro.
- **Rodada nova (`artifacts/pgene601/congelado-c-2026-11-06`, terminou às 22h38 de 06/11):** pipeline `d553e97` (código do
  congelamento c), ESBMC master `39590bbd26` recompilado em `build-bw` (Bitwuzla e Z3). Detecção copiada do
  checkpoint de 05/11, sem os vereditos; refaz só a verificação. Comando: `bash run.sh` da pasta.
- **A melhorar depois:** o pipeline seguiu com o ESBMC ausente (sonda "unavailable: FileNotFoundError") em vez
  de parar no início.
- **Resultado (123 hipóteses, 47 bugs do gabarito):** ESBMC deu veredito em 28 de 120 e **confirmou 9**; 92 ficaram
  só com a opinião do LLM, por limite do ESBMC com a linguagem (22), contexto do harness (16), especificação do LLM
  (12), falha interna do ESBMC (7), tempo (5), laços (2) e outros (28). Os 9 confirmados caem em 8 dos 47 casos,
  nenhum fora da função com bug; pela expressão equivalente, 5 dos 47 bugs foram confirmados. A detecção sozinha
  achou a expressão equivalente em 38 dos 47 (recall 80,9%), com 96 hipóteses a mais (precisão 28,4%).
  Funil: 38 detectados, 5 confirmados pelo ESBMC.
- **O que a rodada não mostra:** quantos dos 42 bugs restantes seriam confirmados com harness melhor. Os motivos de
  parada acima são a lista de trabalho das melhorias (`%u` no `compat_percent_format`, classe repetida no
  `external_chains_flattened`, outros em triagem).
- **Cuidado de leitura:** o notebook desligou uma vez (retomada pelo checkpoint) e a assinatura bateu o limite
  algumas vezes. A retomada pelo checkpoint refaz só o que parou com erro de pipeline (não conferi caso a caso).

## Ajustes de 07/11 e rodada dos 47 (PGENE601)

- **O que mudou no pipeline (sem commit, diff em `artifacts/pgene601/ajustes-2026-11-07/pipeline_sem_commit.diff`):**
  1. `compat_percent_format` aceita `%u` (igual a `%d`). Teste novo em `tests/test_verify_compat_boundary.py` (falhava antes).
  2. Constante de namespace externo (`lib.CONST`) passa a ser campo de uma instância criada no módulo (`six: _ns_six = _ns_six()`).
     Motivo, medido em 07/11 com programas mínimos: o ESBMC não lê atributo de classe pelo nome da classe dentro de método
     (`Variable 'C@M' is not defined in function 'mode'`); em função solta funciona. A classe repetida do `mavutil_mavlink`
     vinha do self-healing (uma cópia por rodada) e não era a causa. Contorno, sem issue (decisão dela).
  3. Passo de revisão de hipóteses, **desligado por padrão** (`--review-threshold NOTA`): um segundo LLM dá nota de 0 a 10
     a cada hipótese; abaixo do corte ela não vai à especificação nem ao ESBMC. Erro do revisor mantém a hipótese. Notas e
     decisão ficam no checkpoint (retomada não repete chamadas); descartadas vão a `review_dropped` no relatório.
     Plano: `docs/desenho/planos/2026-11-07-passo-de-revisao-de-hipoteses.md`. Ainda sem corte escolhido e sem medição.
  4. Ferramentas: `scripts/calibrate_review.py` (corte mais alto que não perde nenhum bug conhecido, divisão por projeto),
     `scripts/make_review_sample.py` (100 bugs da V2 de projetos fora da disciplina; testado, não rodado),
     `scripts/compare_runs.py` (comparação de duas rodadas).
  Testes: 1609 passam em seis pedaços; 12 falhavam por causa do `SKILL.md` com as lições da rodada de 06/11 (voltei o
  caderno ao commit para esta rodada; a cópia com as lições está na pasta da rodada).
- **Por que o corte ainda não existe:** a literatura consultada (ZeroFalse, arXiv 2510.02534; Wagner et al., arXiv 2506.16899;
  RepoAudit, arXiv 2501.18160, todos preprints/ICML, conferidos em 07/11 pelas páginas do arXiv e PDFs, sem Crossref) é toda em
  Java ou C/C++ e nenhuma mede quantos bugs verdadeiros o filtro derruba. O corte vem de dados nossos (Tarefa 4 do plano).
- **Rodada `artifacts/pgene601/ajustes-2026-11-07`:** os 47 bugs, pipeline `d553e97` + alterações acima, ESBMC master
  `822227ff96` (8.6.0, Bitwuzla e Z3), A1+A2, `claude_cli` (`claude-sonnet-5-5`), self-healing ligado, **caderno de reparos do
  commit** (sem as lições de 06/11, para os 47 seguirem como teste fora da amostra), sem passo de revisão. Detecção copiada de
  `congelado-c-2026-11-06` (impressão digital igual); refaz só a verificação. Comando: `bash run.sh` da pasta. O resumo
  comparativo com 06/11 é gerado ao fim em `resumo.md` (`scripts/compare_runs.py`).
- **Comparabilidade:** o ESBMC mudou (`39590bbd26` para `822227ff96`, 55 commits) junto com as correções do pipeline; uma
  diferença de veredito não separa as duas causas.

## PGENE601, rodada final dos 47 (08/11/2026, sem tag)

- **Pergunta:** quantos dos 47 bugs o pipeline confirma depois dos consertos de 08/11, com o pipeline e o ESBMC fixos?
- **Congelamento sem tag (decisão da Fernanda):** pipeline no commit `8579920` da branch `feat/harness-de-agente` (enviada ao GitHub); ESBMC master `95f025adf4` (8.6.0, compilado em 08/11, `~/esbmc-master/build-bw`); caderno de reparos do commit, sem lições automáticas.
- **Comando:** `bash artifacts/pgene601/rodada-final-2026-11-08/run.sh` (A1+A2, `claude_cli`, `--bound 5 --timeout 180`, self-healing ligado). Retoma sozinho após o limite da assinatura (espera de 10 minutos). No fim gera `resumo.md`, `funil.txt` e `tabela.md` na pasta.
- **Comparação:** com a rodada de 06/11 (`congelado-c-2026-11-06`), a única fora da amostra.
- **Aviso de método:** os consertos desta rodada vieram de erros achados nesses mesmos 47, então ela mede o pipeline depois de uma análise de erros, não um teste fora da amostra. A rodada parcial de 08/11 (`rodada-2026-11-08`, 41 veredictos) foi parada por falta dos últimos consertos e não conta.
- **Resultado (fechou em 09/11, 03:49):** pasta `artifacts/pgene601/rodada-final-2026-11-08`.
  - Bugs confirmados pelo ESBMC, de 47: **9 pela expressão e 14 pela função** (06/11: 5 e 8).
  - Funil: 36 de 47 com hipótese certa (06/11: 38); dos 36, 9 chegam a CONFIRMED.
  - Subiram: dronekit_890, gps_126, pymodbus_2980, ros2cli_1112. Já estavam: blinka_434, gpiozero_716, paho_118, pythoncan_1293, simpleio_43.
  - Por hipótese (06/11 → agora): CONFIRMED 9→17, UNVALIDATED 9→3, SPEC_FAILED 14→3, ESBMC_TIMEOUT 6→8, LLM_ONLY 69→73 (parte dos SPEC_FAILED parou aqui), OTHER_FAILURE 3, ESBMC_MISSED 3→2, ESBMC_ERROR 4→2.
  - Ainda parados: 18 bugs em LLM_ONLY, 11 sem hipótese certa (opcua_1955, pyserial_149, mavproxy_1032/881/1572, opcua_1826/671, ros2cli_1026/646, udsoncan_198, pythoncan_713), 2 timeouts (gps_127, pymavlink_1217), 2 ESBMC_ERROR (ros2cli_370, pythoncan_1599).
  - Tempo somado por hipótese: 2,6 h → 3,6 h.
  - Limite do método: os consertos vieram dos mesmos 47, então o ganho não é fora da amostra. Só a rodada de 06/11 vale para isso.
  - A fazer depois: bound decidido pela LLM e ajuste do timeout do ESBMC (pedido dela em 09/11).

## PGENE601, scan do pyserial (09/11/2026, em andamento)

- **Pergunta:** o modo scan acha bugs em um repositório inteiro da disciplina, sem versão corrigida?
- **Alvo:** pyserial (clone raso em `~/alvos/pyserial`), 20 funções do topo da lista de 346 elegíveis. Simulação sem LLM em `artifacts/scan_pyserial_simulacao`.
- **Comando:** `main.py --mode scan --input ~/alvos/pyserial --scan-limit 20 --backend claude_cli --model claude-sonnet-5-5 --bound 5 --timeout 180 --yes` (ESBMC `95f025adf4`, pipeline no commit `a347d3d`).
- **Pasta:** `artifacts/scan_pyserial_2026-11-08` (log em `artifacts/scan_pyserial_2026-11-08.log`).
- **Estado:** parou no limite de 5 horas da assinatura (renova 06:50); retomada com `--resume`. Resultado a preencher quando fechar.

## Preparo dos alvos da Amazon (09/11/2026, sem LLM, nada rodado)

Clones rasos em `~/alvos/` (commit entre parênteses). Grafo de chamadas, PageRank e smells de arquitetura rodaram sem erro nos quatro (menos de 2 s cada):

| Repositório | Funções | Chamadas resolvidas | Smells de arquitetura | Feature Envy |
|---|---|---|---|---|
| pymodbus (referência) | 705 | 813 de 2636 | 21 | 16 |
| aws-secrets-manager-rotation-lambdas (`aeffffa`) | 329 | 619 de 2650 | 0 | 6 |
| aws-glue-samples (`406ae64`) | 294 | 417 de 3093 | 0 | 32 |
| aws-cost-explorer-report (`fbb04e0`) | 7 | 23 de 169 | 0 | 0 |

Só cerca de 1/4 das chamadas resolve dentro do repo: o resto vai a bibliotecas (boto3 etc.), então o harness precisará de stubs. Primeiro alvo sugerido: `aws-secrets-manager-rotation-lambdas` (pequeno, segurança, usado por muita gente). `run.sh` pronto em `artifacts/scan_aws_secrets_rotation_PREPARADO/` (40 funções por PageRank), não executado.

## Rodada completa dos 47, 09/11/2026 (pipeline com regras novas)

- **Pasta:** `artifacts/pgene601/rodada-final-2026-11-09/` (`run.sh`, `resumo.md`, `funil.txt`, `tabela.md`). Pipeline do commit em `commit.txt` mais alterações não commitadas (`pipeline_alteracoes.patch`); ESBMC `b76980aaa0`; A1+A2, `claude-sonnet-5-5`, bound 5, timeout 180, self-healing ligado, caderno de reparos limpo. Terminou 22:49 (parou no limite da assinatura às 17:17 e retomou do checkpoint).
- **Resultado:** 37 de 47 com hipótese certa (antes 36). **9 confirmados pela expressão e 14 pela função, os mesmos números da rodada de 08/11.** Os melhoramentos de 09/11 (`compat_bytearray`, bound menor após timeout, stub que substitui função) **não aumentaram os confirmados**.
- **O que mudou de lugar:** LLM_ONLY por bug caiu de 18 para 16. cantools_804 e pythoncan_225 saíram de LLM_ONLY para UNVALIDATED (o ESBMC agora alcança um veredito, mas o CPython não reproduz), pymodbus_2977 foi para NOT_CONFIRMED, pyserial_149 entrou como CONFIRMED. Em compensação dronekit_890 passou de CONFIRMED para UNVALIDATED. Por hipótese: UNVALIDATED de 3 para 14, LLM_ONLY de 73 para 54.
- **Tempo:** 4,8 h somadas de verificação (antes 3,6 h): mais lento, por causa da escada com bound menor.
- **Bloqueios que ficaram (LLM_ONLY, 16 bugs):** `str %` não constante, `symbolic_type_excp`, atributo `_sock`, elemento de contêiner sem classe, desempacotar. piouart_6 continua em `bytearray` porque o `n` é parâmetro reatribuído e a regra não dispara.
- **Aviso de método:** não é fora da amostra; os consertos vêm de erros desses mesmos 47 (vale a rodada de 06/11).

### Replay com um subconjunto seguro de `os`

**Mudança de critério:** o replay em CPython agora pode servir como evidência para harnesses que leem `os.getenv`,
`os.environ` e funções de caminho permitidas. O ambiente entregue ao replay é vazio, `os.environ` não aceita escrita,
e ações como `os.system` e `os.remove` continuam recusadas. Isso amplia os harnesses que podem ser validados; não
libera operações do sistema operacional. A mudança deve ser descrita no artigo.

Os testes focados passaram: 26 de sandbox e replay e 1 teste de integração de coroutine com ESBMC. A suíte completa
terminou com 1.650 aprovados, 1 ignorado e as mesmas 13 falhas da linha de base. A rodada dos 47 e a medição de
`pyspartn_4` e `mavproxy_741` ainda não foram executadas; a autora fará essas medições com as flags de 09/11 acima.

### `cantools_804`: equivalência de exceções avaliada

A mudança de critério proposta para tratar `AttributeError` do ESBMC como equivalente ao `UnboundLocalError` do
CPython não foi adotada. O ESBMC aponta a linha 63 (`database.messages`), mas o replay falha na linha 73 (`if
signals:`). Como os pontos não coincidem, não há mudança de critério para declarar no artigo neste caso.

### Investigação do replay nos três casos UNVALIDATED

Em `pythoncan_225`, confirmado defeito nosso: o método alvo é gerador e o driver do replay descartava o objeto
gerador sem consumir seu corpo. O driver do replay agora consome geradores. Um teste mínimo reproduzia a omissão antes
e confirma a exceção depois. Isto não prova ainda que o erro apontado pela hipótese original seja reproduzido.
Em `pyserial_149`, o witness salvo tem lista aninhada sem extração para sementes e o harness contém nomes gerados de
`serial` sobrepostos; causa exata não confirmada, sem alteração específica. Em `dronekit_890`, reprodutor pequeno indica
diferença do modelo de comparação do ESBMC com CPython; defeito nosso não confirmado. Nenhum dos três foi medido no
pipeline após a análise.

A correção do driver para geradores passou no teste mínimo. A suíte completa terminou com 1.651 aprovados,
1 ignorado e 13 falhas, as mesmas categorias da linha de base: 12 pelo caderno de reparos já preenchido e uma pela
tentativa de escrita do cache fora do espaço permitido.

### `piouart_6`: tipo do parâmetro antes da reatribuição

Confirmado que `n` tem tipo `int` na especificação, alimenta `bytearray(n)` antes de ser reatribuído por
`self.readinto(buf)`, e a regra deixava de reconhecê-lo por causa da reatribuição posterior. Corrigi a análise por
ponto de uso. O teste focado de compatibilidade passou com 61 testes. A medição do bug no pipeline fica pendente;
`array.array(n)` no outro ramo ainda pode ser recusado.

Depois de manter as proteções para `import`, `match` e definição local, 113 testes focados passaram. A suíte completa
terminou com 1.652 aprovados, 1 ignorado e as mesmas 13 falhas da linha de base.

### `mavproxy_1380` e `mavproxy_1447`: formatação `%`

Passo 0: `%u` com inteiro simbólico e `%.1f` com `Optional[float]` sob guarda reproduzem a recusa em reprodutores
pequenos. O ESBMC aceita `%.Nf` para float comum, inclusive lido por subscript. A causa observada é suporte parcial
às conversões dinâmicas, não uma regressão confirmada; não achei relação com a #8672. Não alterei o pipeline nem
abri issue. A suíte completa ao fim deste item está pendente.

A suíte completa terminou com 1.652 aprovados, 1 ignorado e as mesmas 13 falhas da linha de base.

### `opcua_1131`, `pymavlink_1217` e `cantools_595`: tipos de elementos

Leitura dos harnesses da rodada: no OPC UA, as listas de valores e eventos ainda têm elemento `_Opaque`, mesmo com
`_HistEvent` declarado; uma proposta com `DataValue` não foi preservada no programa gerado. No pymavlink, o tipo
`object` em `messages[mtype]` causa a recusa, e uma tentativa com classe `_Msg` removeu esse erro, mas o driver ainda
cria um mapa com elemento `_Opaque`. No cantools, a recusa é outra (`.attrib.get()`); o harness declara
`ArxmlElement` e `ArxmlAttrib`, mas a resolução do receiver ainda falha. Não há causa comum confirmada. Não alterei
código nem acrescentei teste. A suíte completa ao fim deste item está pendente.

A suíte completa terminou com 1.652 aprovados, 1 ignorado e as mesmas 13 falhas da linha de base.

## Manutenção, limites conhecidos (10/11/2026)

Execução local dos reprodutores de `docs/projeto/possiveis_problemas/`, sem LLM, com ESBMC 8.6.0 do checkout `7c91b097bf9cf31c8b2cd35357e69f367ba9e1cc`, `ulimit -c 0` e limite de 300 segundos por arquivo. Logs e primeira base em `/mnt/e/manutencao_limites_2026-11-10/`. A base original classificou `75_staticmethod_dict_aninhado_irep2.py` incorretamente por causa do nome do arquivo; `resultados_corrigidos.json` e `baseline_corrigida.json` preservam a correção após conferir `VERIFICATION SUCCESSFUL` no log. Os arquivos originais foram mantidos. Os detalhes de propriedades na base foram registrados antes do ajuste que extrai o texto da propriedade e podem exigir consulta aos logs.

Comparação com a tabela histórica do master `822227ff96` em `docs/projeto/possiveis_problemas/README.md`: os casos `20_kwargs.py` e `24_numpy_shape_parametro.py` mantiveram as mensagens de recusa; `31_strip_split_laco.py` terminou por tempo, enquanto a tabela histórica registra apenas asserções de unwinding. Os cinco casos `60`, `63`, `70`, `71` e `72` registraram `SUCCESSFUL`. Isso é uma mudança observada sob outra versão, não prova automática de correção.

Adaptações da Tarefa 1: `Runner` é um tipo de função e a execução reutiliza `run_esbmc_direct`; sinais adicionais de crash são tratados no módulo de manutenção porque `_CRASH` não cobre literalmente `ESBMC caught SIGSEGV`. A base é gravada no disco E nesta rodada, em vez do caminho no plano, para respeitar os caminhos autorizados. O comando e a impressão digital completos ficam para a Tarefa 6.

## Manutenção, triagem de recusas (10/11/2026)

A base permanente dos limites foi regenerada com o extrator corrigido a partir dos logs da rodada anterior, sem executar novamente o ESBMC. Ela está em `docs/projeto/possiveis_problemas/baseline.json`; a cópia `baseline_corrigida.json` no disco E foi atualizada. A identidade do ESBMC da medição original foi preservada.

Teste local da triagem sobre `artifacts/scan_pyserial_2026-11-10/scan_report.json` e `/mnt/e/scan_amazon/cost-explorer_2026-11-10/scan_report.json`, sem LLM e sem busca externa. A mensagem de subscript sem tipo conhecido reúne seis hipóteses `Serial.from_url` em quatro arquivos do pyserial, numa assinatura. Os relatórios não informam o modelo em `config.model`, então a triagem os separa por arquivo. O plano mencionava cinco casos; os dados mostram seis hipóteses. `limit_group` classifica essa mensagem específica como `other`, por isso a triagem reconhece também a recusa explícita do ESBMC.

O registro inicial de assinaturas está em `src/research_pipeline/maintenance/registry.json`, inicialmente vazio. Esse caminho respeita a restrição de arquivos autorizados para a implementação; o plano previa `docs/projeto/possiveis_problemas/registro.json`. A busca de possíveis issues é uma função injetável e não foi executada nesta rodada.

## Manutenção, tempos registrados (10/11/2026)

A coleta de tempos foi exercitada localmente com os relatórios já gravados de pyserial e `glue_haiku_lote1`, sem LLM e sem nova varredura. Os arquivos consultados foram `artifacts/scan_pyserial_2026-11-10/scan_report.json` e `/mnt/e/scan_amazon/glue_haiku_lote1/scan_report.json`.

Nos relatórios examinados, `results[].seconds` é o tempo total da hipótese; `attempts[].unwind` registra o limite da tentativa quando disponível, mas não encontrei `seconds` por tentativa. Por isso a coleta não atribui o tempo total a cada tentativa e marca o tempo individual como ausente. No relatório de pyserial, as 77 linhas coletadas ficaram sem tempo individual e 7 sem limite; no de Glue, as 36 linhas ficaram sem tempo individual e 1 sem limite. A taxa de timeout usa os estados registrados das tentativas com limite e estado disponíveis. Esses registros não demonstram que cada execução interna ou repetição do ESBMC esteja representada separadamente; não servem, sozinhos, para concluir qual limite inicial escolher.

## Manutenção, quarentena de propostas (11/11/2026)

A implementação local da quarentena foi exercitada com diretórios temporários nos testes, sem LLM, sem portão e sem aplicar mudanças ao pipeline. Propostas exigem programa e origem com rodada e caso. Duplicatas da mesma espécie e evidência reutilizam o registro existente. Para lições que fornecem erro e diff, a chave é comparada com as lições aceitas do caderno; sem esses dois campos, essa comparação não é possível. O estado `aceita` em propostas de código exige informar `aprovada_por`; o nome é uma declaração registrada, sem autenticação de identidade. Alterar o estado não aplica código nem executa o portão.

O plano não especifica como passar `aprovada_por` a `set_status`; a função aceita esse campo como argumento opcional nomeado. O diretório da quarentena é informado pelo chamador; os testes não criaram `docs/projeto/quarentena/`, que estava fora dos caminhos autorizados para esta tarefa.

## Conferência local de self-learning e prompts (11/11/2026)

Foram examinados `verify/lessons.py`, `verify/healing.py`, `verify/agent_scan.py`, `prompts/system_prompt_v2.txt` e `llm/prompt_variants.py`, além dos testes existentes. O comando `pytest tests/test_prompt_variants.py tests/test_prompt_surface_consistency.py tests/test_print_detection_prompt.py tests/test_verify_auto_lesson_guard.py -q` passou com 50 testes. Isso verifica montagem, consistência e casos específicos de proteção, não mede a capacidade da LLM em bugs novos.

O self-learning existente escreve no caderno ativo quando `auto_lessons` está ligado; `--no-auto-lessons` o mantém fixo. Ele ainda não passa pelo novo portão. A proteção das rodadas do agente exige mensagem `ERROR:`, programas presentes e mudança entre eles. `teaches_repair` exclui algumas alterações e casos induzidos por stub, mas a ausência de evidência de preservação não é, por si, uma confirmação de preservação. Antes de ligar a aplicação automática ao fluxo real, é preciso registrar evidências completas e validar o portão.

O prompt base pede evidência de entrada e caminho; a variante A1, usada junto com A2 na rodada final registrada, pede que hipóteses sejam relatadas mesmo quando falta contexto. Isso é uma escolha existente de cobertura e triagem, não garantia de que o estado seja alcançável. O prompt também sugere inferir intenção a partir de nomes, o que pode ser insuficiente. Os testes locais não permitem afirmar que o prompt está adequado para todos os repositórios; uma avaliação de detecção exige casos e critérios definidos pela autora. Nenhuma chamada nova de LLM foi feita nessa conferência.

## Manutenção, comando e comparação (11/11/2026)

O comando `scripts/maintenance.py` reúne `limits`, `refusals`, `timing`, `proposals` e a comparação `gate`. Por padrão, grava JSON e Markdown em `/mnt/e/manutencao_AAAA-MM-DD/`, sem sobrescrever relatórios anteriores. Use `--output-dir` antes do subcomando para escolher outra pasta. O `gate` recebe evidências existentes com `--replay-dir`, `--suite-evidence` e `--baseline-suite`; sem evidências suficientes ele rejeita a comparação. Esses arquivos não são gerados automaticamente pelo subcomando neste estágio.

Foram executados `ulimit -c 0; TMPDIR=/mnt/e .venv/bin/python scripts/maintenance.py refusals /mnt/e/scan_amazon/*/scan_report.json` e, depois, o mesmo comando com `limits`. Os relatórios estão em `/mnt/e/manutencao_2026-11-11/`. O relatório `limits.json` mostra nenhuma mudança de categoria entre a base e os resultados observados. Por um erro da versão que o gerou, a mensagem textual diz que houve mudança; a lista de mudanças está vazia. O erro foi corrigido no código e testado, mas o relatório original foi preservado. O relatório de recusas registra busca de issues não realizada.

A suíte completa foi executada com `timeout 10m` e `ulimit -c 0`: 1.710 passaram, 1 ignorado e 12 falharam em `tests/test_verify_auto_lessons.py`, conforme `/mnt/e/manutencao_2026-11-11/pytest_suite_tmp.log`. As mesmas 12 falhas foram reproduzidas no arquivo de testes em uma cópia do commit HEAD, em `/mnt/e/manutencao_2026-11-11/pytest_head_auto_lessons.log`. A primeira tentativa de suíte com `TMPDIR=/mnt/e` falhou na captura do pytest antes de executar testes; a segunda usou o diretório temporário normal e gravou o log no E.

## Manutenção, lições em quarentena (11/11/2026)

Depois da conferência acima, o motor de self-healing e o agente do scan foram alterados para registrar novas lições em `<pasta-da-rodada>/quarentena/`, com programa, erro, alteração e origem. Eles não escrevem a lição nova no caderno ativo nesse momento. A impressão digital de retomada mudou para identificar a política de quarentena. O comando `maintenance.py auto <pasta-da-quarentena>` tenta avaliar propostas de lição ou código automaticamente, sem LLM; cada proposta usa uma cópia do repositório e só é aplicada se o portão aceitar. Propostas de outros tipos ainda não são aplicadas pelo comando.

A avaliação automática executa a suíte antes e depois com limite de 10 minutos, compara sondas e refaz as especificações sem LLM. Ela interrompe a aplicação se a reexecução anterior não reproduzir os bugs confirmados pela função registrados na referência. Como a rodada de 09/11 usou self-healing e outro commit do ESBMC, a equivalência com o replay sem LLM não está demonstrada. Até demonstrá-la, não se deve considerar a aplicação automática validada. A cópia de trabalho evita alterações diretas em arquivos de origem durante a avaliação, mas não constitui um isolamento de segurança do sistema operacional.

Ao terminar uma rodada compatível que tenha propostas pendentes, o pipeline tenta iniciar a manutenção em segundo plano. A aplicação continua condicionada ao portão. A descrição anterior sobre escrita direta no caderno registra o comportamento encontrado antes desta alteração.

Na validação posterior, o acesso ao disco E deixou de responder. Uma execução da suíte ficou aguardando o sistema de arquivos e não produziu resultado final verificável. Um teste específico confirmou que o pedido de interrupção da manutenção não espera indefinidamente quando o processo não termina. A validação completa e a reprodução da referência continuam pendentes; não se deve interpretar a implementação como validada de ponta a ponta.

Na revisão seguinte, um teste mostrou que o portão aceitava uma queda de testes aprovados quando não havia falhas novas. O portão passou a rejeitar também essa queda. Depois da correção, `pytest tests/test_maintenance_*.py -q --tb=short` passou com 88 testes. Os testes de execução e impressão digital simulam a presença e o espaço dos discos Windows, para não depender de montagens WSL durante verificações unitárias. Isso não substitui a execução real.

Fernanda informou depois que o SSD também trava no Windows. No WSL, a consulta à pasta de manutenção continuou bloqueada. Foi conferido que `~/esbmc-master/build-bw` é um link para `/mnt/e/esbmc-builds/esbmc-master-build-bw`, o que também impede executar esse build enquanto o disco não responder.

O agendamento automático foi corrigido para delegar a consulta da fila e a abertura do log a outro processo. Antes disso, essas operações podiam prender a rodada principal mesmo com a intenção de executar a manutenção em segundo plano. O teste novo falhou antes da correção e passou depois. Um teste com subprocesso real confirmou que o iniciador encerra sem executar manutenção quando a fila está vazia. A mensagem no terminal informa agora que a avaliação foi agendada; isso não comprova que ela começou ou terminou. A falha do disco ainda pode impedir o processo separado de avançar.

Após essa correção, `pytest tests/test_maintenance_*.py tests/test_verify_auto_lesson_guard.py tests/test_prompt_variants.py tests/test_prompt_surface_consistency.py tests/test_print_detection_prompt.py -q --tb=short` passou com 140 testes. A saída foi curta e conferida no terminal, sem gerar log grande em outro disco. A suíte completa e a reprodução da referência permanecem pendentes.

Na tentativa de restabelecer o disco, os eventos do Windows mostraram repetidos avisos do provedor `disk`, ID 153, sobre operações de entrada e saída repetidas no Disco 1. A consulta do volume E excedeu o tempo limite. A lista de dispositivos identificou um NVMe interno e um `Seagate Portable USB Device`; a associação deste último ao E é uma inferência baseada no disco externo informado por Fernanda, pois a consulta detalhada do volume não respondeu. Foi solicitado ao Windows, com elevação, o reinício somente desse dispositivo USB via `pnputil /restart-device`, sem forçar remoção nem reiniciar o computador. O log está em `C:\Users\ferna\AppData\Local\Temp\codex-recuperacao-e-20261111.log`. No momento deste registro, a ferramenta continuava em execução e a recuperação ainda não estava comprovada. Não foi executado reparo do sistema de arquivos nem formatação.

## Rodada dos 47 bugs da disciplina com o pipeline congelado (16/11/2026)

**Estado: iniciada em 16/11/2026.** Esta seção foi escrita e comitada antes de qualquer resultado, para que o resultado seja comparado com o que foi decidido.

- **Objetivo.** Medir o pipeline atual nos 47 bugs de `dataset/disciplina_pgene601`, no perfil `congelado`, com o ESBMC atualizado e a regra que encerra o reparo quando o erro não muda. É a primeira rodada completa depois das tags `v2-congelado-2026-11d` a `11f`. A rodada de ruído de 14/11 não vale: parou no limite de uso com 89 de 128 verificações.
- **Código.** Commit `f55cc5a` (tag `v2-congelado-2026-11f`). O script grava o `HEAD` e a versão do ESBMC em `commit.txt` dentro da pasta da rodada.
- **ESBMC.** Master `de72a905e0` (16/11/2026), build Bitwuzla em `~/esbmc-master/build-bw`, registrado em `ESBMC_VERSOES.md`. O binário real fica em `/mnt/e/esbmc-builds/...`, no disco E:, que já travou em 11/11 (eventos `disk` ID 153 do Windows). Se a rodada parar sem erro de LLM, esse é o primeiro suspeito.
- **Modelo e cota.** `claude_cli` com `claude-sonnet-5-5`, pela assinatura, sem custo de API. Gasto esperado: cerca de 40 milhões de tokens para detecção e verificação, estimado a partir da rodada parcial de 14/11 (28,4 milhões de tokens para a detecção completa e 89 das 128 verificações). A regra nova deve baixar a parte do reparo, mas isso só se confirma com a rodada. O limite de uso da assinatura bateu 6 vezes na rodada de 14/11, e o script retoma sozinho com espera de 30 minutos entre as tentativas. A mesma cota é usada nas sessões interativas do Claude Code, então convém não usá-las muito durante a rodada.
- **Comando.** `scripts/rodar_47_ruido.sh 1`, uma repetição. A pasta de saída é `artifacts/pgene601/congelado-AAAA-MM-DD-r1`. O r2 (só verificação, para medir o ruído) fica para depois, conforme o custo do r1.
- **O que olhar no resultado.** Confirmados pelo ESBMC por expressão e por função, conforme `REGRA_DE_ACERTO_2026-11-14.md`; hipóteses `LLM_ONLY`; tokens por estágio e por veredito; rodadas de reparo por hipótese, para ver se a regra nova cortou o que a simulação previu (55% a 60% das rodadas).
- **Regras contra viés, fixadas antes de ver o resultado.**
  1. O código não muda durante a rodada nem depois dela, até o resultado ser registrado. Se aparecer um erro do pipeline, ele entra como limitação e só vira correção em uma versão nova, que exige outra rodada.
  2. Uma falha de infraestrutura (limite de uso, disco, rede) interrompe e retoma a mesma rodada, sem mudar nada. Veredito de falha de infraestrutura não conta como resultado sobre o código analisado.
  3. A métrica é a da `REGRA_DE_ACERTO_2026-11-14.md`: acerto por função, em dois níveis, definida antes desta rodada. Não será criada métrica nova depois de ver os números.
  4. Só vale a primeira execução completa. Não se repete a rodada para escolher a melhor.
  5. Os números são relatados mesmo que sejam piores que os de 6 e 7 de novembro.
- **Limite honesto do que esta rodada prova.** Os 47 bugs moldaram o pipeline em ajustes feitos depois da rodada de 6 de novembro, então esta é uma medida em conjunto de desenvolvimento, não em amostra independente. Para dizer que não há viés de seleção, é preciso um conjunto novo e limpo, com bugs corrigidos depois do corte de conhecimento do modelo, escolhido por uma regra escrita antes. Isso continua pendente.
- **Resultado (16/11/2026).** Rodada completa na primeira tentativa (saída 0), sem retomada. Pasta `artifacts/pgene601/congelado-2026-11-16-r1`. ESBMC registrado no relatório: 8.6.0, commit `de72a905e0`, sha256 igual ao de `ESBMC_VERSOES.md`.
  - **Métrica por função (47 bugs).** Apontado e reproduzido no CPython com a exceção esperada: 13. Confirmado pelo ESBMC: 8 (dronekit_890, blinka_434, pymodbus_2921, gps_126, gps_60, gpiozero_716, simpleio_43, paho_118). O nível "apontado" deu 47 de 47 e o relatório avisa que ele não discrimina a localização neste desenho.
  - **Hipóteses (106 resultados; o resumo por nível do relatório conta 105).** 13 `CONFIRMED`, 52 `LLM_ONLY`, 10 `OTHER_FAILURE`, 9 `UNVALIDATED`, 8 `NOT_CONFIRMED`, 8 `BOUND_INCONCLUSIVE`, 4 `ESBMC_TIMEOUT`, 1 `UNSUPPORTED`, 1 `SPEC_FAILED`. O ESBMC chegou a um veredito em 40 das 105.
  - **Onde cada bug parou (um estágio por bug).** 8 confirmados; 5 reproduzidos no CPython com a exceção esperada, sem prova do ESBMC; 5 em que o ESBMC confirmou outra exceção; 5 em que o ESBMC apontou erro que o CPython não validou (em 3 deles o replay não foi executado); 20 em que o ESBMC não aceitou o programa de teste; 3 sem decisão por limite de voltas ou de tempo; 1 sem violação. Detalhe por bug em `RELATORIO_BUGS.md` na pasta da rodada, gerado por `scripts/relatorio_bugs.py`. Os 20 recusados, com mensagem e issue, estão em `docs/projeto/possiveis_problemas/disciplina_pgene601/RECUSAS_ESBMC.md`.
  - **Custo.** 560 chamadas e 11,4 milhões de tokens (detecção: 53 chamadas, 2,0 milhões; síntese: 507 chamadas, 9,4 milhões), equivalente a US$ 42 de API, pela assinatura. A rodada de 14/11 gastou 28,4 milhões sem terminar, mas a comparação não isola a regra nova do reparo: mudaram também o ESBMC e outras regras.
  - **O que não se pode afirmar.** Não há medida de variação entre execuções: é uma rodada só. A diferença para 11/11 (saiu pythoncan_1293, entrou pymodbus_2921) pode ser variação do modelo. A contagem de 11/11 usava o critério por expressão e não é diretamente comparável.
  - **Depois da rodada.** O disco E: ficou inacessível no WSL após o término (remontado em seguida); os 229 resultados de tentativa não trazem erro de acesso ao binário. Em 16/11 à noite o checkout `~/esbmc-master` avançou para `f389d9f2e6`, então o binário precisa ser recompilado antes da próxima rodada com o perfil congelado.

## Registro posterior: scans de CPS, Pylint e reprodução das issues (17 a 25/11/2026)

Escrito em 26/11/2026, depois das rodadas, para registrar versões que faltavam aqui. Não substitui os registros de cada rodada.

- **Scans de CPS de 17/11.** DonkeyCar, SimGlucose, MAVSDK-Python, CARLA (PythonAPI), PyModbus, python-control, MAVProxy e Oh So Smart. Executados pelo Codex, com poucas funções por projeto e `--heal error`. Modelo: Sonnet (confirmado pela Fernanda em 26/11). ESBMC: 8.6.0, segundo o cabeçalho dos logs nas pastas `artifacts/scan_*`; o commit do ESBMC não foi registrado. Detalhes e hashes dos projetos: `docs/experimentos/scans/registro_scan_cps_2026-11-17.md`.
- **Scans de CPS de 18/11.** gpiozero, paho-mqtt, python-snap7, canopen, enviro, cantools, python-can e pyvisa (e GPS, de 12/11), em `artifacts/cps/<projeto>/`. Seleção por PageRank (`scan_selection.json`), 20 funções por projeto, variantes A1, A2 e A12, verificação pelo agente (Claude Code com o plugin do ESBMC). Modelo: Sonnet. ESBMC: 8.6.0 pelos logs; commit não registrado. Pipeline: commit `4e60a6a` no gpiozero e `a5b56ab` no pyvisa, segundo `docs/experimentos/scans/registro_scan_cps_2026-11-18.md`; nos demais não conferido.
- **Pylint nos 47 (23/11).** Pylint 4.1.4, modos padrão e `-E`, sem ESBMC e sem LLM. Saída em `artifacts/pgene601/pylint-2026-11-23/` (`RESUMO.md`); script `scripts/pgene601_pylint_baseline.py`.
- **Reprodução das issues em terceiros (24 e 25/11).** Harness escrito à mão, sem LLM, em `artifacts/pgene601/reproducao_issues_2026-11-25/`. ESBMC: binário de `~/esbmc-master/build`, que se identifica como 8.7.0 e foi compilado em 23/11 às 11:02 (o mesmo dos scans da Amazon de 22 e 23/11). Commit provável: master `b344afde66`, que era o HEAD do checkout desde as 10:50 do mesmo dia, segundo o reflog do `~/esbmc-master` (conferido em 26/11); o binário não grava o commit.

## Base de comparação com 10 bugs do BugsInPy (13/12/2026)

**Estado: iniciada em 13/12/2026.** Seção escrita antes de qualquer resultado. Fernanda autorizou a rodada ("pode rodar sim") e pediu só alguns bugs do BugsInPy.

- **Objetivo.** Ter uma base com o pipeline atual e **todas as chaves novas desligadas**, para depois ligar uma melhoria por vez (B20). É conjunto de desenvolvimento, não amostra independente: os 10 bugs já foram usados no piloto de 08/12.
- **Conjunto.** Os 10 `bip_*` de `artifacts/piloto_2026-12-08/amostra.json` (regra escrita em 08/12 antes de qualquer rodada): pandas_142, scrapy_18, keras_24, pandas_133, keras_3, black_16, scrapy_40, thefuck_4, luigi_33, luigi_21.
- **Configuração.** `scripts/base_bugsinpy_2026-12-13.sh`: modo `hybrid`, `--v2-stage end-to-end`, variantes A1,A2, `claude_cli` com `claude-sonnet-5-5`, perfil `congelado`, ESBMC oficial v8.8 (`~/esbmc-oficial-v8.8/esbmc.sh`), `--bound 5 --timeout 180`. Sem `--ladder`, `--real-callee-check` nem `--public-entry-check`. A árvore de trabalho tem código novo não commitado; o `HEAD` e o `git status` ficam em `commit.txt` e `git_status.txt` na pasta da rodada.
- **Custo estimado (regra de três, erro grande).** Cerca de 2 a 3 milhões de tokens (16/11: 11,4 milhões para 47 bugs). O limite real é a cota da assinatura.
- **Regras.** Uma execução; falha de infraestrutura retoma a mesma rodada sem mudar nada; o código não muda durante a rodada; os números são relatados mesmo se ruins. Uma rodada só **não mede ruído**: sem repetições, diferença pequena entre configurações não vale como ganho.
- **ESBMC (decisão de Fernanda, 13/12):** a rodada termina com a v8.8 (última release oficial, de 23/11; o `master` de 13/12 ainda não virou release). Nada de trocar a ferramenta no meio. Se ela quiser, uma rodada igual com o `master` vem depois, para ver se a versão nova muda algo.
- **Resultado (13/12/2026, 17h59 a 18h24, uma tentativa, saída 0, sem retomada; números do relatório, ainda NÃO auditados com `scripts/auditar_rodada.py`).** Pasta `artifacts/base_bugsinpy_2026-12-13`; `HEAD` 46a2f59 com código novo não commitado; ESBMC 8.8.0.
  - 15 hipóteses em 9 funções: 2 `CONFIRMED`, 1 `UNVALIDATED`, 1 `BOUND_INCONCLUSIVE`, 11 `LLM_ONLY`. O ESBMC chegou a veredito em 3 de 15. Os 11 `LLM_ONLY` por motivo: `esbmc_language` 3, `harness_context` 2, `esbmc_bound` 1, outros 6.
  - **Duas ferramentas de contagem discordam nesta mesma rodada.** (1) `avaliacao_funcoes.md` (gerado pelo pipeline): apontado e reproduzido 0 de 10; confirmado pelo ESBMC 0 de 10; apontado (apoio) 9 de 10. (2) `scripts/auditar_rodada.py` com `dataset/bugs_reais/ground_truths.json` (sem o segundo argumento ele usa o gabarito dos 47 da disciplina e dá tudo zero): níveis função 9, linha 7, "linha e exceção" 2, dos 10 bugs; e por estágio: confirmado 2, reproduzido sem prova do ESBMC 1, sem decisão por limite 1, ESBMC não aceitou o programa 5. **Não resolvi a diferença**; até resolver, nenhum dos dois conta como número da quali. É o problema que a B13 existe para tratar.
  - **Limite do terceiro nível:** os itens do BugsInPy não têm `expected_type` (exceção esperada) no gabarito; então "linha e exceção" não consegue exigir a exceção certa nesses itens e fica quase igual ao nível "linha". Só vale onde o gabarito tem a exceção (os 47 da disciplina).
  - **Os 2 `CONFIRMED` (olhados à mão em 13/12, sem conclusão):** `bip_black_16` (`gen_python_files_in_dir`): a expressão é **igual** à do gabarito, mas a exceção confirmada foi `AttributeError: '_Opaque' object has no attribute 'resolve'`, ou seja, um objeto opaco inventado pelo harness; provável efeito do stub, não do bug real (a conferir). `bip_thefuck_4` (`_get_aliases`): mesma função do gabarito, mas **outra linha** (`name, value = alias.replace(...).split(' ', 1)`, `ValueError: not enough values to unpack`) que a do gabarito (`alias_out = ... .split('\n')`); pode ser outro defeito real ou não; a conferir.
  - Custo pela telemetria do relatório: detecção 12 chamadas e 159.741 tokens; síntese 92 chamadas e 694.901 tokens; total cerca de 855 mil tokens, cerca de 14 minutos de chamadas, "equivalente a US$ 3,37". A estimativa anterior (2 a 3 milhões de tokens) ficou acima do real. **O `scripts/custo_rodada.py` deu outro número para esta mesma pasta (33 chamadas, 238.645 tokens): não bate com a telemetria; defeito a investigar.** Cota: 0 chamadas bloqueadas por limite de uso.
  - **O que isso NÃO permite dizer:** com 10 bugs e uma execução, não há faixa de ruído; não serve para dizer que uma melhoria ajuda ou piora. É só o ponto de partida para ligar uma chave de cada vez.

## Scan do PyAthena com o pipeline atual (13/12/2026)

**Estado: executado em 13/12/2026; números do relatório, ainda NÃO auditados.** Fernanda autorizou o gasto ("pode rodar pfv" e "pfv", depois de ver a simulação sem custo).

- **Objetivo.** Ver o scan do PyAthena funcionar com o ESBMC v8.8 e **todas as chaves novas desligadas** (sem `--ladder`, `--real-callee-check` nem `--public-entry-check`). Não é comparação com nada: é um ponto de partida para o scan.
- **Configuração.** `scripts/scan_amazon_2026-11-22.sh pyathena` com `YES=1`; alvo `~/alvos/PyAthena-upstream` no commit `b47c49b`; `--scan-limit 40`, PageRank, `claude_cli` modelo `sonnet`, `--bound 5 --timeout 180`; ESBMC 8.8.0 (`~/esbmc-oficial-v8.8/esbmc.sh`). Pasta: `artifacts/scan_amazon_2026-11-22/pyathena`. Árvore de trabalho com código novo não commitado.
- **Estimativa antes de rodar (simulação sem custo).** Detecção: 40 chamadas, cerca de 187 mil tokens; a verificação gasta até 3 chamadas a mais por hipótese, sem teto conhecido.
- **Execuções.** Duas: a primeira parou na hipótese 11 de 16 por limite de uso da LLM (`429`); a segunda retomou do checkpoint com `--resume`, sem mudar nada, e terminou.
- **Resultado (do `scan_summary.md` e do `scan_report.json`).** 40 funções analisadas (0 com erro); 16 hipóteses enviadas ao ESBMC, 4 seguradas pela LLM. Vereditos: 14 `LLM_ONLY`, 2 `OTHER_FAILURE`; nenhum confirmado e nenhum reproduzido só no CPython. Dos `LLM_ONLY`, 10 por `harness_context` (o programa montado não rodou no ESBMC). Tokens da verificação: 326.937; custo "equivalente" da síntese US$ 3,07 (o relatório não registra os tokens da detecção).
- **Leitura inicial, a conferir.** Alguns erros do log (`NameError: name '_esbmc_datetime_timedelta' is not defined`, `Variable 'C@AthenaPartitionTransform' is not defined`) parecem vir da montagem do programa, não do código do PyAthena. Não abri os programas para confirmar.
- **O que isso NÃO permite dizer.** Zero confirmados não significa que o PyAthena não tem bug; uma execução não mede ruído; nenhuma das 16 hipóteses foi conferida à mão.

## PyAthena, lote 2: base contra base mais A24 (13 e 14/12/2026)

**Estado: em andamento. Números do relatório, NÃO auditados; nenhuma hipótese lida ainda.** Fernanda autorizou ("ta va fazendo").

- **Objetivo.** Ver se a variante `A24_intencao` reduz alarmes que a documentação da função já prevê, em funções que o ajuste nunca viu (funções 41 a 80 do ranking PageRank; 0 em comum com o lote 1). Uma mudança por vez (B20).
- **Configuração.** `scripts/scan_pyathena_lote2_2026-12-13.sh base|a24`; alvo PyAthena no commit `b47c49b`; ESBMC 8.8.0; `sonnet`; `--scan-skip 40 --scan-limit 40`. `base` usa `A1,A2,A12`; `a24` usa `A1,A2,A12,A24`. Saída: `artifacts/scan_pyathena_lote2_2026-12-13/`.
- **Critério de "não é bug", fixado antes de ler (13/12).** A documentação da função já prevê o erro, ou a entrada não vem de nenhum chamador nem do uso normal da API.
- **Base, concluída (do `scan_summary.md`).** 40 funções, 12 hipóteses, 3 seguradas pela LLM: 1 `CONFIRMED`, 10 `LLM_ONLY`, 1 `BOUND_INCONCLUSIVE`. O `CONFIRMED` ainda não foi conferido à mão.
- **A24, incompleta.** Parou duas vezes por limite de uso da LLM (semanal e de 5 horas); checkpoint salvo; falta retomar com o mesmo script (`YES=1 bash scripts/scan_pyathena_lote2_2026-12-13.sh a24`). Sem relatório final.
- **O que isso NÃO permite dizer.** Nada sobre o efeito da `A24` até ela terminar e as hipóteses dos dois braços serem lidas. Uma execução por braço não mede ruído.

## Amazon com o Codex, modo econômico (15/12/2026)

**Estado: em andamento, só o boto3 rodando. Nenhum número ainda.** Fernanda autorizou rodar o boto3 com o Codex ("ta bem, ta rodando com o codex né"); os outros 4 repositórios esperam o gasto medido no boto3.

- **Objetivo.** Ela pediu (15/12) scans de repositórios Python da Amazon, "o máximo possível que não consuma muito token", com o Codex. É um scan sem gabarito (A5), não um experimento da pergunta A.
- **Configuração.** `scripts/scan_amazon_codex_2026-12-15.sh <repo>`; pipeline no commit `b3e4faf`; ESBMC 8.8.0 oficial; `--backend codex --synth-backend codex`; 20 funções por repositório (PageRank); motor de regras com `--ladder --real-callee-check --public-entry-check`; economia: `--max-hypotheses-per-function 2 --scan-prefilter --scan-dedupe`. Saída: `artifacts/scan_amazon_codex_2026-12-15/<repo>/` (com `relatorio.html`).
- **Repositórios.** boto3, botocore, aws-lambda-builders, aws-sdk-pandas, powertools; segundo lote (Fernanda: "show beleza", 15/12), todos com `--codex-lean` e 40 funções: aws-cli, sagemaker-python-sdk, chalice, aws-sam-cli (clones rasos de 15/12). Clones em `~/alvos`, commits gravados em `commit_alvo.txt`.
- **Diferenças em relação aos scans de novembro (mais de uma mudança junta).** Backend (Codex em vez de `sonnet`), sem `--scan-repository-context`, com limite por função e com a escada. Por isso os números **não** se comparam com os scans anteriores.
- **O que isso NÃO permite dizer.** Sem gabarito, não mede bug perdido; uma execução não mede ruído; as suspeitas além do limite por função não foram verificadas.
- **Mudança no meio (15/12, pedido de Fernanda: "tô achando muito token ainda, bora ir aumentando as funções").** Medi nas sessões do Codex que ~80% dos tokens de cada chamada eram contexto do próprio Codex (instruções de agente, skills, ferramentas, `AGENTS.md`). Criei `--codex-lean` (`llm/codex_lean.py`): contexto fixo de ~15 mil para ~6,3 mil tokens numa chamada vazia; num teste real de 1 função, detecção 8,6 mil e montagem 7,2 mil tokens, bug de teste confirmado. **O boto3 rodou sem a flag (20 funções); botocore, aws-lambda-builders, aws-sdk-pandas e powertools rodam com a flag e 40 funções cada.** São configurações diferentes: não comparar o boto3 com os outros.
- **17/12:** (1) a fila de 4 e a de 8 rodaram o botocore ao mesmo tempo por erro do assistente (a de 4 não tinha morrido); a detecção de ~34 funções foi gasta em dobro (~300 mil tokens perdidos); a duplicada foi encerrada, o checkpoint ficou íntegro. (2) A pedido de Fernanda ("quero que a LLM ache issues de segurança"), o **segundo lote** (aws-cli, sagemaker, chalice, aws-sam-cli) roda com `--scan-focus` de segurança (entrada externa, exceção provocável, injeção, caminho de arquivo, desserialização). Outra mudança de configuração: não comparar com o primeiro lote. Achado de segurança na AWS vai pelo canal privado de vulnerabilidades, não por issue pública.

### Issues abertas a partir do scan do boto3 (17/12/2026)

Origem: suspeitas do scan do boto3 (15/12) e a rodada só em `BatchWriter._flush` com `--scan-value-held`
(`artifacts/scan_amazon_codex_2026-12-15/boto3_flush_valor/`). Reproduções escritas e minimizadas pela IA,
executadas no código atual; Fernanda autorizou a abertura.

- boto/boto3#4891: `BatchWriter` perde itens quando `batch_write_item` levanta exceção. **Não é novo**: já
  relatado em #2088 (2019), fechado pelo robô sem correção. A LLM apontou a suspeita (marcada "fora do alcance
  do ESBMC"); a confirmação foi por reprodução manual, não pelo pipeline.
- esbmc/esbmc#12348: fatiar lista com limite `Optional[int]` aborta ("int/ptr typecast"). Causou os 3
  `ESBMC_ERROR` da rodada no `_flush`.
- esbmc/esbmc#12349: índice ou limite de fatia `float` passa como seguro; o CPython levanta `TypeError`.
  Explica o `ESBMC_MISSED` da rodada.
- Falso positivo da rodada: `response['UnprocessedItems']` CONFIRMED com `KeyError` vindo do cliente inventado
  pelo harness (`_Obj_self__client`). A marca de stub (B4) não cobre objetos de atributo; melhoria a fazer.
- Melhoria feita no mesmo dia: a marca de stub (`_is_stubbed`) passou a reconhecer métodos de objetos que o
  harness inventa para atributos de `self` (`self._client.batch_write_item`). Reavaliação sem LLM dos
  confirmados já existentes: o `UnprocessedItems` aparece no scan do boto3 e na rodada do `_flush`, e nos dois
  passaria a `DEPENDS_ON_LIBRARY`; os outros 4 confirmados do boto3 não mudam.
- Também em 17/12: o scan passou a tentar de novo quando o Codex estoura o tempo na detecção (antes só a síntese
  tinha nova tentativa; no botocore uma suspeita virou `PIPELINE_ERROR` por timeout). O perfil `completo` liga 2
  novas tentativas. A fila da AWS usa `--profile completo` a partir do repositório seguinte ao botocore; o
  boto3 (15/12) e o botocore rodaram sem o caminho de resultado errado e sem a marca nova. O boto3, funções 21 a
  80 do ranking, roda com o perfil completo em `artifacts/scan_amazon_codex_2026-12-15/boto3_parte2/`.
- Issues no ESBMC a partir dos programas de teste do scan do boto3 que derrubaram o ESBMC (minimizados pela IA,
  conferidos no 8.8 e no master de 11/12; abertas com autorização de Fernanda, 17/12): #12355 (verdade de Optional
  ou instância vai ao solver sem conversão), #12356 (SIGSEGV em `dict.get` sem chave numa dict de instâncias),
  #12357 (dict aninhada devolvida por método, continuação da #10205), #12358 (instância vinda de `dict.get` tida
  como falsa: falso negativo), #12359 (`{}` em `Optional[dict]` aborta). Um quinto crash já era a #10960, corrigida.
- B28 (decisão de Fernanda em 17/12: marcar): `--none-check`, no perfil `completo`. Reavaliação sem LLM: 6 dos 8
  confirmados do boto3 viram `INVENTED_NONE`; a fila da AWS usa a marca a partir do repositório seguinte ao
  botocore (o boto3 parte 2, já iniciado, roda sem ela).
- Também em 17/12, a partir dos 9 confirmados do botocore (nenhum real; Fernanda: "vamos usar pra melhorar"): o
  `--none-check` passou a marcar `INVENTED_KEY`, um `KeyError` numa dict de entrada (parâmetro, atributo ou local
  que só a nomeia) que o código nunca trata como sem aquela chave. Reavaliação sem LLM: 4 dos 5 `KeyError`
  confirmados do botocore marcados (`request_dict`, `model`, `shape.members` duas vezes); `d[step]` não, porque `d`
  muda no laço. Somando o `None`: dos 9 confirmados do botocore, 8 sairiam como pista.
- Economia (17/12): medindo os tokens de síntese dos scans da AWS (boto3, boto3 parte 2, botocore; 2,98 M), 49%
  foram para casos `LLM_ONLY` (o ESBMC recusa o programa). Em 21 hipóteses o reparo devolveu a mesma
  especificação e o ESBMC repetiu a mesma recusa; parar ali evitaria 41 de 281 chamadas (≈420 mil tokens, 14%),
  e em só 1 desses 21 o resultado mudou depois. Feito como `--stop-repeated-repair`, no perfil `completo`.
- Mais duas issues no ESBMC (17/12, a partir dos 12 `ESBMC_ERROR` do boto3 parte 2; 9 eram a #10960, já corrigida):
  #12382 (atribuição de atributo vindo de atributo no corpo de classe: erro de JSON) e #12383 (`Optional[Cls]`
  passado a função definida antes de `Cls`: SIGSEGV, continuação da #8510).
- Velocidade (17/12): no chalice (Claude), uma só hipótese passou de 20 minutos em novas tentativas do ESBMC por
  timeout. `--esbmc-budget N` limita o tempo de ESBMC por programa, somando todas as tentativas; o perfil
  `completo` usa 420 s. Ao estourar, o caso fica `ESBMC_TIMEOUT`.
- boto/botocore#3915 (17/12): `_PrefixTrie` nunca apaga a folha depois de remover o último handler (`NodeList`
  vazio é verdadeiro); 100 mil registros e remoções deixam 100 mil nós (~60 MB). Veio de uma suspeita do scan do
  botocore que ficou fora do alcance do ESBMC (`held`); confirmei rodando no código real. Na mesma lista, a suspeita de
  `merge_dicts` (append_lists não passa à recursão) também se reproduz, mas já tem PR aberto (#3883): não reportei.
- aws/chalice#2220 (17/12): `_statement_gives_arn_access` quebra com `AttributeError` quando a política da Lambda
  tem `"Principal": "*"` (texto, não dicionário); alcança `chalice deploy`/`delete` pela chamada pública
  `add_permission_for_apigateway`. Suspeita do scan do chalice (Claude, foco em segurança); confirmei com
  `Stubber` do botocore no código real, sem conta AWS. Descartada: `is_in([])` do boto3 gera `IN ()` (o servidor
  rejeita; é melhoria, não bug).
- boto/botocore#3917 (18/12): `StartingToken` malformado escapa do tratamento de token ruim (`KeyError`,
  `AttributeError`, `IndexError` em `TokenDecoder`, fora do `except (ValueError, TypeError)` de
  `_parse_starting_token`). Era um CONFIRMED "isolado" do scan do botocore (a entrada pública não reproduziu, porque
  a entrada é um objeto); confirmei pela `paginate()` no código real, com `Stubber`. Descartado na mesma lista:
  `CSMSerializer._truncate` com `Message` nulo (o `Monitor.capture` captura qualquer exceção).
- Melhoria (18/12), vinda desses dois casos: (1) o grafo de chamadas resolve `self.x.metodo()` quando a classe só
  atribui `self.x = Classe()` (no botocore, +39 funções com chamador conhecido); (2) `verify/caller_handlers.py`
  olha os `try/except` de até 4 níveis de chamadores e marca `escapes_handler` quando a exceção escapa de um `try`
  escrito pelo autor. É evidência, não veredito; aparece no relatório e sobe o caso na lista. Nos 8 confirmados do
  botocore marcou 2: o #3917 e `_get_metadata_property` (entrada `None` inventada pelo harness).
- Fila de 18/12: aws-cli retomou com o código anterior; sagemaker, aws-sam-cli, powertools, aws-sdk-pandas,
  aws-lambda-builders e chalice não tinham checkpoint (o limite do Codex parou antes da 1ª função) e começam do zero
  já com o grafo novo. O botocore não retoma com `--profile completo` (começou antes do perfil); retoma sem ele.

## BugsInPy em blocos, Sonnet 5.5 e Opus 5.5 (a partir de 22/12/2026)

**Seção escrita antes de qualquer resultado.** Fernanda pediu para rodar tudo do BugsInPy, revezando Sonnet e Opus, "aos poucos" e vendo
as melhorias do pipeline e do ESBMC. O desenho em blocos é do assistente.

- **Conjunto.** 258 bugs do BugsInPy em 14 blocos (`docs/experimentos/amostras/bugsinpy_blocos_2026-12-22.json`; regra e semente no arquivo).
  O bloco 00 são os 10 do piloto. Pelo gabarito, 166 dos 258 são de resultado errado, que esta configuração (só exceção) não foi feita
  para confirmar.
- **Comparação.** Cada bloco roda inteiro nos dois modelos (detecção e síntese com o mesmo modelo), então a comparação é pareada por bug.
- **Configuração.** `scripts/base_bugsinpy_2026-12-22.sh`: `hybrid`, `end-to-end`, A1,A2, perfil `congelado`, `--bound 5 --timeout 180`,
  ESBMC 8.9.0 master `c5ba260110` (Bitwuzla). Data, commits, comando e tokens ficam em `registro.txt` de cada pasta em
  `artifacts/bugsinpy_2026-12-22/`.
- **Limites.** Bloco usado para melhorar o pipeline vira conjunto de desenvolvimento e não serve de teste final. Blocos rodados com versões
  diferentes do pipeline não se somam. Uma execução por modelo não mede o ruído.
- **Mudança de 22/12, antes dos blocos 01 a 13.** Fernanda: "mas deve confirmar dos dois tipos" e "vamos usar o bugsinpy completo pra rodar
  tudo e testar exaustivamente". Os blocos 01 a 13 rodam com A1,A2,A15 (exceção e resultado errado), em fila
  (`scripts/fila_bugsinpy_2026-12-22.sh`), de uma cópia congelada em `../llm_esbmc_rodada`. O bloco 00 fica com A1,A2 e não se soma aos outros.
- **Consequência.** Os 258 bugs passam a ser conjunto de desenvolvimento. O teste final da quali precisa de bugs de fora deles.
- **Bloco 00 com A1,A2 (22/12, 14h09 a 14h57, os dois modelos, saída 0; números do relatório, não auditados).** Sonnet: 13 hipóteses,
  função certa em 9 de 10 bugs, linha em 6; 2 `CONFIRMED`, 8 `LLM_ONLY`, 2 `UNVALIDATED`, 1 `DEPENDS_ON_LIBRARY`; 805.595 tokens,
  "equivalente a US$ 3,13". Opus: 13 hipóteses, função em 8, linha em 5; 1 `CONFIRMED`, 8 `LLM_ONLY`, 2 `UNVALIDATED`, 1 `OTHER_FAILURE`,
  1 `ESBMC_TIMEOUT`; 503.634 tokens, "equivalente a US$ 3,97". Uma execução de cada: não diz qual modelo é melhor.
- **Defeito do pipeline achado no bloco 00.** `cut_after_suspect` (`verify/compat.py`) punha `_esbmc_end_path` depois da chamada que roda o
  programa. O ESBMC 8.9 acusa isso com razão como `NameError`, o que escondia o bug (ex.: `bip_scrapy_18`). Atingia 30 de 118 programas
  do bloco. Corrigido com teste. A fila foi parada com 6 chamadas do bloco 01 (guardadas em `parciais/`) e recomeça do bloco 00, com
  A1,A2,A15 e a correção, para os 258 terem a mesma versão.
- **Leitura do bloco 00 pela LLM primeiro (22/12, `scripts/achados_llm.py`, sem nova chamada).** Contando também os achados que a LLM marcou
  como não verificáveis e as linhas que o conserto mudou, os dois modelos apontam a função em 9 de 10 bugs e a linha em 7. Os números menores
  acima (6 e 5 na linha) só contam o que foi ao ESBMC. Estar na linha não prova que a explicação está certa: em `bip_scrapy_18` só o Opus
  descreve a falha de decodificação que o conserto trata. Sem a linha nos dois: `bip_keras_3`, `bip_keras_24` e `bip_luigi_33`.

### Comparação de prompts e modelos no BugsInPy (22/12, em andamento)

Plano, sorteio, ensaio e mudanças: [plano_comparacao_prompts_2026-12-22.md](plano_comparacao_prompts_2026-12-22.md). Artefatos em
`artifacts/comparacao_prompts_2026-12-22/`. A fila de detecção anterior (`artifacts/bugsinpy_deteccao_2026-12-22/`) foi parada
e não entra na comparação. Parcial dela, com A1,A2,A15 nos 50 bugs que os dois modelos terminaram: função apontada em 42 (Opus 5.5) e 41 (Sonnet 5.5);
linha em 21 e 21. Apontar a função não quer dizer que a causa está certa.
