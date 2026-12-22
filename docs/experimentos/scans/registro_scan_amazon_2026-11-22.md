# Registro de scans em repositórios da Amazon: 22/11/2026

Registro técnico de trabalho. Os resultados vêm do pipeline com LLM e ESBMC e precisam de conferência
manual antes de qualquer conclusão. Uma issue foi aberta nesta rodada, no ESBMC (abaixo).

## Configuração

- Alvos (clones em `~/alvos`, atualizados com `git pull --ff-only`):
  - PyAthena, commit `703aaad82bfc` (o repositório mudou de dono para `pyathena-dev/PyAthena`);
  - boto3, commit `7c4ea12f1336`;
  - botocore, commit `4c688659d4a2`.
- Verificação feita antes: nenhum dos três está arquivado, todos tiveram push nos últimos 30 dias e nenhum tem aviso de descontinuação no README.
- Pipeline: commit `c1ccd3f` mais alterações ainda não commitadas (lista abaixo). O relatório de cada scan grava `config.pipeline.dirty`.
- ESBMC: 8.7.0, binário `~/esbmc-master/build/src/esbmc/esbmc`, só com Z3. O código vinha do commit `e902ad6d39` com uma modificação local ainda não commitada em `converter_stmt.cpp` (tratamento de desempacotamento). Ela foi commitada depois (`b8ee5b9c8c`); o binário usado nesta rodada pode não ser idêntico ao desse commit.
- Modelo: `claude_cli` com `sonnet`. Comando: `scripts/scan_amazon_2026-11-22.sh REPO` com `ESBMC=... YES=1 LIMIT=40`. Cada scan analisa as 40 primeiras funções do ranking por PageRank, com contexto do repositório, prefiltro e dedupe.
- Saídas em `artifacts/scan_amazon_2026-11-22/` (fora do git): `pyathena/`, `boto3/`, `botocore/`, e as listas de issues e PRs abertos de cada repositório em `duplicatas/`.

## Cobertura

Cada scan cobre só uma parte pequena das funções selecionáveis: PyAthena 40 de 1815, boto3 40 de 297, botocore 40 de 1988. O resultado é uma amostra enviesada para o topo do ranking, não uma varredura do repositório.

## PyAthena (concluído)

25 hipóteses enviadas ao ESBMC: 2 `CONFIRMED`, 1 `UNVALIDATED`, 1 `OTHER_FAILURE`, 1 `ESBMC_TIMEOUT`, 20 `LLM_ONLY`.

- Os 2 `CONFIRMED` são `KeyError` em chaves de resposta do S3 que o serviço sempre devolve (`entry['Prefix']` e `response['Body']`). Um deles está em `benchmarks/`. Não são defeitos do projeto.
- Dos 20 `LLM_ONLY`, o único que conferi no código foi `S3Core.call`: `os_error` devolve sempre um `OSError`, então o `TypeError` apontado não ocorre. Os demais foram julgados pela explicação da LLM e pelo contrato (entrada inválida do usuário, tipo errado vindo de chamador interno, ou tipo que o Athena não devolve). Não foram reproduzidos no módulo real.
- 6 dos 20 caíram por `MISSING_DEPENDENCY` (nomes de outros módulos ou de `TYPE_CHECKING` ausentes no recorte).

## boto3 e botocore

Em andamento no momento deste registro: boto3 na etapa de verificação (30 de 47 hipóteses), botocore ainda não iniciado. O scan do boto3 foi interrompido uma vez por queda da sessão e retomado com `--resume`.

- 4 hipóteses de `ResourceFactory` terminaram em `ESBMC_ERROR` por `SIGSEGV` do ESBMC. O mesmo reprodutor mínimo (`artifacts/scan_amazon_2026-11-22/esbmc_sigsegv_dict_metodo.py`) trava o binário usado: método que faz `attrs[s] = self.mk(s)` com `attrs: dict[str, str]`. A versão com função livre e a atribuição de constante não travam. A busca por issue ou PR igual não achou nada, mas a busca do GitHub é limitada. **Confirmado em build limpo do master `e014e7039f` (23/11/2026, checkout sem a branch de desempacotamento, Z3):** o
  reprodutor trava igual, o programa roda sem erro no CPython, e não há issue igual (busca em issues abertas e fechadas
  com label `python`). Issue aberta por Fernanda com a autorização dada na conversa: esbmc/esbmc#10960.

