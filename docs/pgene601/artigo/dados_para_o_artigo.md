# Dados para o artigo (montado em 23/11/2026)

Só números e fontes, sem interpretação. O texto e as conclusões são da autora. Tudo foi calculado dos arquivos citados, sem chamar LLM. Itens marcados **A CONFERIR** dependem de leitura ou decisão dela.

## 1. Conjuntos de defeitos

| Conjunto | Defeitos | Projetos | Tipos de exceção esperada | Fonte |
|---|---:|---:|---|---|
| 47 da disciplina | 47 | 21 | TypeError 10, IndexError 7, AttributeError 7, ValueError 6, struct.error 5, UnboundLocalError 4, KeyError 4, ZeroDivisionError 3, UnicodeDecodeError 1 | `dataset/disciplina_pgene601/ground_truths.json`, `docs/projeto/ORIGEM_DOS_47_BUGS.md` |
| 14 novos | 14 (3 pendentes não rodados) | 11 | TypeError 7, AttributeError 4, KeyError 2, ValueError 1 | `dataset/bugs_novos_2026-11-17/ground_truths.json`, `artifacts/pgene601/bugs_novos_2026-11-17/RESUMO.md` |

Cada defeito dos 47 vem de um pull request aceito. A contagem de 21 projetos foi conferida (prefixo do identificador do caso).

## 2. Rodada de referência nos 47

Rodada `congelado-2026-11-16-r1`: commit do pipeline `f086e22` (tag `v2-congelado-2026-11f`), ESBMC 8.6.0 (`de72a905e0`), claude-sonnet-5-5 via `claude_cli`, limite de laços `--unwind 5` (corrigido em 25/11: não são 5 voltas de reparo; o reparo do JSON tem até 3 tentativas e o self-healing até 3 rodadas), 180 s por verificação. Concluída (última linha de `status.log`: saída 0).

| Medida | Valor |
|---|---:|
| Hipóteses do modelo | 106 |
| Bugs com hipótese apontada (apoio) | 47 de 47 |
| Apontados e reproduzidos (função, com a exceção esperada) | 13 de 47 |
| Confirmados pelo ESBMC (subconjunto dos 13) | 8 de 47 |
| Reproduzidos só pelo CPython | 5 de 47 |
| Chamadas ao modelo | 560, 11,4 milhões de tokens (equivalente a US$ 42 de API; cobrança real por assinatura) |

Onde cada bug parou (cada bug aparece uma vez, no estágio mais avançado):

| Estágio | Bugs |
|---|---:|
| Confirmado: ESBMC provou e CPython reproduziu a exceção esperada | 8 |
| Reproduzido no CPython com a exceção esperada, sem prova do ESBMC | 5 |
| ESBMC confirmou um erro, mas não a exceção esperada | 5 |
| ESBMC apontou um erro que o CPython não validou | 5 |
| ESBMC não aceitou o programa de teste | 20 |
| Sem decisão: limite de voltas ou de tempo | 3 |
| ESBMC não encontrou violação | 1 |
| **Total** | **47** |

Fontes: `artifacts/pgene601/congelado-2026-11-16-r1/RELATORIO_BUGS.md`, `avaliacao_funcoes.md`, `commit.txt`, `status.log`.

Avisos de método que acompanham esses números (de `avaliacao_funcoes.md`): o nível "apontado" não discrimina localização, porque todas as funções oferecidas estão nos rótulos; a reprodução ocorre no harness e não prova alcance no código real; o conserto como juiz não foi medido nesta rodada.

Histórico de rodadas anteriores (06/11 a 11/11) e quais valem: `docs/pgene601/artigo/tabela_experimentos.md`. Só a de 06/11 é classificada como fora da amostra.

## 3. Linhas de comparação nos 47 e nos 14 novos

Regra comum de mypy e Pylint: conta como acerto uma mensagem na linha do gabarito ou numa linha de `crash_expressions` da versão com bug. Os testes dos PRs contam quando falham na versão com bug e passam na corrigida. O pipeline é medido por função. As unidades diferem, e a tabela deve dizer isso.

