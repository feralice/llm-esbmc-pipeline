


# Resumo para o orientador: resultados dos scans na AWS, ESBMC e plano da qualificação (20/12/2026)

> **Nota de preparo e revisão:** documento organizado com apoio de IA (Antigravity / Gemini 4 Neon, a partir do
> resumo de 17/12 e dos registros de 18 a 20/12) a pedido de Fernanda. Os pontos centrais, a leitura dos resultados
> na AWS (Seção 3), as perguntas ao orientador (Seção 6) e a declaração de uso de IA (Seção 7) foram revisados com
> Fernanda em 20/12/2026; recomenda-se uma leitura integral final antes do envio ao orientador.
> A versão anterior (`RESUMO_PARA_ORIENTADOR_2026-12-17.md`) foi preservada para manter o histórico.

---

## 1. O trabalho em poucas linhas e prazos

- **Objetivo (rascunho de Fernanda em 10/12, ainda não é a redação final):** construir um fluxo automático
  (pipeline) que usa modelos de linguagem (LLMs) para apontar possíveis defeitos em código Python real e usa um
  verificador formal de modelos (ESBMC-Python) para confirmar os defeitos e filtrar alarmes falsos. O principal
  desafio técnico é preparar o código real para que o verificador consiga analisá-lo sem alterar o comportamento
  do programa.
- **Pergunta central (estrutura escolhida por Fernanda em 10/12; redação sugerida pelo assistente):** a verificação
  com o ESBMC remove os alarmes falsos da LLM sem perder os defeitos reais?
- **Análise descritiva complementar:** de cada 100 defeitos reais, quantos a LLM encontra, quantos o ESBMC aceita e
  confirma, e em qual etapa o pipeline perde os demais.
- **Sub-pergunta:** qual forma de montar o programa de teste (chamado de *harness*, um pequeno código auxiliar que
  chama a função analisada com entradas simbólicas) confirma mais defeitos reais sem esconder falhas?
- **Limite do método (concordado por Fernanda em 10/12):** a confirmação pelo ESBMC é forte quando produz uma
  entrada concreta que faz o programa falhar; já o resultado "seguro" vale apenas dentro do limite de repetições de
  laços e do tempo usado na busca, e não constitui prova matemática completa.
- **Prazos (informados por Fernanda):** concluir experimentos até **31/01/2027**, dedicar fevereiro à escrita e
  realizar a qualificação até **março de 2027** (abril como limite máximo).

---

## 2. Varreduras em projetos reais da AWS (15 a 20/12/2026)

A pedido de Fernanda (15/12), foram executadas varreduras automáticas (scans) em repositórios Python abertos da
Amazon Web Services (AWS), com foco em encontrar defeitos reais reportáveis. Como esses repositórios não possuem
gabarito prévio de bugs, essas rodadas servem para testar o pipeline em código real e registrar problemas encontrados,
mas **não permitem medir quantos defeitos reais deixaram de ser encontrados**.

Todas as rodadas principais usaram o ESBMC v8.8.0 (versão oficial fixa para manter comparabilidade) e um teto de
até 2 suspeitas enviadas ao ESBMC por função para economizar cota. Quatro varreduras (`aws-cli`, `chalice`,
`sagemaker-python-sdk` e `aws-sam-cli`) usaram também foco em entradas externas e segurança no pedido à LLM
(decisão de Fernanda em 17/12).

### Resumo dos scans principais concluídos e em andamento

