# Mapa dos scans e das melhorias

Gerado por `scripts/mapa_scans.py` em 22/12/2026 15:02, a partir das pastas em `artifacts/` alteradas desde 2026-12-13. Não editar à mão: as melhorias ficam em `docs/experimentos/melhorias_scan.csv` e o resto vem das pastas e do git.

## Scans

| Pasta | Alvo | Commit do alvo | Pipeline | Backend | Perfil | Sessões registradas | Estado | Funções | Hipóteses | Vereditos | Data do relatório |
|---|---|---|---|---|---|---|---|---|---|---|---|
| `extensao/claude/caller_handlers` | src | ? | 3a77d82 + sem commit | ? | não registrado | - | concluído | 7 | 5 | nenhum confirmado | 2026-12-18 |
| `scan_amazon_2026-11-22/pyathena` | PyAthena-upstream | b47c49b | 46a2f59 + sem commit | sonnet | não registrado | - | concluído | 40 | 16 | nenhum confirmado | 2026-12-14 |
| `scan_amazon_claude_2026-12-17/chalice` | chalice | ? | 3a77d82 + sem commit | ? | não registrado | - | concluído | 20 | 19 | CONFIRMED 1 | 2026-12-18 |
| `scan_amazon_claude_2026-12-19/aws-sdk-pandas` | aws-sdk-pandas | df5c3aa | 412a8b4 + sem commit | claude_cli | completo | 9 | parado (limite do Codex) em 22/41 |  |  |  |  |
| `scan_amazon_codex_2026-12-15/aws-cli` | aws-cli | 162edbd | 3a77d82 | ? | não registrado | - | concluído | 40 | 73 | CONFIRMED 2 | 2026-12-19 |
| `scan_amazon_codex_2026-12-15/aws-lambda-builders` | aws-lambda-builders | 22b10dc | 2052f96 | codex | completo | 3 | concluído | 40 | 72 | CONFIRMED 2 | 2026-12-19 |
| `scan_amazon_codex_2026-12-15/aws-sam-cli` | aws-sam-cli | 6972d33 | 38e5cb7 | codex | completo | 2 | concluído | 40 | 67 | CONFIRMED 1 | 2026-12-19 |
| `scan_amazon_codex_2026-12-15/aws-sdk-pandas` | aws-sdk-pandas | df5c3aa | 2052f96 | codex | completo | 2 | parado (limite do Codex) antes da 1ª função |  |  |  |  |
| `scan_amazon_codex_2026-12-15/boto3` | boto3-upstream | 08134dd | 04c91ee | ? | não registrado | - | concluído | 20 | 25 | CONFIRMED 5, ESBMC_MISSED 1 | 2026-12-16 |
| `scan_amazon_codex_2026-12-15/boto3_flush_valor` | boto3-upstream | 08134dd | b70dc35 | ? | não registrado | - | concluído | 1 | 6 | CONFIRMED 1, ESBMC_MISSED 1 | 2026-12-17 |
| `scan_amazon_codex_2026-12-15/boto3_parte2` | boto3 | ? | 3a77d82 + sem commit | ? | não registrado | - | concluído | 60 | 91 | CONFIRMED 1 | 2026-12-18 |
| `scan_amazon_codex_2026-12-15/botocore` | ? | c9e2376 | 3a77d82 | ? | não registrado | - | parado (limite do Codex) em 22/64 |  |  |  |  |
| `scan_amazon_codex_2026-12-15/chalice` | chalice | ed8eca1 | 38e5cb7 | codex | completo | 2 | concluído | 40 | 73 | CONFIRMED 1, ESBMC_MISSED 2 | 2026-12-19 |
| `scan_amazon_codex_2026-12-15/powertools` | powertools | ae55a9e | 38e5cb7 | codex | completo | 1 | parado (limite do Codex) antes da 1ª função |  |  |  |  |
| `scan_amazon_codex_2026-12-15/sagemaker` | sagemaker-python-sdk | 3d94795 | 38e5cb7 | codex | completo | 4 | concluído | 40 | 69 | CONFIRMED 2 | 2026-12-19 |
| `scan_chalice_claude_2026-12-17` | chalice | ed8eca1 | 3a77d82 + sem commit | ? | não registrado | - | falhou: todas as funções com erro na detecção | 20 | 0 |  | 2026-12-18 |
| `scan_powertools_claude_2026-12-17` | powertools | ae55a9e | 3a77d82 + sem commit | ? | não registrado | - | falhou: todas as funções com erro na detecção | 20 | 0 |  | 2026-12-18 |
| `scan_pyathena_lote2_2026-12-13/a24` | ? | b47c49b | ? | ? | não registrado | - | sem progresso registrado |  |  |  |  |
| `scan_pyathena_lote2_2026-12-13/base` | PyAthena-upstream | b47c49b | 46a2f59 + sem commit | sonnet | não registrado | - | concluído | 40 | 12 | CONFIRMED 1 | 2026-12-14 |

