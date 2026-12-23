# Scripts

Rode sempre da raiz do repositório, com `.venv/bin/python scripts/<nome>.py` ou `bash scripts/<nome>.sh`.
**LLM** marca os grupos que gastam cota ou dinheiro: só com estimativa e autorização.

Os nomes com data são o registro de uma rodada que já aconteceu. Não os edite: para uma rodada nova, copie e mude a data.
Vários deles fixam o ESBMC 8.8 da época; para usar outro, defina `LLM_ESBMC` (ou `ESBMC`, conforme o script).

## Antes de rodar

| Script | O que faz |
|---|---|
| [`atualizar_esbmc.sh`](atualizar_esbmc.sh) | confere (`--check`) ou atualiza (`--execute`, só com autorização) o ESBMC |
| [`print_detection_prompt.py`](print_detection_prompt.py) | mostra os prompts de detecção |
| [`v2_verify_smoke.py`](v2_verify_smoke.py) | teste rápido do motor no gabarito |
| [`vetar_alvo.py`](vetar_alvo.py) | confere se um repositório está arquivado ou parado antes de um scan |

## Rodadas (LLM)

| Script | O que faz |
|---|---|
| [`run_final.sh`](run_final.sh) | rodada final da V2 com o pipeline congelado |
| [`run_detection_variants.sh`](run_detection_variants.sh) | variantes do prompt, só detecção |
| [`rodar_47_ruido.sh`](rodar_47_ruido.sh) | os 47 bugs, com repetições para medir o ruído |
| [`rodar_47_repeticao_2026-11-28.sh`](rodar_47_repeticao_2026-11-28.sh) | repetição r2 dos 47 (registro) |
| [`rodar_47_repeticao_2026-11-28_r3.sh`](rodar_47_repeticao_2026-11-28_r3.sh) | repetição r3 dos 47 (registro) |
| [`rodar_bugs_novos.sh`](rodar_bugs_novos.sh) | conjunto de bugs novos de 17/11 |
| [`base_bugsinpy_2026-12-22.sh`](base_bugsinpy_2026-12-22.sh) | BugsInPy em blocos, com escolha de repetição, modelo e variantes |
| [`fila_bugsinpy_2026-12-22.sh`](fila_bugsinpy_2026-12-22.sh) | fila do BugsInPy completo, dois modelos, com retomada |
| [`base_bugsinpy_2026-12-13.sh`](base_bugsinpy_2026-12-13.sh) | base de comparação com 10 bugs do BugsInPy (registro) |
| [`piloto_2026-12-08_deteccao.sh`](piloto_2026-12-08_deteccao.sh) | piloto de 08/12, detecção (registro) |
| [`piloto_2026-12-08_deteccao_lote2.sh`](piloto_2026-12-08_deteccao_lote2.sh) | piloto de 08/12, detecção, lote 2 (registro) |
| [`piloto_2026-12-08_passagem.sh`](piloto_2026-12-08_passagem.sh) | piloto de 08/12, jeitos de passar o código ao ESBMC (registro) |
| [`piloto_2026-12-08_retomada.sh`](piloto_2026-12-08_retomada.sh) | retomada do piloto (registro) |
| [`deteccao_corrigidas.sh`](deteccao_corrigidas.sh) | detecção nas versões corrigidas; só gasta com `--execute` |
| [`preparar_deteccao_corrigidas.py`](preparar_deteccao_corrigidas.py) | prepara as versões corrigidas; só gasta com `--execute` |

## Scans (LLM)

| Script | O que faz |
|---|---|
| [`scan_com_retomada.sh`](scan_com_retomada.sh) | um scan com retomada quando a cota acaba |
| [`scan_noite.sh`](scan_noite.sh) | vários repositórios em sequência |
| [`scan_amazon_2026-11-22.sh`](scan_amazon_2026-11-22.sh) | repositórios da Amazon (registro) |
| [`scan_amazon_lote.sh`](scan_amazon_lote.sh) | lote de funções dos repositórios da Amazon |
| [`scan_amazon_codex_2026-12-15.sh`](scan_amazon_codex_2026-12-15.sh) | repositórios da Amazon com o Codex (registro) |
| [`scan_pyathena_lote2_2026-12-13.sh`](scan_pyathena_lote2_2026-12-13.sh) | segundo lote do PyAthena (registro) |

## Agente, juiz e medições com LLM (LLM)