| Repositório AWS | Modelo usado na varredura | Estado em 20/12 | Funções analisadas | Suspeitas levadas ao ESBMC | Confirmadas pelo ESBMC | Defeito real aberto em issue? |
|---|---|---|---:|---:|---:|---|
| `boto3` (lote 1 + lote 2) | Codex | concluído | 20 + 60 | 25 + 91 | 5 + 1 | Sim: **1** (`boto3#4891`, visto ao ler o código na triagem) |
| `botocore` | Codex | pausado por cota (22/64) | 22 (parcial) | parcial | parcial | Sim: **2** (`botocore#3915` e `botocore#3917`) |
| `aws-cli` | Codex | concluído | 40 | 73 | 2 | Não (os 2 confirmados eram alarmes falsos) |
| `chalice` (Claude + Codex) | Claude (20) e Codex (40) | concluído | 20 + 40 | 19 + 73 | 1 + 1 | Sim: **2** (`chalice#2220` e `chalice#2222`, ambos de suspeitas recusadas pelo ESBMC) |
| `sagemaker-python-sdk` | Codex | concluído | 40 | 69 | 2 (+1 valor) | Não (alarmes falsos; 1 divergência menor não reportável) |
| `aws-sam-cli` | Codex | concluído | 40 | 67 | 1 (+1 valor) | Não (1 candidato fraco ainda não reportado) |
| `aws-lambda-builders` | Codex | concluído | 40 | 72 | 2 | Sim: **1** (`aws-lambda-builders#1004`, de suspeita não verificada pelo ESBMC) |
| `aws-sdk-pandas` | Claude | pausado por cota (22/41) | 22 (parcial) | parcial | em andamento | Ainda não triado |
| `powertools` | Codex / Claude | aguardando cota | 0 | 0 | 0 | Ainda não executado |

*Situação das cotas em 20/12:* o limite semanal do Claude foi atingido em 20/12 às 01:58 (renovação prevista para
21/12 à 00:00) e o limite semanal do Codex renova em 24/12 às 15:21.

---

## 3. Seis bugs reais encontrados e reportados em projetos da AWS

Todos os 6 defeitos abaixo foram **conferidos manualmente no código-fonte original, reproduzidos em execução real
no Python** (sem depender de dados inventados pelo programa de teste) e verificados quanto a duplicatas antes da
abertura da issue com autorização de Fernanda.

| Issue | Defeito encontrado (resumo simples) | Origem no pipeline | O ESBMC confirmou? | Situação no GitHub (20/12) |
|---|---|---|---|---|
| `boto/boto3#4891` | No escritor em lote do DynamoDB (`BatchWriter`), itens pendentes são perdidos se uma chamada de envio falhar | Leitura do código durante a triagem de outro alarme | Não (o ESBMC confirmou um alarme falso na mesma função) | Aberta (rótulos `bug`, `p2`; reabre problema de 2019) |
| `boto/botocore#3915` | Estrutura de prefixos (`_PrefixTrie`) não remove a folha ao apagar um elemento | Suspeita retida antes do ESBMC (`held`) | Não | Aberta (rótulos `bug`, `p3`) |
| `boto/botocore#3917` | Erro de chave ausente (`KeyError`) ao decodificar token de paginação (`TokenDecoder._path_get`) | Confirmada pelo ESBMC no programa extraído (`CONFIRMED`) | **Em parte** (confirmou a exceção no programa extraído; reprodução pela interface pública feita à mão) | Aberta (rótulos `bug`, `p3`; issue reescrita citando o ESBMC) |
| `aws/chalice#2220` | Geração de política de acesso falha ao tratar `"Principal": "*"` | Suspeita recusada pelo ESBMC (`LLM_ONLY`) | Não (ESBMC recusou o programa) | Aberta |
| `aws/chalice#2222` | Erro interno (`AttributeError`) no `chalice deploy` quando ocorre falha de SSL, timeout de conexão ou proxy | Suspeita recusada pelo ESBMC (`LLM_ONLY`) | Não (ESBMC recusou leitura de `.args` em exceção; originou `esbmc#12543`) | Aberta |
| `aws/aws-lambda-builders#1004` | Leitura de `package.json` e arquivos de trava do `npm` sem `encoding="utf-8"` quebra builds ou vaza dependências de desenvolvimento no Windows | Suspeita retida antes do ESBMC (`held`) | Não | Aberta em 20/12 |