"+ sem commit": o pipeline tinha alterações não commitadas quando o scan rodou; o commit sozinho não reproduz a execução. "Sessões registradas" só existe a partir de 18/12 (`execucoes.jsonl`).

## Melhorias

| Id | Commit | Data | Melhoria | Veio de | Efeito registrado |
|---|---|---|---|---|---|
| M01 | b3e4faf | 15/12/2026 | Extensão /verify, relatório HTML e melhorias da quali sem LLM | plano da quali |  |
| M02 | 76d2338 | 15/12/2026 | Modo enxuto do Codex (--codex-lean) | custo dos scans com o Codex | contexto fixo do Codex de ~15 mil para ~6.3 mil tokens por chamada |
| M03 | dfd1ade | 15/12/2026 | Relatório separa confirmados que a API pública não reproduziu | scan boto3 |  |
| M04 | b70dc35 | 17/12/2026 | Resultado errado pelo oráculo de valor (--scan-value-held) e perfil completo | ideia de bugs além de exceção |  |
| M05 | 82d5c18 | 17/12/2026 | Marca de stub cobre objetos inventados para atributos de self | boto3_flush_valor (falso positivo UnprocessedItems) | reavaliação sem LLM: o UnprocessedItems passaria a DEPENDS_ON_LIBRARY no boto3 e no _flush |
| M06 | 483baed | 17/12/2026 | Nova tentativa na detecção quando o Codex estoura o tempo | botocore (suspeita virou PIPELINE_ERROR por timeout) |  |
| M07 | aa0ce96 | 17/12/2026 | B28: marca None inventado pelo harness (INVENTED_NONE) | boto3 (6 de 7 pistas por None inventado) | reavaliação sem LLM: 6 dos 8 confirmados do boto3 viram INVENTED_NONE |
| M08 | 1bc84bf | 17/12/2026 | Marca chave ausente inventada pelo harness (INVENTED_KEY) | botocore (9 confirmados e nenhum real) | reavaliação sem LLM: 4 dos 5 KeyError do botocore marcados; com o None 8 de 9 viram pista |
| M09 | bc6a78b | 17/12/2026 | Para o reparo quando especificação e recusa do ESBMC se repetem (--stop-repeated-repair) | tokens de síntese de boto3 + boto3_parte2 + botocore | estimativa: evitaria 41 de 281 chamadas (~14% dos tokens de síntese) |
| M10 | 3a77d82 | 17/12/2026 | Teto de tempo de ESBMC por programa (--esbmc-budget) | chalice com Claude (uma hipótese passou de 20 min) |  |
| M11 | 0e68ffc | 18/12/2026 | Grafo resolve self.x.metodo() e marca exceção que escapa de um try do autor (caller_handlers) | botocore#3917 e chalice#2220 | botocore: +39 funções com chamador conhecido; 2 dos 8 confirmados marcados |
| M12 | 542d907 | 18/12/2026 | A chamada pública roda confinada como os outros workers | revisão de segurança |  |
| M13 | 37737d3 | 18/12/2026 | Registro por execução (execucoes.jsonl, comando no relatório) e mapa de scans e melhorias | pedido de Fernanda: mapear todo scan e melhoria para a quali | mostrou 2 scans com o Claude falhos e scans rodados com o pipeline sem commit |
| M14 | 062c599 | 18/12/2026 | Uma regra só para "este except pega esta exceção?" (B1; requests.ConnectionError deixa de passar pelo ConnectionError nativo) | revisão do caller_handlers (botocore#3917) |  |
| M15 | 75294d1 | 18/12/2026 | Registra se replays e chamadas públicas rodaram isolados da rede (S2) | revisão de segurança |  |
| M16 | 8926a4f | 18/12/2026 | pytest do replay sem config, conftest e plugins das pastas acima (S3) | revisão de segurança |  |
| M17 | fb726e8 | 18/12/2026 | ESBMC morto por falta de memória vira ESBMC_OUT_OF_MEMORY, não ESBMC_ERROR (B29) | aws-cli (ESBMC passou de 11 GB em find_bucket_key) |  |
| M18 | cface2e | 20/12/2026 | Filtros de falsos positivos no CONFIRMED: partial_timeout passa pelos filtros, INVENTED_NONE rastreia laços sobre coleções e falhas em _Opaque viram DEPENDS_ON_LIBRARY | triagem dos 5 scans AWS de 19/12 (chalice, sagemaker, aws-sam-cli, aws-lambda-builders) | reavaliação sem LLM: 5 de 8 CONFIRMED falsos positivos filtrados (62,5%); bug real botocore#3917 preservado |
| M19 | 0295187 | 20/12/2026 | Leitor de Violated property ignora linhas 'called from' do ESBMC 8.9+ (desbloqueia --unwind automático no master) | comparação ESBMC 8.8 x master 9333e84 (33 casos presos em artifact/unwind=5) | 3 de 3 amostras testadas no ESBMC 8.9.0 recuperaram o veredito real (violation) que antes virava artifact |
| M20 | d1aaa71 | 20/12/2026 | B30: reexecução automática no CPython confinado (sem rede) quando o ESBMC recusa ou não decide (--cpython-fallback, ligado no perfil completo; separado de CONFIRMED como REPRODUCED_CPYTHON) | caso chalice#2222 (LLM_ONLY) e pedido de Fernanda para ser automático | medição offline sem LLM: chalice 31 LLM_ONLY -> 7 falsos positivos barrados e 3 pistas (2 na função real chalice#2222); aws-lambda-builders 38 -> 3 pistas |
| M21 | c4fda2c | 20/12/2026 | Suporte universal a qualquer LLM/SLM (backend openai_compat, leitura de OLLAMA_BASE_URL, limpeza de <think> na síntese, fallback de response_format), prompt caching e retry na API Anthropic e higiene de segurança | auditoria do repositório pedida por Fernanda (20/12) | suíte offline 2331 passam (0 falhas); prompt caching Anthropic ativado no prompt de sistema fixo sem alterar o texto |
| M22 | 8297d10 | 22/12/2026 | _esbmc_end_path passa a ser definida antes da chamada que roda o programa (sem mover linhas) | bloco 00 do BugsInPy com o ESBMC 8.9.0 master c5ba260110 | 30 de 118 programas do bloco 00 tinham a função depois da chamada, o que dá NameError no ESBMC novo; em bip_scrapy_18 o NameError sumiu; efeito nos vereditos ainda não medido |

## Quais melhorias estavam no código de cada scan

✓ = o commit da melhoria já estava no pipeline do scan; · = não estava; ? = commit desconhecido.

| Pasta | M01 | M02 | M03 | M04 | M05 | M06 | M07 | M08 | M09 | M10 | M11 | M12 | M13 | M14 | M15 | M16 | M17 | M18 | M19 | M20 | M21 | M22 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `extensao/claude/caller_handlers` | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | · | · | · | · | · | · | · | · | · | · | · | · |
| `scan_amazon_2026-11-22/pyathena` | · | · | · | · | · | · | · | · | · | · | · | · | · | · | · | · | · | · | · | · | · | · |
| `scan_amazon_claude_2026-12-17/chalice` | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | · | · | · | · | · | · | · | · | · | · | · | · |
| `scan_amazon_claude_2026-12-19/aws-sdk-pandas` | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | · | · | · | · | · |
| `scan_amazon_codex_2026-12-15/aws-cli` | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | · | · | · | · | · | · | · | · | · | · | · | · |
| `scan_amazon_codex_2026-12-15/aws-lambda-builders` | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | · | · | · | · | · |
| `scan_amazon_codex_2026-12-15/aws-sam-cli` | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | · | · | · | · | · |
| `scan_amazon_codex_2026-12-15/aws-sdk-pandas` | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | · | · | · | · | · |
| `scan_amazon_codex_2026-12-15/boto3` | ✓ | ✓ | ✓ | · | · | · | · | · | · | · | · | · | · | · | · | · | · | · | · | · | · | · |
| `scan_amazon_codex_2026-12-15/boto3_flush_valor` | ✓ | ✓ | ✓ | ✓ | · | · | · | · | · | · | · | · | · | · | · | · | · | · | · | · | · | · |
| `scan_amazon_codex_2026-12-15/boto3_parte2` | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | · | · | · | · | · | · | · | · | · | · | · | · |
| `scan_amazon_codex_2026-12-15/botocore` | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | · | · | · | · | · | · | · | · | · | · | · | · |
| `scan_amazon_codex_2026-12-15/chalice` | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | · | · | · | · | · |
| `scan_amazon_codex_2026-12-15/powertools` | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | · | · | · | · | · |
| `scan_amazon_codex_2026-12-15/sagemaker` | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | · | · | · | · | · |
| `scan_chalice_claude_2026-12-17` | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | · | · | · | · | · | · | · | · | · | · | · | · |
| `scan_powertools_claude_2026-12-17` | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | · | · | · | · | · | · | · | · | · | · | · | · |
| `scan_pyathena_lote2_2026-12-13/a24` | ? | ? | ? | ? | ? | ? | ? | ? | ? | ? | ? | ? | ? | ? | ? | ? | ? | ? | ? | ? | ? | ? |
| `scan_pyathena_lote2_2026-12-13/base` | · | · | · | · | · | · | · | · | · | · | · | · | · | · | · | · | · | · | · | · | · | · |