## Alterações no pipeline nesta rodada

Feitas com testes que falham sem a alteração (2068 testes passam, sem o arquivo de integração com o ESBMC real; ruff e mypy sem erros):

1. Doze erros de tipo corrigidos em `scan/pipeline.py`, `verify/astutil.py` e `verify/source_replay.py`, só anotações.
2. O scan ignora pastas `test_*` e `*_tests` (como `test_tools`).
3. O relatório do scan grava o commit do repositório analisado e do pipeline, com indicação de árvore modificada.
4. Anotação que cita um nome importado só sob `TYPE_CHECKING` (`url: URL`) deixa o módulo verificado, como já acontecia com anotações em texto. Em 5 dos 6 casos de `MISSING_DEPENDENCY` do PyAthena, a pré-verificação deixou de rejeitar.
5. Membro de resultado de classe importada (`S3ClientError(e).os_error`) passa a ter stub no plano. Resolve o sexto caso.
6. Seção "Rodar o scan" no `README.md`.

7. **Revisão de contrato dos `CONFIRMED`** (`review_confirmed`, backend `claude_cli`): para cada confirmação isolada, a LLM
   recebe a função, os chamadores mostrados, a exceção e os valores que o harness escolheu, e responde se um chamador
   real consegue provocar a falha (`plausible`) e, se não, a causa (`invalid_input`, `library_contract`, `stub_value`,
   `other`). O veredito do ESBMC não muda; o resumo marca cada confirmação como **plausível** ou **provável falso
   positivo** e lista as plausíveis primeiro. Motivo: nos três scans nenhum `CONFIRMED` virou issue (os dois do PyAthena
   são chaves de resposta do S3 que o serviço sempre devolve). Conferido à mão em três casos: os dois `CONFIRMED` do
   PyAthena saíram como `library_contract` e um defeito sintético (`text.split()[0]` com chamador que repassa linhas
   vazias) saiu como `plausible`. Com um docstring que declarava a precondição, o mesmo caso saiu como `invalid_input`,
   o que é coerente. São poucos casos: não é medida de precisão.
8. Resumo do scan com seção "Retidas pela LLM com entrada concreta".

Ainda não medido: se (4) e (5) aumentam os casos decididos pelo ESBMC, e quantos `CONFIRMED` a revisão de contrato
descarta ou mantém numa rodada completa. Isso exige rodar de novo.

## Pendências

- Terminar boto3 e botocore e triar os `CONFIRMED` e `LLM_ONLY` contra o código real.
- O teste `test_member_esbmc_refuses_is_stubbed_and_the_rest_of_re_kept` falha com o ESBMC 8.7.0, porque ele já aceita `re.sub`. Decidir se atualiza ou remove o teste.
- `benchmarks/` ainda não está em `NON_PRODUCT_DIRS`.
- Antes de qualquer issue: conferir duplicatas (listas em `duplicatas/` e busca de fechadas), contrato do projeto e se o repositório não está arquivado.

## Uso de IA

Claude Code executou os scans e os comandos, leu o código dos alvos, escreveu as alterações do pipeline e este registro. A interpretação dos achados e a decisão de relatar são de Fernanda. Não houve revisão humana independente ainda.

## Medição da revisão de contrato dos `CONFIRMED` (23/11/2026)

Script: `scripts/medir_revisao_contrato.py`. Casos: os 13 `CONFIRMED` da rodada congelada dos 47 bugs (8 batem com o
defeito esperado) e 3 falsos positivos já triados à mão (2 do PyAthena, 1 do boto3). Saídas em
`artifacts/scan_amazon_2026-11-22/medida_revisao_contrato*.json`.

| Prompt | Defeitos reais mantidos como plausíveis | Falsos positivos conhecidos rejeitados | Outros 5 confirmados (sem rótulo) |
|---|---|---|---|
| 1ª versão (entrada "fora do contrato" rejeitada com facilidade) | 4 de 8 | 3 de 3 (medido na checagem inicial) | 2 plausíveis, 3 rejeitados |
| 2ª versão (caso de borda de dado externo conta como plausível) | **8 de 8** | **3 de 3** | 3 plausíveis, 2 rejeitados |