### O que esses números permitem e não permitem afirmar (avaliação validada por Fernanda em 20/12)

- **Permitem afirmar:** o fluxo combinado levou à identificação e reprodução de **6 bugs reais** em bibliotecas
  amplamente usadas da AWS (3 já reconhecidos com rótulo de bug pelos mantenedores), além de revelar dezenas de
  limitações concretas no verificador ESBMC-Python (seção 4).
- **Não permitem afirmar:** que o ESBMC sozinho esteja confirmando bugs de ponta a ponta nesses projetos grandes.
  Entre os 6 bugs reais abertos, o ESBMC confirmou a exceção de **1** deles (`botocore#3917`, com reprodução pública
  feita à mão), enquanto quase todos os alarmes marcados como `CONFIRMED` nas varreduras da AWS eram falsos positivos
  causados por valores inventados pelo programa de teste (como passar `None` ou uma chave de dicionário ausente sem
  que o código real permita isso). Os outros 5 bugs reais surgiram de suspeitas que o ESBMC não conseguiu verificar
  (`LLM_ONLY` ou `held`) ou da leitura do código durante a triagem.
- **Implicação direta para o pipeline:** esses resultados motivaram duas frentes técnicas do trabalho: (1) os
  filtros automáticos para marcar valores inventados (`None`, chaves ausentes e objetos simulados) e reduzir falsos
  positivos, e (2) a proposta de reexecutar automaticamente no Python real as suspeitas que o ESBMC recusa, mantendo
  esse resultado separado das confirmações formais do verificador (seção 5).

---

## 4. Contribuições ao ESBMC-Python e comparação v8.8 vs código mais recente

### 4.1. Issues abertas no repositório do ESBMC

Ao aplicar o pipeline a código Python real, foram abertas **53 issues** no repositório `esbmc/esbmc`:
- **50 issues já foram corrigidas** e fechadas pelos mantenedores (incluindo o lote de dezembro, corrigido por pull
  requests abertos depois das issues).
- **1 issue foi fechada como não planejada** (`#9091`, sobre exibir o valor concreto de textos simbólicos no
  contraexemplo).
- **2 issues seguem abertas:** `#10207` (suporte a `bytearray`) e `#12543` (alarme falso ao ler `Exception(...).args`,
  aberta em 19/12 a partir do caso `chalice#2222`, que já recebeu o pull request `#12571`, integrado ao ramo principal
  em 19/12).

*Observação sobre versões:* as varreduras da AWS rodaram com a versão oficial v8.8.0 (fixa para comparabilidade),
mas toda nova issue no ESBMC passou a ser testada no código mais recente do dia antes de ser aberta.

### 4.2. Comparação direta: ESBMC v8.8.0 vs código mais recente (19/12)

A pedido de Fernanda ("repetir com o master"), o código mais recente do ESBMC de 19/12 (versão de desenvolvimento
8.9.0, commit `9333e84`, compilado com o solver Bitwuzla 0.9.0 e Z3) foi comparado diretamente com a versão oficial
v8.8.0 nos **307 programas de teste já gerados** em 5 varreduras (`chalice`, `aws-cli`, `sagemaker-python-sdk`,
`aws-sam-cli` e `boto3`), sem nenhuma chamada nova de LLM. A versão v8.8.0 foi reexecutada no mesmo ambiente como
controle.