| Método | 47 bugs | 14 novos | Observação |
|---|---:|---:|---|
| mypy 2.1.0, padrão | 2 | 2 | nos 47, nenhum dos 2 descreve o bug (`Cannot determine type` e `float` em variável `int`); nos 14: `bn_ddt4all_1722` e `bn_pyxcp_288` |
| mypy `--check-untyped-defs` | 5 | 2 | nos 47, 3 dos 5 com mensagem certa; nos 14, os mesmos 2 do modo padrão |
| Pylint 4.1.4, padrão, regra da linha | 8 | 5 | maioria é mensagem de estilo que cai na linha por acaso |
| Pylint padrão, mensagem trata do defeito e some na corrigida | 3 | 3 | **A CONFERIR** (leitura minha das mensagens, sem segundo avaliador) |
| Pylint `-E` | 2 | 3 | |
| Testes dos PRs | 10 de 11 com teste Python | não medido | 36 dos 47 não têm teste Python no PR |
| Pipeline, apontado e reproduzido | 13 | 1 | 14 novos: ver seção 4 |
| Pipeline, confirmado pelo ESBMC | 8 | 1 | |

Ruído (mensagens por arquivo): mypy 619 mensagens em 36 dos 47 arquivos; Pylint padrão 78,8 por arquivo nos 47 e 228,4 nos 14 novos; Pylint `-E` 4,7 e 4,6.

Fontes: `artifacts/pgene601/mypy-2026-11-03/mypy_cps.json`, `artifacts/pgene601/mypy-bugs-novos-2026-11-23/mypy_novos.json`, `artifacts/pgene601/pylint-2026-11-23/RESUMO.md`, `artifacts/pgene601/pytest-2026-11-03/`, `artifacts/pgene601/tabela-comparacao-parcial.md`, `scripts/pgene601_mypy_baseline.py`, `scripts/pgene601_pylint_baseline.py`.

Acertos do Pylint que tratam do defeito (para conferir na leitura): 47: `cps_pythoncan_1293`, `cps_pyserial_820`, `cps_udsoncan_198`. 14 novos: `bn_ddt4all_1722`, `bn_pyxcp_288`, `bn_pymavlink_1245`.

## 4. Os 14 casos novos