A 1ª versão derrubava defeitos que os maintainers corrigiram de fato (string vazia de sensor, `min == max` no gpiozero,
hora NMEA curta). A 2ª foi ajustada depois de ver esses 8 casos, então o resultado é de desenvolvimento, não prova de
generalização. Só o conjunto de teste pequeno (16 casos) foi usado.

## Variante A23 do prompt de detecção

`A23` ("nenhum achado é uma resposta válida", mesmo critério de alcance da revisão) não substitui a A1 no padrão do
scan até ser medida. Script: `scripts/medir_prompt_deteccao.py` (recall nas funções com defeito conhecido dos 47 e
hipóteses por função nas 40 primeiras do PyAthena). Resultado na seção seguinte.

## Achado do botocore já corrigido por terceiro (23/11/2026)

O scan do botocore trouxe uma hipótese retida com entrada concreta: `botocore.utils.merge_dicts`, na chamada recursiva
`merge_dicts(dict1[key], dict2[key])` (linha 849), perde o `append_lists`. Conferido no código real do master
`4c68865` (21/11) em CPython: `merge_dicts({'a': {'x': [1]}}, {'a': {'x': [2]}}, append_lists=True)` devolve
`{'a': {'x': [2]}}`, e a documentação da função diz que as listas são concatenadas e que o aninhamento é arbitrário.
O nível raiz funciona (`{'x': [1, 2]}`). Os testes do projeto cobrem só o nível raiz.

**Não abrir issue:** o PR aberto boto/botocore#3883 ("Pass append_lists through nested merge_dicts calls", de outra
pessoa, criado em 21/11/2026) corrige exatamente isso. Ele diz que `boto3/resources/collection.py` usa o `merge_dicts`
com `append_lists=True`. É um defeito real de resultado errado, sem exceção, que o ESBMC não vê; só a leitura da LLM
o apontou. Vale como evidência de que o passo de hipóteses retidas com entrada concreta acha defeito real.

Melhoria feita a partir disso: `--scan-duplicates` (`scan/remote_duplicates.py`) busca no GitHub, com `gh`, issues e PRs
abertos e fechados que citam o nome da função de cada confirmação plausível e de cada achado retido com entrada
concreta, e o resumo mostra "possível duplicata". Uma busca que falha aparece como "não conferida", nunca como
"sem duplicata". Aplicada de forma automática a partir do lote 2 (`scripts/scan_amazon_lote.sh`).

## Leitura dos achados até aqui (23/11/2026)

O pipeline está achando defeitos reais em código da Amazon/AWS, mas os que apareceram já tinham correção em andamento
por outras pessoas:

| Achado | Onde | O que a conferência mostrou |
|---|---|---|
| `merge_dicts` perde `append_lists` na chamada recursiva (resultado errado, sem exceção) | botocore, achado pelo scan | defeito real reproduzido; PR aberto boto/botocore#3883 (21/11/2026) já o corrige |
| `get_seasonality` com `ZeroDivisionError` em `"0h"` | awslabs/gluonts#3343, caça manual de agosto | issue aberta por Fernanda; dois PRs ligados (#3344 e #3352) |
| `SIGSEGV` em atribuição a item de `dict` dentro de método | ESBMC (não é da Amazon), achado pelo scan do boto3 | issue aberta esbmc/esbmc#10960 |

Duas conclusões para o texto, sem exagerar: (1) o passo de hipóteses retidas com entrada concreta achou um defeito que o
ESBMC não pode ver, e outra pessoa chegou ao mesmo defeito de forma independente, o que dá evidência externa de que
a hipótese era correta; (2) em bibliotecas muito ativas, o defeito tende a já ter correção em andamento, então a busca
de duplicatas (agora automática com `--scan-duplicates`) precisa vir antes de qualquer relato, e o tempo entre achar e
relatar importa. Nenhum dos dois é medida de precisão: são casos isolados.

## Resultado da medição da A23 (23/11/2026)

Funções com defeito conhecido da rodada congelada dos 47 (49 funções) e as 40 primeiras do PyAthena (sem defeito
conhecido). "Recall" aqui é só "a função recebeu ao menos uma hipótese", que é fraco: não confere se a hipótese é a
do defeito conhecido. A primeira medição da configuração atual teve 16 erros em 49 chamadas e foi refeita só nas funções
com erro (`scripts/remedir_prompt_deteccao_erros.py`).