- **Resultados idênticos:** 244 de 307 programas (79,5%).
- **Resultados diferentes:** 63 de 307 programas (20,5%).
- **Separação das 63 diferenças por causa real (conferida nos logs brutos):**
  1. **33 casos (52%) causados por mudança de formato na saída do ESBMC 8.9.0:** a versão nova passou a imprimir uma
     linha extra (`called from file ...`) antes da mensagem de limite de laços (*unwinding assertion*). O leitor de
     saída do nosso pipeline interpretou essa linha de forma errada e não acionou o aumento automático do limite de
     laços (deixando 31 casos presos no limite inicial de 5 iterações). Portanto, **esses 33 casos não devem ser
     tratados como regressão do ESBMC** antes de ajustar o leitor do pipeline e repetir o teste.
  2. **9 casos (14%) por checagem mais rigorosa do ESBMC 8.9.0:** programas antigos continham uma função auxiliar sem
     definição; o v8.8.0 ignorava e marcava como seguro, enquanto o código mais recente passou a acusar `NameError`.
  3. **8 casos (13%) de correções reais no ESBMC:** 8 quedas internas (`SIGSEGV`) da v8.8.0 desapareceram (7 viraram
     mensagens limpas de limitação não suportada e 1 passou a ser verificado).
  4. **9 casos (14%) ligados a limite de memória/tempo:** a reexecução de controle na própria v8.8.0 também mostrou
     variação em casos pesados (12 timeouts dos scans originais viraram 6 faltas de memória, 5 violações e 1 limite
     de laços ao reexecutar fora da fila).
  5. **4 casos (6%) com indício de regressão nova no código mais recente:** 2 quedas internas novas (`SIGSEGV`) em um
     programa do `chalice` e 2 erros internos de leitura JSON em um programa do `boto3` (ainda precisam ser reduzidos
     a exemplos mínimos no código atualizado antes de abrir issue).

---

## 5. Melhorias implementadas no pipeline (15 a 20/12)

Com base nos problemas observados durante as varreduras da AWS, foram implementadas, testadas e registradas melhorias
rastreáveis no pipeline (todas desligadas por padrão para preservar a comparação controlada de uma mudança por vez
nos experimentos da qualificação, e ligadas juntas no perfil `completo` para varreduras):
- **Redução de falsos positivos no programa de teste (até M18):** marcação automática quando o bug confirmado depende
  de `None` inventado sem indício no código (inclusive vindo de elementos iterados de listas ou dicionários e
  `null` de JSON), de chave de dicionário inventada ou de objeto simulado (*stub* ou `_Opaque`); verificação se a
  exceção já é capturada por um bloco `try/except` de quem chama a função (incluindo confirmações por timeout
  parcial); checagem de reprodução por uma função pública real do projeto. Em reavaliação offline sem LLM sobre 5
  varreduras da AWS, o reforço de filtros (M18) filtrou **5 de 8 alarmes falsos `CONFIRMED` (62,5%)** preservando o
  bug real `botocore#3917` como `CONFIRMED`.
- **Compatibilidade com ESBMC 8.9+ (M19):** ajuste no leitor de saída do ESBMC para ignorar a linha `called from ...`
  dentro de `Violated property:`, recuperando o aumento automático de limite de laços nos casos testados ao vivo
  no ESBMC 8.9.0 (3 de 3 programas `artifact` recuperaram o veredito real de violação).
- **Reexecução isolada no CPython quando o ESBMC recusa (M20 / B30, flag `--cpython-fallback`):** quando o ESBMC
  recusa ou não decide o programa montado, o pipeline reexecuta o programa no CPython confinado (sem rede, Landlock
  e seccomp), aplica os mesmos filtros de valores inventados e marca casos reproduzidos como `REPRODUCED_CPYTHON`,
  **separado** de `CONFIRMED` (confirmado formalmente pelo ESBMC). Em medição offline sem LLM nos programas `LLM_ONLY`
  salvos do `chalice` (31 casos), filtrou 7 alarmes falsos e marcou 3 `REPRODUCED_CPYTHON`, dos quais 2 correspondem
  à função real da issue `aws/chalice#2222`; em `aws-lambda-builders` (38 casos), filtrou 3 dependentes de stub e
  marcou 3 `REPRODUCED_CPYTHON`.