| Script | O que faz |
|---|---|
| [`v2_agent_arm.py`](v2_agent_arm.py) | braço do agente (Claude Code com o plugin do ESBMC) |
| [`v2_orchestrate.py`](v2_orchestrate.py) | orquestrador de harness sobre um relatório pronto |
| [`v2_consult.py`](v2_consult.py) | pergunta ao Claude Code por que o motor não decidiu |
| [`v2_judge.py`](v2_judge.py) | LLM como juiz das detecções |
| [`propose_crash_lines.py`](propose_crash_lines.py) | propõe a linha em que cada bug quebra |
| [`medir_prompt_deteccao.py`](medir_prompt_deteccao.py) | mede uma configuração do prompt de detecção |
| [`remedir_prompt_deteccao_erros.py`](remedir_prompt_deteccao_erros.py) | refaz só as funções que deram erro nessa medição |
| [`medir_esqueleto_especificacao.py`](medir_esqueleto_especificacao.py) | compara prompts de especificação |
| [`medir_revisao_contrato.py`](medir_revisao_contrato.py) | mede a revisão de contrato dos confirmados |
| [`smell_filter_pysmell.py`](smell_filter_pysmell.py) | mede o filtro de smells |

## Refazer ou conferir rodadas

| Script | O que faz |
|---|---|
| [`v2_replay_specs.py`](v2_replay_specs.py) | refaz a verificação com as especificações já dadas (só gasta LLM se o self-healing for ligado) |
| [`v2_agent_reverify.py`](v2_agent_reverify.py) | confere de novo os harnesses do agente |
| [`v2_reverdict.py`](v2_reverdict.py) | recalcula vereditos |
| [`v2_validate.py`](v2_validate.py) | valida uma rodada terminada |
| [`rodar_20_recusas_2026-12-01.py`](rodar_20_recusas_2026-12-01.py) | roda de novo as 20 recusas de 16/11 |
| [`juiz_conserto.py`](juiz_conserto.py) | a entrada que quebra a versão com bug quebra a corrigida? |
| [`patch_rule.py`](patch_rule.py) | a falha em outra linha some na versão corrigida? |
| [`check_preserved.py`](check_preserved.py) | o harness manteve o corpo da função? |
| [`v2_preservation_recount.py`](v2_preservation_recount.py) | reconta quantos harnesses mantêm a função |
| [`v2_audit_confirmed.py`](v2_audit_confirmed.py) | auditoria dos confirmados com critério mais rígido |
| [`v2_audit_control.py`](v2_audit_control.py) | auditoria contra a versão corrigida |
| [`audit_v2_buggy_fixed.py`](audit_v2_buggy_fixed.py) | ESBMC no harness com bug e no corrigido |

## Números, tabelas e relatórios

| Script | O que faz |
|---|---|
| [`auditar_rodada.py`](auditar_rodada.py) | onde cada um dos 47 parou, com a regra de contagem escrita |
| `achados_llm.py` | o que a LLM achou em cada bug (função e linha), com o ESBMC como extra; conta também o que não foi ao ESBMC |
| [`sortear_comparacao.py`](sortear_comparacao.py) | sorteia os bugs do ensaio, da triagem e da confirmação (semente fixa) |
| [`comparar_prompts.sh`](comparar_prompts.sh) | roda as versões do prompt nos mesmos bugs, em Claude, Antigravity ou modelo local; espera a cota e retoma |
| [`julgar_causa.py`](julgar_causa.py) | juiz LLM cego: a resposta explicou a causa certa do bug? |
| [`recortar_corrigidas.py`](recortar_corrigidas.py) | recorta a versão corrigida das funções, para medir alarme falso |
| [`coletar_bugsinpy_completo.py`](coletar_bugsinpy_completo.py) | coleta os bugs do BugsInPy que faltavam no dataset |
| [`fila_deteccao_bugsinpy_2026-12-22.sh`](fila_deteccao_bugsinpy_2026-12-22.sh) | fila de 22/12, parada: um plugin do usuário entrava nas chamadas |
| [`funil.py`](funil.py) | em que etapa cada bug parou (usado no `REPRODUCAO.md`) |
| [`v2_funnel.py`](v2_funnel.py) | funil de uma rodada da V2, um estágio por bug |
| [`pareado.py`](pareado.py) | comparação pareada (McNemar, bootstrap) e custo |
| [`compare_runs.py`](compare_runs.py) | compara dois relatórios |
| [`custo_rodada.py`](custo_rodada.py) | custo e ruído de rodadas gravadas |
| [`telemetry_summary.py`](telemetry_summary.py) | soma a telemetria |
| [`registro_rodadas.py`](registro_rodadas.py) | modelo, backend e tokens de cada rodada |
| [`v2_levels.py`](v2_levels.py) | qual nível decidiu cada hipótese |
| [`v2_run_report.py`](v2_run_report.py) | relatório de uma rodada do agente |
| [`v2_union_detection.py`](v2_union_detection.py) | união de várias detecções |
| [`v2_self_consistency.py`](v2_self_consistency.py) | autoconsistência entre detecções repetidas |
| [`v2_hallucination.py`](v2_hallucination.py) | quanto a detecção inventa, pela AST |
| [`v2_repair_candidates.py`](v2_repair_candidates.py) | candidatos a regra de reparo |
| [`v2_solver_profiles.py`](v2_solver_profiles.py) | perfis de solver em programas com timeout |
| [`medir_solvers.py`](medir_solvers.py) | qual solver decide mais programas |
| [`medir_dedupe.py`](medir_dedupe.py) | funções duplicadas em scans gravados |
| [`medir_prefiltro.py`](medir_prefiltro.py) | efeito do pré-filtro em scans gravados |
| [`contar_confirmados_com_stub.py`](contar_confirmados_com_stub.py) | confirmados que dependem de valor inventado |
| [`contar_publicas_com_suposicao.py`](contar_publicas_com_suposicao.py) | funções públicas com suposição tirada dos chamadores |
| [`v2_caller_guards.py`](v2_caller_guards.py) | argumentos protegidos por todos os chamadores |
| [`nested_grounding_census.py`](nested_grounding_census.py) | como o motor trata funções aninhadas |
| [`smells_metricas.py`](smells_metricas.py) | métricas das heurísticas do PySmell |
| [`pgene601_tabela.py`](pgene601_tabela.py) | tabela de comparação do artigo |
| [`pgene601_mypy_baseline.py`](pgene601_mypy_baseline.py) | comparação com o mypy |
| [`pgene601_pylint_baseline.py`](pgene601_pylint_baseline.py) | comparação com o pylint |
| [`pgene601_check_datasheet_props.py`](pgene601_check_datasheet_props.py) | propriedades de datasheet no CPython |