| Configuração | Funções com defeito conhecido com hipótese | Hipóteses por função (defeito conhecido) | PyAthena: funções com hipótese | PyAthena: hipóteses por função |
|---|---|---|---|---|
| Atual (A1, A2, A12) | **47 de 49** | 2,31 | 22 de 40 | 0,95 |
| A23 (A2, A12, A23) | 33 de 49 | 1,08 | **3 de 40** | **0,07** |

A A23 corta quase todo o alarme em funções sem defeito conhecido, mas perde 14 das funções com defeito conhecido
(e não ganha nenhuma). Isso é o risco que a literatura aponta (efeito de enquadramento, ver
`base_literatura_revisao_contrato_2026-11-23.md`). **Decisão:** não adotar a A23 no padrão do scan. O padrão continua
com a A1 (alto recall) e o filtro fica depois da detecção, na revisão de contrato dos `CONFIRMED`, que manteve os 8 de
8 defeitos reais e rejeitou os 3 falsos positivos conhecidos. Limites: uma rodada por função, um só modelo (sonnet), e
a medição de recall é fraca.

**Descartado no botocore:** `_PrefixTrie._remove_item` (hipótese retida) ignora em silêncio um valor não associado a uma
chave que existe, embora o docstring diga que levanta `ValueError`. Pela API pública (`HierarchicalEmitter.unregister`)
o comportamento é tolerante de propósito: `tests/unit/test_hooks.py::test_unregister_does_not_exist` exige que
desregistrar duas vezes não levante exceção. A divergência é só do docstring de uma classe privada; não vale issue.

## Candidatos do powertools (23/11/2026, scan ainda em andamento)

- `MetricManager.serialize_metric_set` com `dimensions` explícito não inclui a dimensão `service`: **descartado**. Nenhum
  chamador de produção passa o parâmetro, e o dicionário explícito substitui o padrão por desenho.
- `_object_attributes` (máscara de dados) descarta atributos de `__slots__` com nome de dois sublinhados
  (`__segredo`), enquanto objetos com `__dict__` os mantêm com o nome alterado. Reproduzido pelo `DataMasking.erase`,
  sem duplicata. **Estreito, sem vazamento (o campo some da saída)**: rascunho em
  `docs/projeto/rascunhos_issues/powertools_data_masking_slot_privado.md`, para Fernanda decidir.

## Issue aberta no botocore (23/11/2026)

**boto/botocore#3884**: `CSMSerializer._truncate` (`botocore/monitoring.py`) imprime o texto truncado onde a mensagem de
debug diz "maximum length of %s" e o tamanho máximo onde diz o valor (argumentos de `logger.debug` trocados).
Reproduzido em CPython no master `4c688659d4a2` (botocore 1.44.9): o log sai como
`Truncating following value to maximum length of xxxxxxxxxx: 4`. Sem duplicata (buscas em issues e PRs, abertos e
fechados). Defeito de uma linha, só no log de debug; a autorização veio da regra de Fernanda ("reproduzível e bug real").

**Como foi achado, sem exagero:** o pipeline marcou `_truncate` como `CONFIRMED` com `text=None` (`len(None)`), que é
entrada inválida e **não** é o defeito. O defeito veio de ler a função e os chamadores durante a conferência desse
falso positivo. Os outros 3 `CONFIRMED` do botocore (`EventAliaser._alias_event_name` com `event_name=None`,
`_build_initial_shape` e `_get_streaming_body` com `KeyError` em modelo de serviço malformado) foram lidos como entrada
inválida, no mesmo padrão do boto3. O `CONFIRMED` do powertools (`parse_api_gateway_arn('')`) também: o `methodArn` do
evento do API Gateway nunca vem vazio.

## botocore, primeiro lote concluído (23/11/2026, 02:57)