| Medida | Valor | Fonte |
|---|---|---|
| Rodados | 14 (11 projetos); 3 pendentes (nome de função do registro não bate com o código) | `RESUMO.md` da pasta |
| Apontado e reproduzido, por função | 1 de 14 (solis #448) | `registro_scan_amazon_2026-11-22.md`, seção "Correção: o conjunto novo já tinha sido rodado" |
| Confirmado limpo pelo ESBMC | solis #448 (`TypeError`, replay em CPython reproduziu) | idem |
| Confirmado com ressalva | bleak #1809 (timeout e `KeyError` de stub, não o bug original; não contar sem revisão) | `RESUMO.md` |
| Intervalo de Wilson para 1 de 14 | cerca de 1% a 31% | cálculo na seção de delineamento do registro |
| Comparação com a rodada dos 47 (13 de 47) | Fisher p = 0,16 e 0,67 nas duas versões da conta; não se distinguem | idem |

Papel deste conjunto no artigo: teste pequeno fora da amostra. É decisão dela como apresentá-lo.

## 5. Varredura em repositórios reais

### 5.1 Funil da Amazon/AWS (scans de 22 e 23/11)

Todos com claude_cli e sonnet, ESBMC 8.7.0 (`~/esbmc-master/build/src/esbmc/esbmc`), 40 primeiras funções por PageRank, contexto do repositório, prefiltro e dedupe. Contagens abaixo calculadas dos `scan_report.json` em `artifacts/scan_amazon_2026-11-22/`.

| Repositório | Funções | Hipóteses | Retidas pela LLM (entrada concreta) | CONFIRMED | LLM_ONLY | ESBMC_TIMEOUT |
|---|---:|---:|---:|---:|---:|---:|
| PyAthena | 40 | 25 | 13 | 2 | 20 | 1 |
| boto3 | 40 | 47 | 9 | 1 | 25 | 6 |
| botocore, lote 1 | 40 | 30 | 7 | 5 | 10 | 7 |
| botocore, lote 2 | 40 | 29 | 6 | 5 | 12 | 5 |
| powertools | 40 | 23 | 9 | 1 | 13 | 1 |
| aws-sdk-pandas | 40 | 45 | 12 | 2 | 36 | 5 |
| aws-lambda-builders | 40 | 35 | 7 | 1 | 27 | 3 |
| **Total** | **280** | **234** | **63** | **17** | **143** | **28** |

Outros vereditos no total: BOUND_INCONCLUSIVE 10, OTHER_FAILURE 9, UNVALIDATED 9, ESBMC_ERROR 8, NOT_CONFIRMED 7, SPEC_FAILED 2, ESBMC_MISSED 1.

Cobertura: PyAthena 40 de 1815 funções, boto3 40 de 297, botocore 40 de 1988. É uma amostra do topo do ranking, não uma varredura completa.

Nota: o `registro_scan_amazon_2026-11-22.md` fala em 16 `CONFIRMED`; a soma dos relatórios dá 17 (o aws-lambda-builders entrou depois). **A CONFERIR** qual número citar; o relatório é a fonte primária.

Revisão de contrato dos CONFIRMED: ver o registro, seções "Medição da revisão de contrato" (8 de 8 defeitos reais mantidos e 3 de 3 falsos positivos rejeitados na rodada dos 47) e "Leitura sobre a revisão de contrato". Dos CONFIRMED da Amazon/AWS, nenhum virou defeito significativo; um caso de entrada inválida sem validação virou rascunho (aws-sdk-pandas, `chunksize=0`).

Lotes de 22/11 sem `--claude-isolated`: consumiram mais da cota (16k contra 87k tokens por chamada com o modo isolado). Os scripts passaram a usar o modo isolado depois.

### 5.2 Scans em projetos ciberfísicos (17 e 18/11)

Executados com Codex (modelos e backend variam por rodada; **A CONFERIR** o modelo exato de cada uma antes de citar). Fonte: `docs/experimentos/scans/registro_scan_cps_2026-11-17.md` e `registro_scan_cps_2026-11-18.md`.

| Projeto | Funções | Resultado resumido |
|---|---:|---|
| Oh So Smart | 5 | 10 hipóteses verificadas, nenhuma confirmada |
| DonkeyCar | 5 + 3 + 3 | confirmações em `map_range` e `map_range_float` (extremos iguais) |
| SimGlucose | 3 | 4 `LLM_ONLY`, nenhuma confirmação formal |
| MAVSDK-Python | 3 | 6 `LLM_ONLY`, 1 `UNVALIDATED` |
| CARLA (PythonAPI) | 3 | 8 hipóteses, 1 `CONFIRMED` isolada |
| PyModbus | 3 | interrompido; 3 `LLM_ONLY` |
| python-control | 1 | nenhuma hipótese ao ESBMC |
| MAVProxy | 8 | nenhuma `CONFIRMED` |
| gpiozero | 20 | 15 hipóteses, 2 `CONFIRMED` (configuração degenerada, mesma classe de issue antiga), 5 `REPRODUCED_CPYTHON` |
| paho-mqtt | 20 | 15 hipóteses, 4 `REPRODUCED_CPYTHON`, 8 `LLM_ONLY` |
| python-snap7 | 20 | 17 hipóteses, 1 `CONFIRMED` (contrato de protocolo, não defeito) |
| canopen | 20 | 25 hipóteses verificadas |
| enviro | 20 | 26 hipóteses; as 11 retidas descartadas pela revisão de contrato |

Varreduras anteriores (pymodbus, pyserial, GPS, Glue, Secrets Manager): `docs/pgene601/artigo/tabela_scans.md` e `docs/experimentos/scans/achados_scans_para_artigo_2026-11-12.md`. Nelas, os `CONFIRMED` automáticos foram falsos positivos em 5 de 5 casos analisados (2 do GPS, 3 do SAM).

### 5.3 Issues em projetos de terceiros: reprodução no ESBMC e estado (conferido em 25/11/2026)

Reprodução posterior no ESBMC, em 24 e 25/11, com o binário `~/esbmc-master/build` (se identifica como 8.7.0; compilado em 23/11 às 11:02; **A CONFERIR** a versão exata). Harness escrito à mão, sem LLM, em `artifacts/pgene601/reproducao_issues_2026-11-25/`. "exceção": o ESBMC acha o erro sem que se diga o que esperar. "assert": a expectativa vem do texto da issue, não do ESBMC.

| Issue | Projeto | Defeito | Reprodução no ESBMC | Estado e PR |
|---|---|---|---|---|
| #1256 | DonkeyCar | divisão por zero em `map_range` | exceção (já no pipeline) | aberta, sem PR |
| #1257 | DonkeyCar | `max_duty=0` | exceção (`ZeroDivisionError` em `map_range_float` e `map_range`) | aberta, sem PR |
| #101 | SimGlucose | limite do eixo deixa dado recente fora | assert | aberta, sem PR |
| #10328 | CARLA | route polygon se auto-intersecta | não aplicável (geometria com servidor) | fechada, duplicata do PR #10174 |
| #691 | canopen | `file_info={}` mutável reaproveitado | assert | aberta, sem PR |
| #692 | canopen | `%m` no lugar de `%M` | não reproduziu (`strftime` não suportado) | aberta, sem PR |
| #979 | paho-mqtt | mensagem usa `property` em vez do nome | assert | aberta, PR #981 de outra pessoa |
| #2140 | python-can | `load_config` altera o dict do chamador | assert | fechada, PR #2142 fechado |
| #2141 | python-can | `GetValue` com condição sempre verdadeira | assert | fechada, PR #2143 fechado |
| #893 | cantools | `KeyError` em frame multiplex | não reproduziu (acesso a dict sem tipo) | fechada, PR #894 fechado |
| #132 | Adafruit GPS | 12º satélite perdido | assert | aberta, PR #133 de outra pessoa |
| #3085 | pymodbus | `Log.build_msg` com string vazia | exceção (`IndexError`) | fechada, PR #3087 da autora, mesclado |
| #3884 | botocore | log com argumentos trocados | assert | aberta, PR #3885 de outra pessoa |
| #3343 | gluonts | `ZeroDivisionError` em `get_seasonality` | exceção | aberta, PRs #3344 e #3352 de outras pessoas |
| #1221 | statsforecast | `ZeroDivisionError` com `h=0` | exceção | fechada, PRs #1222 e #1224 fechados |
| #552 | prettytable | `left_padding_width=0` ignorado | assert | aberta, PR #553 de outra pessoa |

Contagem: 5 por exceção, 8 por assert, 2 não reproduziram, 1 não aplicável (total 16). Harnesses em `artifacts/pgene601/reproducao_issues_2026-11-25/`. Oito issues já receberam, no texto principal, uma frase sobre o ESBMC (sem versão): gluonts, statsforecast, pymodbus, python-can (2), prettytable, GPS e paho. As demais (DonkeyCar 1257, simglucose, canopen 691, botocore) ainda **não foram editadas**.

Canal pelo qual cada defeito chegou (ESBMC, só CPython ou leitura da LLM): registrado só para DonkeyCar #1256 (ESBMC), SimGlucose #101, CARLA, canopen, paho, GPS, botocore e gluonts (leitura), pymodbus (só CPython). ~~A CONFERIR para python-can, cantools, DonkeyCar #1257, prettytable e statsforecast.~~ Conferido pela IA em 28/11/2026 nos registros (a autora confirma):
- python-can #2140 e #2141: leitura. As duas estão em "Suspeitas do LLM que o ESBMC não verifica" de `artifacts/cps/python-can/relatorio.md` (`load_config` e `GetValue`).
- cantools #893: ESBMC. `tester.py::Message._filter_expected_message` está em "Confirmados isolados" de `artifacts/cps/cantools/relatorio.md`; a issue é sobre `expect` com `KeyError` em frame multiplex (`docs/experimentos/scans/registro_scan_cps_2026-11-18.md`, linha 14). Na reprodução manual posterior, o ESBMC não reproduziu.
- DonkeyCar #1257: ESBMC na função base. `map_range_float` está como `CONFIRMED` em `artifacts/scan_donkeycar_lote2/scan_report.json`; a extensão para as classes L298N foi executada no CPython pela autora (`registro_scan_cps_2026-11-17.md`, item 2).
- prettytable #552: leitura. Está em "Suspeitas do LLM que o ESBMC não verifica" de `artifacts/cps/pyvisa/relatorio.md` (padding com `or 1`, no código copiado pelo pyvisa).
- statsforecast #1221 e gluonts #3343: **não vieram do pipeline**. Busca manual de 27 e 28/08/2026, anterior ao scan (`docs/literatura/leituras_recomendadas.md`, linha 459; `registro_scan_amazon_2026-11-22.md`, linha 121).

Resumo: ESBMC 3 (DonkeyCar 1256 e 1257, cantools 893); CPython 1 (pymodbus); leitura 10 (SimGlucose, CARLA, canopen 691 e 692, paho, GPS, python-can 2140 e 2141, botocore, prettytable); manual 2 (gluonts, statsforecast). Em CPS: 12 (sem gluonts, statsforecast, botocore e prettytable). A coluna "Origem" foi adicionada a `tab:issues` em 28/11.

Observação que o próprio registro faz e que cabe nas ameaças à validade: o canal "ESBMC" aparece em poucas issues; a maioria veio da leitura da LLM com conferência manual, e o ESBMC participou mais como confirmação formal em funções isoladas.

### 5.4 Issues e PRs no repositório do ESBMC (conferido em 25/11/2026)

42 issues abertas pela autora, todas do frontend Python: 39 fechadas, 3 abertas (#10207 `bytearray`, #10792, #10960). 6 PRs mesclados: #9072, #9173, #9304, #10419, #10835, #10955. Agrupamento por título (leitura da IA, **A CONFERIR**): falha do próprio ESBMC 11, erro de execução não detectado 11, semântica modelada de forma incorreta 6, falso alarme 3, construção recusada 10, contraexemplo sem o valor 1. A origem de cada issue (pipeline, investigação de recusa ou uso manual) só está registrada para #10833 (investigação de recusa) e #10960 (pipeline, boto3).

### 5.5 Evolução das rodadas nos 47

Fonte: `tabela_experimentos.md`. 06/11: 5 pela expressão, 8 pela função, 38 com hipótese certa (fora da amostra). 07/11: 5, 8, 38. 08/11: 9, 14, 36. 09/11: 9, 14, 37. 11/11: 9, 15, 37. 16/11 (pipeline congelado): 13 reproduzidos e 8 confirmados, 47 de 47 com hipótese (apoio). As colunas das rodadas antigas e a da última usam critérios diferentes (regra por função de 14/11); explicar no texto antes de comparar.

### 5.6 Hipóteses que não chegaram ao ESBMC nos scans de CPS (calculado em 25/11/2026)

Fonte: `artifacts/cps/*/scan_report.json` (scans de 17 e 18/11), campo `detection` (hipóteses verificáveis e retidas). "Enviadas": candidatas que seguiram para especificação e ESBMC. "Retidas": achados que **não** foram enviados ao ESBMC, por dois mecanismos distintos: (a) o detector marcou o achado como não verificável (decisão do modelo de linguagem); (b) o pré-filtro determinístico descartou (checagem barata por regras, sem LLM).

| Projeto | Funções | Enviadas | Retidas | por (a) detector | por (b) pré-filtro |
|---|---:|---:|---:|---:|---:|
| canopen | 20 | 25 | 9 | 6 | 3 |
| cantools | 20 | 13 | 7 | 7 | 0 |
| enviro | 20 | 26 | 11 | 0 | 11 |
| gpiozero | 20 | 15 | 15 | 15 | 0 |
| gps | 39 | 35 | 21 | 21 | 0 |
| paho-mqtt | 20 | 15 | 8 | 3 | 5 |
| python-can | 20 | 13 | 9 | 9 | 0 |
| python-snap7 | 20 | 17 | 13 | 2 | 11 |
| pyvisa | 20 | 10 | 7 | 7 | 0 |
| **Total (9 scans)** | **199** | **169** | **100** | **70** | **30** |

Do total de 269 achados, 100 (37,2%) não chegaram ao ESBMC. Por scan, a fração vai de 26% (canopen) a 50% (gpiozero).

**O que isso permite afirmar e o que não permite:**
- Permite: parte dos achados do detector não foi enviada ao ESBMC (100 de 269 nesses 9 scans).
- Não permite: dizer que isso reduziu **tempo ou custo** da verificação. Não há linha de base (todas as hipóteses enviadas ao ESBMC), nem medida do tempo do ESBMC por hipótese nesta conta. As 70 retidas pelo detector eram achados que ele julgou **não verificáveis**; não se sabe quanto custariam.
- Os scans de CPS foram feitos com Codex e modelos variam por rodada (**A CONFERIR** antes de citar).
- Nos 47 (`congelado-2026-11-16-r1`) e nos scans do pyserial, todas as hipóteses seguiram para a verificação (não há triagem que retire hipóteses antes do ESBMC), então não servem para essa conta.

### 5.7 Fonte sobre o custo da verificação formal (do fichamento, a conferir lendo o artigo)

Nº 2 do fichamento (Tihanyi et al., arXiv 2503.10784): o resumo diz que métodos de verificação formal "often face scalability challenges when applied to complex, real-world programs". Isso sustenta **escalabilidade em programas complexos**, não "cara, demorada e que depende de muito hardware". Nº 5 (Agentic Model Checking, arXiv 2605.21434): o custo por consulta cresce com o espaço de estados de uma função (verificação modular). Ler os dois antes de citar.

### 5.8 Oráculo de valor (defeitos sem exceção)

O pipeline tem um oráculo de valor (`src/research_pipeline/verify/value_oracle.py`): o LLM escreve uma pós-condição (`violated_property`), o ESBMC procura uma entrada que a viole, o CPython reexecuta e, só na avaliação, a versão corrigida deve mantê-la. Vereditos: `VALUE_VIOLATION`, `VALUE_CONFIRMED`, `PROPERTY_REJECTED`. Uso registrado: rodada `v2/final-2026-10-17` (1 `VALUE_CONFIRMED`, 5 `VALUE_VIOLATION`, 3 `PROPERTY_REJECTED`). Nos 47 e nos scans de CPS não há veredito de valor (os 47 têm todos uma exceção esperada). Na reprodução manual das issues (seção 5.3), os `assert` foram escritos por mim a partir do texto da issue, não pelo oráculo do pipeline.

### 5.9 O que o EVA diz (resumo do portal da Universidade de Manchester, conferido em 25/11/2026)

Verificação formal de Python é difícil "devido à natureza dinâmica e às construções semânticas ricas"; o EVA usa um LLM para traduzir Python em C e o ESBMC verifica; avalia em 23 programas com bugs plantados; o orquestrador detectou todos; limitado a programas de 15 a 50 linhas, laços limitados e estruturas de tamanho estático. **O resumo não afirma que o LLM sozinho ou a verificação formal sozinha sejam ruins.** Se isso estiver no corpo do artigo, só lendo.

## 6. Itens que ainda precisam de decisão ou conferência dela

1. Leitura das mensagens do Pylint (seção 3).
2. Modelo e backend exatos das rodadas de CPS (seção 5.2).
3. Canal de python-can, cantools, DonkeyCar #1257, prettytable e statsforecast (seção 5.3). Versão exata do ESBMC usado nos scans e na reprodução manual.
4. 16 ou 17 `CONFIRMED` na Amazon/AWS (seção 5.1).
5. Se os 3 casos pendentes dos 14 novos ficam fora, com a explicação no texto, ou se o nome da função é corrigido e eles são rodados.
6. Se a rodada dos 47 é repetida (só com custo estimado e autorização dela; a rodada 1 é a única completa com o pipeline congelado).

## Anotações de tipo nas 47 funções (contagem de 29/11/2026)

Feita pela IA (Claude Code) a pedido de Fernanda, com o módulo `ast` do Python, em
`dataset/disciplina_pgene601/funcao_com_bug` (47 arquivos, 21 projetos). Contados os parâmetros
de todas as funções de cada arquivo, sem `self` e `cls`.

| Situação do arquivo | Arquivos |
|---|---|
| nenhum parâmetro anotado | 24 |
| só `self` (atributos do objeto também sem tipo) | 11 |
| todos os parâmetros anotados | 11 |
| parte anotada | 1 |

Parâmetros anotados: 16 de 64. Mesmo anotados, alguns usam tipos que o ESBMC-Python não trata
(por exemplo `Generator[Message, None, None]` e `Dict[str, Any]` no python-can).
Usado em artigo.tex, início do Método.

## Bônus do ESBMC na seleção e taxa de confirmação (29/11/2026)

Conta feita pela IA (Claude Code): coluna "bônus" de `docs/pgene601/cps_preselecao_2026-10-12.md` e
`cps_candidatos_extra_2026-10-12.md` cruzada com `evaluation.by_function` das rodadas r1 (16/11), r2 e r3.

| Grupo | Defeitos | Reproduzidos r1/r2/r3 | Confirmados ESBMC r1/r2/r3 |
|---|---|---|---|
| com bônus | 19 | 5 / 4 / 5 | 3 / 3 / 4 |
| sem bônus | 27 | 8 / 7 / 6 | 5 / 4 / 4 |
| parcial | 1 | 0 / 0 / 0 | 0 / 0 / 0 |

Decisão da autora (29/11): não entra no artigo. Fica como resposta se perguntarem na apresentação.