## Montar datasets e amostras

| Script | O que faz |
|---|---|
| [`build_v2_bugsinpy.py`](build_v2_bugsinpy.py) | acrescenta candidatos do BugsInPy |
| [`build_v2_eligible.py`](build_v2_eligible.py) | subconjunto da base manual |
| [`build_disciplina_pgene601.py`](build_disciplina_pgene601.py) | os 47 da disciplina |
| [`build_pgene601_adafruit.py`](build_pgene601_adafruit.py) | bugs de valor errado da Adafruit |
| [`build_bugs_novos_2026-11-17.py`](build_bugs_novos_2026-11-17.py) | bugs novos de 17/11 |
| [`build_code_smell_dataset.py`](build_code_smell_dataset.py) | dataset de smells |
| [`converter_quixbugs.py`](converter_quixbugs.py) | tarefas do QuixBugs do SV-Benchmarks |
| [`collect_validated_bugs.py`](collect_validated_bugs.py) | coleta bugs validados por mantenedores |
| [`fetch_v2_full_sources.py`](fetch_v2_full_sources.py) | baixa os arquivos completos com bug |
| [`fetch_v2_fixed_sources.py`](fetch_v2_fixed_sources.py) | baixa os arquivos corrigidos |
| [`label_candidates.py`](label_candidates.py) | rotula candidatos |
| [`gabarito_funcoes.py`](gabarito_funcoes.py) | funções que o conserto mudou |
| [`sample_off_line.py`](sample_off_line.py) | amostra de hipóteses fora da linha |
| [`make_review_sample.py`](make_review_sample.py) | amostra para calibrar a revisão |
| [`calibrate_review.py`](calibrate_review.py) | escolhe o corte da revisão |
| [`v2_detection_sample.py`](v2_detection_sample.py) | amostra fixa para comparar prompts |
| [`v2_harness_sample.py`](v2_harness_sample.py) | amostra fixa para comparar motor e agente |
| [`v2_hard_set.py`](v2_hard_set.py) | conjunto fixo de casos difíceis |

## Mapas, relatórios de scan e manutenção

| Script | O que faz |
|---|---|
| [`mapa_scans.py`](mapa_scans.py) | gera `docs/experimentos/MAPA_SCANS.md` |
| [`mapa_issues.py`](mapa_issues.py) | gera `docs/experimentos/ISSUES.md` |
| [`relatorio_scans.py`](relatorio_scans.py) | resumo de pastas de scan para a triagem |
| [`relatorio_html.py`](relatorio_html.py) | relatório HTML e Markdown de um scan |
| [`archive_runs.py`](archive_runs.py) | copia a parte versionada de uma rodada para `docs/experimentos/` |
| [`add_repair.py`](add_repair.py) | acrescenta ao caderno uma regra aprovada |
| [`maintenance.py`](maintenance.py) | manutenção local |
| [`md_para_docx.py`](md_para_docx.py) | converte Markdown em .docx |