30 hipóteses enviadas ao ESBMC, 7 retidas pela LLM: 5 `CONFIRMED`, 2 `NOT_CONFIRMED`, 2 `SPEC_FAILED`, 7 `ESBMC_TIMEOUT`,
1 `ESBMC_ERROR`, 10 `LLM_ONLY`, 3 `BOUND_INCONCLUSIVE`. A revisão de contrato marcou os **5 `CONFIRMED` como provável
falso positivo** (4 `invalid_input` e 1 `stub_value`: `event_name` e `extra` nunca são `None` para os chamadores,
`model` vem do construtor de formas, `payload` vem do JSON do modelo de serviço). Coincide com a leitura manual feita
antes do resultado da revisão para esses casos, o que é um uso real e coerente do filtro, mas também só 5 casos.
Defeitos reais do botocore neste lote: `merge_dicts` (já tem PR #3883) e o log trocado de `_truncate` (issue #3884).

## powertools, primeiro lote concluído (23/11/2026, 03:22)

23 hipóteses enviadas ao ESBMC, 9 retidas: 1 `CONFIRMED`, 2 `UNVALIDATED`, 3 `OTHER_FAILURE`, 1 `ESBMC_TIMEOUT`, 13 `LLM_ONLY`,
3 `BOUND_INCONCLUSIVE`. O `CONFIRMED` (`parse_api_gateway_arn('')`) saiu como provável falso positivo pela revisão de
contrato (o `methodArn` do API Gateway é sempre um ARN completo). As 2 hipóteses retidas com entrada concreta são as
duas já avaliadas acima (`serialize_metric_set`, descartada; `_object_attributes`, rascunho estreito). Sem issue aberta
no powertools.

## aws-sdk-pandas: 4 hipóteses retidas com entrada concreta (23/11/2026, checkout `4883154` de 18/11)

Todas de "resultado errado", onde o ESBMC não enxerga. Conferidas no módulo real em CPython e contra os testes do projeto:

| Função | Reproduz? | Leitura |
|---|---|---|
| `neptune.flatten_nested_df(..., include_prefix=False)` | sim: coluna `_a` em vez de `a` | **intencional**: `tests/unit/test_neptune.py` exige `row["_~properties_name"]`. Descartado. |
| `opensearch._resolve_fields` descarta objeto vazio (`{"a": {}}`) | sim | consistente com o achatamento do pandas; sem contrato dizendo o contrário. Descartado. |
| `_arrow._extract_partitions_from_path` com raiz que contém `k=v` | sim: `s3://b/year=2020/` como raiz ainda devolve a partição `year` | o `replace(f"{path_root}/", "")` nunca casa, porque `path_root` já termina em `/` (vira `//`). Comportamento antigo e sem teste; a intenção é ambígua (incluir o `year` pode ser desejado). **Não aberto**; candidato para Fernanda decidir. |
| `list_to_arrow_table` com `pa.schema([])` | não testado | caso obscuro (esquema vazio é falso em `if not schema`). Não conferido. |

## Balanço das hipóteses retidas com entrada concreta (6 scans, 9 candidatos)

Defeito real e correto: 1 (`merge_dicts`, já com PR de terceiro). Real mas estreito ou ambíguo: 3 (`_object_attributes`,
`_extract_partitions_from_path` e o `row` sem nomes do PyAthena). Não é defeito (contrato do projeto, teste que afirma o
oposto ou consistente com a biblioteca): 4 (`_PrefixTrie._remove_item`, `serialize_metric_set`, `_resolve_fields`,
`flatten_nested_df`). Não conferido: 1 (`list_to_arrow_table`).
É uma amostra de 9, sem intervalo de confiança; serve só para dizer que a seção rende candidatos que valem leitura, e
que a conferência contra os testes do projeto e o contrato descartou quase metade deles.

## Melhoria a partir do aws-sdk-pandas: testes do projeto no resumo (23/11/2026)

Três das quatro hipóteses retidas do aws-sdk-pandas só foram descartadas lendo os testes do projeto (o teste de
`flatten_nested_df` afirma o comportamento que a LLM chamou de erro). O resumo do scan agora lista, para cada achado
apresentado (confirmação não rejeitada e hipótese retida com entrada concreta), até três linhas dos testes do projeto
que citam a função (`scan/project_tests.py`), ou diz que nenhum teste a cita. Não precisa de rede nem de LLM. Conferido
nos checkouts reais: `flatten_nested_df` lista `tests/unit/test_neptune.py` (linhas 84, 89 e 94), `merge_dicts` lista
`tests/unit/test_utils.py`, e `_resolve_fields` e `_extract_partitions_from_path` não são citadas por nenhum teste.
Limite: casar pelo nome da função pode listar testes de outra função de mesmo nome; por isso o texto pede conferência.

## aws-sdk-pandas, primeiro lote concluído (23/11/2026, 06:41)

45 hipóteses enviadas ao ESBMC, 12 retidas: 2 `CONFIRMED`, 1 `ESBMC_MISSED`, 1 `UNVALIDATED`, 5 `ESBMC_TIMEOUT`, 36 `LLM_ONLY`.
Dos 2 `CONFIRMED`, a revisão de contrato marcou `secretsmanager.get_secret` como provável falso positivo (`client` é o
valor sem restrição do stub) e `_utils.chunkify` como **plausível**: `chunkify(..., max_length=0)` levanta
`ZeroDivisionError`, alcançável pela API pública em `wr.data_api.rds.to_sql(chunksize=0)` (reproduzido com conexão
simulada). É entrada inválida sem validação (o pandas levanta `ValueError`), do mesmo tipo do gluonts#3343. Rascunho em
`docs/projeto/rascunhos_issues/aws_sdk_pandas_rds_to_sql_chunksize_zero.md`, **não postado** (estreito). Os testes do
projeto que citam `chunkify` só a simulam (`patch`), não testam o zero.

## botocore, segundo lote (23/11/2026, 06:42)

29 hipóteses enviadas ao ESBMC, 6 retidas, nenhuma retida com entrada concreta: 5 `CONFIRMED`, 2 `UNVALIDATED`,
1 `NOT_CONFIRMED`, 5 `ESBMC_TIMEOUT`, 3 `ESBMC_ERROR`, 12 `LLM_ONLY`, 1 `BOUND_INCONCLUSIVE`. A revisão de contrato marcou
4 dos 5 `CONFIRMED` como provável falso positivo (`KeyError` em dicionário interno montado pelo próprio botocore,
`scale_constant == 0` que é constante positiva). O quinto, `SigV4Auth.scope` com `credentials=None`, saiu como
**plausível, mas é falso**: conferido em CPython, `SigV4Auth(None, ...).add_auth` e `SigV4QueryAuth(None, ...).add_auth`
levantam `NoCredentialsError` antes de chegar a `scope`. Nenhum achado reportável neste lote.

Leitura sobre a revisão de contrato, até aqui (PyAthena, boto3, botocore x2, powertools, aws-sdk-pandas): dos `CONFIRMED`
revisados, a maioria foi marcada como falso positivo e conferiu à mão; 2 saíram "plausíveis" (`chunkify` e `SigV4Auth.scope`),
um deles falso. A causa provável é que o revisor vê só até 3 linhas ao redor de cada chamada e não vê a guarda do chamador (no caso
da `scan`, o `if self.credentials is None: raise` de `add_auth`). A extração de guardas que o pipeline já tem
(`verify/caller_facts.py`) trata guardas sobre argumentos, não sobre atributos de `self`, então não resolve esse caso
sem mudança; é melhoria possível, ainda não feita nem medida.

## Esqueleto do JSON de especificação (23/11/2026, `scripts/medir_esqueleto_especificacao.py`)

Ideia: nas primeiras respostas de especificação rejeitadas por formato (48 hipóteses nas varreduras da Amazon/AWS e na
rodada dos 47), 78 de 119 problemas eram "stub sem tipo de retorno", isto é, a LLM esquecia chaves que o prompt listava.
Testei se entregar um esqueleto do JSON com todas as chaves exigidas (a LLM só preenche os tipos) evita isso, inspirado
na transformação em máquina de estados do Model-Bench (arXiv 2604.01851), que aproxima a entrada da forma da saída.

Medição offline, só a checagem de formato (`prepare_spec`), sem ESBMC, 16 hipóteses cuja 1ª resposta tinha sido rejeitada,
uma chamada por braço, mesmo contexto nos dois (sem o grafo do repositório):

| Braço | Respostas que passam no formato | Tokens |
|---|---|---|
| Prompt atual | 9 de 16 | 684 mil |
| Com esqueleto | 12 de 16 | 682 mil |

Leitura: **o problema original não se reproduziu**. Nenhuma das 32 respostas reaplicadas teve "stub sem tipo de retorno",
nem sem o esqueleto: a omissão era intermitente. As 3 hipóteses que mudaram de rejeitada para aceita tinham outras causas
(duas suposições mal formadas e um JSON com texto extra), que o esqueleto não ataca diretamente; a instrução junto
("deixe assumptions vazio, salvo se o código garantir") pode ter ajudado. Com 16 casos e uma amostra por braço, 9 contra
12 não se distingue de variação. **Decisão: não alterar o prompt de especificação.** Custo igual nos dois braços.

## Achado de custo: o modo isolado do claude_cli (23/11/2026)

As varreduras da Amazon/AWS rodaram **sem** `--claude-isolated`. Medida direta numa mesma chamada de especificação:
com o modo isolado, **16 mil tokens**; sem ele, **87 mil**. Sem o modo, cada chamada carrega o contexto do próprio Claude
Code (ferramentas, skills, servidores MCP e os arquivos `CLAUDE.md` do repositório). O perfil congelado dos 47 bugs já
usa o modo isolado; as varreduras não usaram, o que (a) multiplicou o consumo da assinatura por 3 a 5 e (b) deixou o
modelo ver as instruções do projeto, o que é uma diferença de configuração em relação à rodada dos 47. Os scripts de
scan (`scan_amazon_2026-11-22.sh` e `scan_amazon_lote.sh`) agora passam `--claude-isolated`. As varreduras já feitas
precisam dessa ressalva no texto. Não medi se o resultado das hipóteses muda com o modo isolado.

## Correção: o conjunto novo já tinha sido rodado (23/11/2026)

Eu havia dito que faltava a primeira rodada completa do conjunto novo (`dataset/bugs_novos_2026-11-17`). Estava errado: em
17/11 os 14 casos foram rodados em quatro lotes (`artifacts/pgene601/bugs_novos_2026-11-17/`, resumo em `RESUMO.md`), no perfil
`congelado`, variantes A1 e A2, Sonnet 5.5, ESBMC 8.6.0 (master `f389d9f`), **sem `--bound` (padrão 20)** e com ~4,3 milhões de
tokens. Pela regra de acerto por função (os `avaliacao_funcoes.md` de cada lote): **1 de 14** apontado e reproduzido com a
exceção esperada e confirmado pelo ESBMC (solis #448); bleak #1809 foi confirmado, mas com outra exceção (KeyError em vez de
AttributeError), então não conta. Nos 47 que orientaram o desenvolvimento foram 13 reproduzidos e 8 confirmados (28% e 17%).
Diferenças de configuração em relação à rodada dos 47: `--bound` 20 contra 5, ESBMC build `linux` contra `bw`, lotes de 3 a 4
casos. Com 14 casos não dá para concluir: o intervalo de 95% (Wilson) é 1% a 31% para 1 de 14, contra 17% a 42% para 13 de 47 e 9% a 30% para 8 de 47. O
teste exato de Fisher dá p = 0,16 (13 de 47 contra 1 de 14, reproduzidos) e p = 0,67 (8 de 47 contra 1 de 14, confirmados pelo ESBMC),
ou seja, **a diferença não é estatisticamente distinguível**; o sentido é o esperado de um conjunto de desenvolvimento enviesado, mas não é evidência.
Por isso **não rodei de novo** (a regra do protocolo é "só vale a primeira rodada completa"). Uma repetição agora, com o `HEAD`
e o ESBMC mais novo, só faria sentido como rodada 2 para estimar variação, e custaria perto de 4 milhões de tokens.

## Delineamento: o que repetir (skill experimental-design, 23/11/2026)

A unidade independente do estudo é o **bug**; as execuções do modelo sobre o mesmo bug são réplicas técnicas, não independentes.
Repetir os 47 mede a variação de execução do modelo (útil para dizer se 8 contra 9 confirmados é ruído), mas não amplia a evidência
sobre generalização e é pseudorreplicação se lido como tal. Para estimar uma taxa de acerto de bugs novos com margem de ±10 pontos
(95%) são necessários cerca de 25 bugs independentes se a taxa verdadeira for de 7%, 49 se for de 15% e 81 se for de 30%.
Hoje há 14 casos no conjunto novo (3 pendentes de rotulagem). Pelo delineamento, o melhor ganho de evidência é **aumentar o conjunto
independente**, com regra de escolha registrada antes de rodar, e não repetir o conjunto de desenvolvimento. Se o professor pedir
estimativa de variação, a repetição só vale como rodada 2 do mesmo código (tag `v2-congelado-2026-11f`), e deve ser declarada como tal.