- **Controle de custo, memória, rastreabilidade e uso com qualquer LLM/SLM:** teto de tempo por programa verificado;
  interrupção automática de reparos repetidos quando a recusa do ESBMC não muda; separação entre erro interno do
  ESBMC e falta de memória (`ESBMC_OUT_OF_MEMORY`); prompt caching na API da Anthropic; suporte ao backend genérico
  `openai_compat` (vLLM, LM Studio, llama.cpp, OpenRouter e SLMs locais com blocos `<think>...</think>`); registro
  automático por execução e geração de mapas de scans e issues.

---

## 6. O que vai para a qualificação e perguntas abertas para o orientador

O plano da qualificação segue organizado em torno do estudo principal (medir em bugs reais conhecidos onde o pipeline
perde bugs e quanto o ESBMC reduz falsos positivos frente à LLM sozinha) e do estudo secundário (defeitos de resultado
errado sem exceção), somados às contribuições no ESBMC e às evidências em projetos reais da AWS.

### Perguntas para decidir com o orientador

1. **Papel dos scans da AWS na qualificação:** os 6 bugs reais abertos e a auditoria de falsos positivos nos projetos
   da AWS entram como estudo empírico complementar na qualificação (junto ao benchmark controlado com gabarito), ou
   ficam mais enxutos na quali para aprofundar na dissertação?
2. **Pull requests para as issues abertas:** vale investir tempo agora em submeter correções (PRs) para as 6 issues
   abertas na AWS, ou priorizar os experimentos controlados do prazo de 31/01?
3. **Versão padrão do ESBMC nos experimentos:** manter a versão oficial v8.8.0 (já usada nas varreduras de dezembro)
   ou migrar para o código mais recente (8.9.0) após corrigir o leitor de saída do pipeline?
4. **Reexecução automática no Python quando o ESBMC recusa:** aprova incluir essa etapa no pipeline da qualificação,
   deixando explícita no relatório a separação entre "confirmado pelo ESBMC" e "reproduzido apenas no Python"?
5. **Conjunto de teste final (nunca visto pelo pipeline):** qual conjunto ficará reservado para a avaliação final sem
   risco de ajuste excessivo durante o desenvolvimento?
6. **Regras de classificação e métricas:** concorda em contar "seguro após simplificação" apenas como inconclusivo e
   rebaixar para "pista" confirmações que dependem de valor inventado ou sem reprodução pela interface pública?
7. **Escopo, data e formato da qualificação:** confirmação do recorte final para cumprir o cronograma (experimentos
   até 31/01, escrita em fevereiro, qualificação até março).

---

## 7. Declaração de uso de IA (rascunho a ser revisado e assinado pela autora)

Em conformidade com o guia interno do programa e com transparência sobre as ferramentas utilizadas:

- **Ferramentas e fases:**
  - **Claude Code (modelo Claude Opus 5.5)** e **OpenAI Codex CLI** foram utilizados entre 15 e 20/12/2026 para
    implementar melhorias de código escolhidas por Fernanda, executar varreduras experimentais nos repositórios da
    AWS sob autorização dela, auxiliar na triagem técnica de suspeitas e gerar resumos e mapas a partir dos relatórios.
  - **Antigravity CLI (modelo Gemini 4 Neon)** foi utilizado em 19 e 20/12/2026 para fazer a triagem das suspeitas
    não verificadas do `aws-lambda-builders`, reproduzir o defeito de codificação UTF-8 no código real, analisar os
    logs da comparação ESBMC v8.8 × master `9333e84`, implementar e medir offline as melhorias M18 a M21 sob
    autorização de Fernanda, e organizar este rascunho de relatório (inclusive sua versão `.docx`).
- **Limites e revisão humana:** a direção da pesquisa, a escolha dos experimentos, a autorização de cada issue aberta
  e a avaliação crítica dos resultados são de responsabilidade de Fernanda. As interpretações assinaladas como
  "leitura do assistente" ou "sugestão do assistente" ainda precisam ser revisadas, validadas ou modificadas por ela
  antes do envio ao orientador. Nenhuma ferramenta de IA figura como coautora.
