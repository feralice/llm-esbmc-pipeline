# O que dá para fazer com o pipeline (lista de ideias)

Criado em 08/12/2026, a pedido de Fernanda: "tem muita coisa que dá pra fazer usando o pipeline, mas
preciso decidir o que levar pra quali".

**Para que serve:** juntar num lugar só tudo o que já apareceu como possível, para Fernanda e o orientador
escolherem o que vai para a qualificação. **Não é plano.** O plano da quali continua sendo um só
(`PLANO_QUALI_2026-11-28.md`) e vai receber só o que for escolhido aqui.

**Processo combinado com Fernanda (08/12):** "precisamos mapear todas as melhorias e depois desenhar o
que vai pra quali como pesquisa mesmo, quais experimentos etc.". São duas etapas:
1. **Mapear:** passar por todas as ideias, uma a uma, e anotar a posição dela (B1 a B12 feitos em 08/12; B13 a B20 acrescentados, a revisar).
2. **Desenhar os experimentos:** para cada ideia marcada como quali, escrever pergunta, conjunto,
   comparação, medida e controle, com custo e tempo. Essa tabela é o que vai para o orientador.

**Como ler cada ideia:** o que é, a pergunta que ela responde, o que já existe, o que falta, custo e risco.
No fim de cada uma há uma etiqueta para Fernanda e o orientador marcarem:
`[ ] quali   [ ] dissertação   [ ] fora`.

**De onde veio cada ideia:** tudo foi tirado do plano da quali até 08/12. O número do item aparece como
"item N", e o detalhe está em `PLANO_QUALI_anexo_ate_2026-12-08.md`. Onde está escrito "Fernanda disse", a frase é dela. O resto é proposta do assistente, ainda não
decidida.

**Tempo disponível:** de 08/12 a 31/01 há cerca de 5 semanas e meia de trabalho (fora a pausa de 22/12 a
04/01). Fevereiro fica só para a escrita (Fernanda, 28/11). Leitura do assistente: cabe **1 estudo principal
e no máximo 1 secundário**, mais as regras de medição da parte C.

---

## Parte A. Estudos: que pergunta a quali responde

São alternativas e combinações possíveis. Cada estudo usa o pipeline de um jeito diferente.

### A1. Medir o pipeline em bugs reais conhecidos

- **O que é:** rodar o pipeline em bugs reais com a versão com bug e a versão corrigida, e medir onde ele
  acerta e onde perde.
- **Pergunta:** quantos bugs conhecidos o pipeline confirma, em que etapa perde os outros, e quantos alarmes
  falsos dá na versão corrigida?
- **Já existe:** os 47 bugs da disciplina, com três rodadas (16/11, 28/11 e 29/11); 8, 7 e 8 confirmados
  (contagem do `scripts/auditar_rodada.py`, item 27).
- **Falta:** fechar a regra de contagem (itens 27 e 29); um conjunto novo, que o pipeline nunca viu, para não
  medir no mesmo conjunto em que foi ajustado (BugsInPy, a coleta de bugs novos).
- **Custo:** cerca de US$ 42 por rodada dos 47 com Claude (rodada de 16/11).
- **Risco:** com poucos bugs, a diferença entre duas versões do pipeline pode ficar dentro da variação
  entre rodadas iguais.
- **Fernanda disse (08/12, revisão um a um):** "me incomoda os 20 recusados, o pipeline devia ter ajustado,
  teremos que ver se o ESBMC já suporta"; "os 47 foi pra matéria de ciber-físicos porque não tinha nenhum
  dataset de códigos com bugs ciber-físicos"; "podemos juntar o BugsInPy com esses 47".
- **Conferido no repositório (08/12):**
  - `dataset/bugs_reais/` já tem **289 bugs reais de 41 projetos**, com versão com bug e corrigida: 115
    rotulados à mão (85 do BugsInPy e 30 de commits) e 174 com rótulo automático do BugsInPy
    (`dataset/README.md`). É o conjunto da V2, então o pipeline também foi ajustado olhando para ele.
  - `dataset/bugs_novos_2026-11-17/`: 14 bugs de 11 projetos (3 pendentes), rodados uma vez em 17/11.
  - Juntar daria 289 + 47 = 336 bugs, mais os 14 novos.
- **Fernanda disse (08/12):** o ciber-físico "foi só recorte" da disciplina. O trabalho é sobre Python em
  geral; os 47 entram como mais um pedaço do conjunto.
- **Fernanda (08/12, mais tarde):** "esses 47 eram da matéria, queria usar um benchmark mesmo, tipo o
  BugsInPy". O BugsInPy passa a ser o conjunto principal; o papel dos 47 fica a decidir.
- **Em aberto:** qual conjunto fica de teste, que o pipeline nunca viu. **Fernanda (08/12):** "acho que os
  47 + BugsInPy, não sei". Caminhos discutidos: coleta nova com regra escrita antes (sugestão do
  assistente), separar parte dos 336, ou o resto do BugsInPy. Vai para o orientador (parte D, pergunta 4).
- `[x] quali   [ ] dissertação   [ ] fora` (marcado em 10/12 a pedido de Fernanda: "isso vamo")

### A2. Defeitos de resultado errado (sem exceção)

- **Fernanda disse (28/11):** "falei várias vezes que não queria só bug de exceção".
- **O que é:** a LLM escreve a propriedade esperada (pós-condição), o ESBMC procura uma entrada que a viole
  e o CPython confirma. Esse é o "oráculo de valor".
- **Pergunta:** a propriedade escrita pela LLM pega o mesmo defeito que uma pessoa pegaria?
- **Já existe:** o oráculo de valor (rodou só uma vez, em 17/10); os 7 `assert` escritos por Fernanda nas
  issues; os 176 bugs de resultado errado do V2; a amostra de 4 programas do QuixBugs (item 24).
- **Falta:** rodar o oráculo nos 7 `assert` e comparar; controle com a versão corrigida.
- **Fernanda disse (08/12):** para escrever os 7 `assert`, o resultado certo veio do código, "porém depende
  muito da documentação também". Liga com B11 (documentação como especificação): hoje o pipeline já passa
  trechos do README e de `docs/` ao agente que monta o programa de teste (`verify/doc_context.py`), mas não
  ao oráculo de valor.
- **Cuidado (assistente):** se a pós-condição é tirada só da função com bug, ela pode copiar o próprio bug.
  Por isso a versão corrigida precisa passar na pós-condição (controle).
- **Custo:** baixo nos 7 casos; a estimar para os 176.
- **Risco:** o oráculo foi pouco testado; a LLM pode escrever propriedade errada ou fraca demais.
- **(11/12) Decisão do assistente, a pedido de Fernanda ("n sei"): usar o QuixBugs do SV-COMP (21 pares com bug e corrigido, especificação escrita por pessoa e veredito esperado; ver B25) como conjunto secundário da A2.** A especificação da pessoa faz o papel de gabarito da propriedade, como os 7 `assert`; a LLM escreveria a propriedade sem vê-la. Cuidados: QuixBugs é antigo (memorização), os programas são modelados com entradas limitadas, e falta conferir se o ESBMC os decide com as opções certas. Fernanda pode mudar.
- `[x] quali   [ ] dissertação   [ ] fora` (marcado em 10/12 a pedido de Fernanda: "isso vamo")

### A3. Comparar modelos de LLM

- **O que é:** rodar o mesmo conjunto com modelos diferentes (Claude, GPT, Gemini, um modelo local).
- **Pergunta:** o modelo muda quantos bugs o pipeline confirma, e a que custo?
- **Já existe:** o pipeline já fala com OpenAI, Gemini, Ollama, Codex CLI e Claude CLI (`verify/llm_client.py`,
  item 15). As rodadas dos 47 usaram Claude.
- **Falta:** rodar cada modelo várias vezes no mesmo conjunto, para separar o efeito do modelo da variação
  entre rodadas.
- **Custo:** a estimar; para cada modelo, várias rodadas do conjunto inteiro.
- **Risco:** vira uma comparação de modelos sem contribuição de método; os modelos mudam rápido, e o
  resultado envelhece.
- **Fernanda disse (08/12):** o que atrai é "porque é benchmark e tal".
- **Proposta do assistente (a conferir com ela):** versão pequena, com 2 ou 3 modelos (um pago, um barato
  ou local), para mostrar que o resultado não depende só do Claude. A pergunta passa a ser "o método
  funciona com outro modelo?", e não "qual modelo é melhor?". **Fernanda (08/12): "verdade, gostei"** da
  versão pequena. Quais modelos e quantas repetições, a decidir (custo a estimar).
- `[x] quali   [ ] dissertação   [ ] fora` (marcado em 10/12 a pedido de Fernanda: "isso vamo")

### A4. Verificar código gerado por LLM

- **Ideia de Fernanda (08/12):** verificar também código gerado por LLM e tornar o método "bem genérico",
  talvez com um benchmark. Origem, nas palavras dela: "meu prof disse que isso é legal, tipo testar
  formalmente códigos gerados por LLM". O professor é **o orientador** (Fernanda, 08/12).
- **Ligação (assistente):** depende de A2, porque código gerado por LLM costuma errar no resultado, não em
  exceção. Se A2 funcionar, A4 usa o mesmo pipeline com outra origem de código.
- **O que é:** pedir a uma LLM que escreva funções de um benchmark e passar essas funções pelo pipeline.
- **Pergunta:** o pipeline acha os erros em código que uma LLM escreveu?
- **Já existe:** o pipeline aceita qualquer função Python; a amostra do QuixBugs (4 programas,
  `dataset/sv_quixbugs_amostra/`). HumanEval e MBPP são candidatos; o HumanEvalFix foi citado de memória e
  não foi conferido.
- **Achado em 08/12:** houve uma rodada do pipeline nesses programas em 07/12
  (`artifacts/quali_quixbugs_2026-12-07/`; ESBMC 8.8.0, commit `a8193ca`), que **parou por tempo esgotado duas
  vezes** (`status.log`: "saiu 124"). Não estava registrada; o anexo dizia "não rodado no pipeline".
- **Falta:** escolher o benchmark; gerar o código; usar os testes do benchmark como gabarito.
- **Custo:** a estimar.
- **Risco:** a LLM pode ter visto esses benchmarks no treino; os erros desse tipo de código costumam ser
  de resultado errado, então depende de A2; "genérico" só vale com números em mais de uma origem de código.
- `[ ] quali   [ ] dissertação   [ ] fora`

### A5. Repositórios reais sem gabarito (scans)

- **O que é:** rodar o pipeline em projetos inteiros e conferir os achados à mão.
- **Pergunta:** quantos achados sobrevivem à conferência manual, e quanto custa por mil linhas de código?
- **Já existe:** os scans de CPS (17 e 18/11) e da Amazon (22/11); as issues abertas nos projetos.
- **Falta:** medir quantos `CONFIRMED` foram descartados na conferência (item 22); medir o tempo da
  conferência; relatar "aceitos / enviados" (item 5).
- **Custo:** baixo para medir o que já foi rodado; scans novos são pagos.
- **Risco:** só uma pessoa confere, sem segundo avaliador.
- **Estado das issues em projetos (conferido em 25/11; `docs/pgene601/artigo/dados_para_o_artigo.md`,
  seção 5.3; não reconferido em 08/12):** 16 issues.
  - Com correção: pymodbus #3085, com o PR da própria Fernanda (#3087) mesclado.
  - Com PR de outras pessoas (o mantenedor ou a comunidade reconheceu): paho #979, GPS #132, botocore #3884,
    gluonts #3343 e prettytable #552.
  - De onde veio cada uma: ESBMC 3, só CPython 1, leitura da LLM com conferência de Fernanda 10, busca
    manual 2 (gluonts e statsforecast, que não vieram do pipeline).
  - Leitura do assistente: a maioria das issues veio de defeitos de resultado errado achados na leitura da
    LLM, não do ESBMC; 8 das 16 só se reproduzem no ESBMC com `assert` escrito à mão. Liga com A2.
- **Fernanda disse (08/12):** "precisamos mudar esses asserts, era pra LLM montar". Ou seja: a propriedade
  que hoje ela escreve à mão deve ser escrita pela LLM (é a A2). Os `assert` dela viram gabarito.
- **A conferir (assistente):** o plano antigo fala em `assert` em 7 de 14 issues; a seção 5.3 de
  `dados_para_o_artigo.md` fala em 8 de 16. Acertar a contagem antes de usar como gabarito.
- **(10/12) Fernanda: o scan de projeto inteiro (B14) entra na quali, então o A5 também.**
- **Fernanda (10/12):** "o método de scan é muito bom pra achar novos bugs também; só treinar com bugs já conhecidos é top pra dar medidas, mas achar novos bugs mostra que funciona muito bom". Leitura do assistente: bugs conhecidos medem; o scan mostra uso real, mede "aceitos / enviados" (sem gabarito não mede bug perdido) e ajuda contra memorização do benchmark (artigo ainda não lido; só a anotação da planilha).
- `[x] quali   [ ] dissertação   [ ] fora`

### A6. Issues no ESBMC-Python como resultado

- **O que é:** os programas que o ESBMC recusa viram exemplos mínimos e issues no ESBMC-Python.
- **Já existe:** os reprodutores em `docs/projeto/possiveis_problemas/`; a análise das 20 recusas (item 26).
  Regra de Fernanda (01/12): "só abrir se não der pra contornar". Hoje, só o reprodutor 83 é candidato.
- **Custo:** nenhum de LLM.
- **Risco:** é um resultado secundário, não responde sozinho a uma pergunta de pesquisa.
- **Fernanda disse (08/12):** "parte da quali, como contribuição pra ferramenta".
- **Números (25/11, a reconferir antes do texto):** 42 issues abertas por Fernanda no frontend Python
  (39 fechadas) e 6 PRs mesclados; o slide de 30/11 dizia 43 e 8 (item 27, ponto 5).
- `[x] quali   [ ] dissertação   [ ] fora` (marcado por Fernanda, 08/12)

---

## Parte B. Melhorias no pipeline

Servem a qualquer estudo da parte A, porque fazem o pipeline aceitar ou confirmar mais. Cada uma precisa de
uma medida de antes e depois.

### B1. Consertar as 20 recusas dos 47 (item 26)

- **Fernanda disse (01/12):** "sobre os 9 temos que melhorar nosso pipeline".
- 9 de tipo não inferido, 7 de construção não suportada, 2 de biblioteca e 2 de falha do ESBMC.
  Agrupamento do assistente, a conferir. Pelo menos 3 recusas eram do nosso pipeline, não do ESBMC.
- Já feito em 07/12: não anotar atributo de `set` (reprodutor 80); ainda não medido nos casos reais.
- Já feito em 01/12: os programas gravados dos 20 rodados de novo com o ESBMC 8.8.0 (master). A recusa
  continuou em quase todos; 3 casos que pareciam do ESBMC eram recusa do nosso pipeline.
- **Fernanda disse (08/12):** "o pipeline devia ter ajustado".
- **Fernanda (08/12): "vamos corrigir então".** `[x] quali   [ ] dissertação   [ ] fora`

### B2. A conferência na AST que rejeita hipóteses existentes (item 28)

- **Fernanda disse (07/12):** "pra quali precisamos que a AST funcione e isso não acontece".
- 5 casos nas três rodadas; a causa ainda não foi achada.
- **Causa achada em 09/12 (conferida nos relatórios r1, r2 e r3):** o teste de 07/12 usou o texto do arquivo, não
  o texto que a LLM escreveu. As 5 ocorrências (2 + 2 + 1) têm 3 formatos que não são "uma expressão só":
  lista com vírgulas (`a[id], b[id], c[id]`; `cps_mavproxy_1447`, 3 vezes), trecho de compreensão
  (`for i in xs if ...`; `cps_pythoncan_1599`) e dois comandos seguidos (`resp = ...` e `assert ...`;
  `cps_umqtt_1149`). Antes, `expression_nodes` achava 0 nós nos 5.
- **Correção feita em 09/12 (`verify/astutil.py`, `tests/test_verify_expression_nodes.py`, 9 testes):** plano B
  que só roda quando o jeito antigo não achou nada, e exige que o texto inteiro esteja no código (todos os
  elementos da lista; a compreensão com as mesmas cláusulas; os comandos seguidos e na mesma ordem). Depois dela, os
  5 casos acham nós. Nas hipóteses do gabarito dos 10 bugs do piloto o resultado é idêntico ao de antes.
  **Falta:** rodar o pipeline inteiro nesses 3 arquivos para ver se passam do `grounding` e que veredito dão
  (aqui só provei que a AST acha os nós); e o ponto 3 da proposta (registrar a primeira falha de `grounding`
  antes do reparo).
- **Fernanda (08/12): "vamos corrigir então".** `[x] quali   [ ] dissertação   [ ] fora`

### B3. Escada de degraus para o ESBMC aceitar mais programas (seção 3.1; itens 1, 7 e 16)

- Degraus: 0,5 (copiar só as funções chamadas simples), R (trocar por stub só a dependência que quebrou),
  A (todas viram stub), D (anotações de tipo pela LLM), B (recorte até a expressão suspeita).
- Já feito em 07/12: a regra do degrau 0,5 (`verify/inline_rule.py`), ainda não ligada ao pipeline.
- **Correção (10/12):** Fernanda disse que não lembra bem de ter lido o *Agentic Model Checking* ("acho que li sim, mas real não lembro"). A planilha dela (linha de ordem 5) o marca como **Lido**. O assistente leu o texto completo em 10/12 (seções III-C a III-F e ameaças).
- Ideias vindas do *Agentic Model Checking*, adaptadas pelo assistente. **Fernanda leu o artigo** (ela
  confirmou em 08/12: "já li sim, tá top"); o anexo de 28/11 dizia o contrário em um trecho.
- **Fernanda disse (08/12):** sobre a escada, "acho que tá ok, não sei"; "meu medo do pipeline é realmente
  simplificar muito e esconder o bug".
- **Os dois riscos do stub (assistente):** (1) inventar bug: o stub devolve um valor que a função real
  nunca devolve; quem protege é a B4. (2) esconder bug, que é o medo dela: o ESBMC diz "seguro" porque o
  programa simplificado perdeu o caminho do bug. Proposta: "seguro" em degrau com stub não conta como
  seguro, só como inconclusivo, e essas hipóteses são contadas à parte (medida 4 do plano antigo).
- **Fernanda (08/12), depois do exemplo `calcular_media`/`limpar`:** "faz sentido, não sei. Teremos que
  testar." Decisão: a escada e a regra entram como algo a testar, com medida antes e depois; não entram
  direto no pipeline.
- **(10/12) Fernanda: "tá" (decisão do assistente aceita): quali.** É o que a B22 compara.
- `[x] quali   [ ] dissertação   [ ] fora`

### B4. Reexecução com as funções chamadas reais (item 22, etapa 1)

- Pré-requisito dos degraus com stub: sem ela, a reexecução usaria os stubs e não protegeria contra stub
  permissivo.
- **(10/12) Marcada como quali pelo assistente por ser pré-requisito da B5; Fernanda confirmou depois da explicação com exemplo ("top sim").**
- `[x] quali   [ ] dissertação   [ ] fora`

- **Conferido no código em 11/12 (leitura, sem rodar):** o que existe hoje é só no **braço do agente**: o veredito
  `STUB_INDUCED` (`verify/agent_arm.py`, linhas 576 e 635) e o "diferencial real" (`verify/differential.py`, que reexecuta
  com o módulo verdadeiro, mas só para funções livres com parâmetros escalares). **No caminho do motor de regras não há
  nenhuma checagem de stub permissivo**: a reexecução no CPython (`replay_worker.py`) roda o programa montado, com os
  stubs dentro. Corrijo o que eu tinha dito antes ("a reexecução usa os stubs") só para o motor; no agente já há parte.
- **Opções de desenho (nenhuma implementada; decisão de Fernanda e do orientador):**
  1. *Marca estática, barata:* registrar se a expressão suspeita ou a linha da falha toca um valor inventado pelo
     programa montado (atributo ou retorno de stub). Só informa, como a B23; não prova nada.
  2. *Reexecução real para métodos:* levar para o caminho do motor o que o agente já tem, estendendo-o a objetos. É o que o
     artigo *Agentic Model Checking* faz na Etapa 1, e dá o resultado forte; é trabalho grande.
  3. *Só medir:* contar, nas rodadas que já existem, quantos confirmados dependem de stub, antes de construir algo.
  Sugestão do assistente: começar pela 3 e pela 1.
- **Feito em 13/12 (opção 1, marca estática, atrás de chave desligada):** `--real-callee-check` (`verify_hypothesis(real_callee_check=True)`). Código em `verify/real_callee.py`. Quando um CONFIRMED tem a expressão suspeita usando o resultado de uma chamada que o harness trocou por stub (direto ou por atribuições), o veredito vira `DEPENDS_ON_LIBRARY` (nome que já existia, nenhum veredito novo) e o JSON ganha o campo `real_callee` (`checked`, `stub_dependent`, `method: static`, `real_rerun: false`). **Testado:** testes com LLM e ESBMC falsos (`tests/test_real_callee.py`, `tests/test_verify_loop.py`, `tests/test_cli.py`). **Não testado:** nenhuma rodada com LLM real; não roda a função real (opção 2 não feita); não se sabe quantos confirmados reais mudariam (a opção 3, contar, é `scripts/contar_confirmados_com_stub.py`, não rodei). Nada rodou com LLM real.

> **B4, decisão de Fernanda em 13/12:** para a quali, **só marcar** (opção 1: o resultado fica com a etiqueta `DEPENDS_ON_LIBRARY` quando o erro depende de valor inventado por stub). Reexecutar com a função real (opção 2) fica como trabalho futuro, se a marca avisar demais. A medida de quanto a marca erra ainda não foi feita.

### B5. Validar o contraexemplo pelos chamadores e pela entrada pública (item 22, etapas 2 e 3)

- Hoje é feito à mão por Fernanda antes de cada issue. Automatizar daria o resultado "confirmado pela entrada
  pública" e a separação entre bug ativo e latente (item 4).
- **Fernanda disse (08/12):** "dá pra automatizar mesmo, né, seria legal". O tempo da conferência manual
  por issue não foi medido.
- **(10/12) Fernanda: "quero automatizar a conferência manual tb". É esta ideia; mede-se o tempo da conferência manual antes de automatizar.**
- **(13/12) Fernanda escolheu a opção 2:** se o ESBMC diz "o chamador não consegue passar esse valor", isso conta só como **"provavelmente latente, falta conferir"**, nunca como prova. A automação não descarta um bug real sozinha (combina com a regra "seguro não é prova"). A opção 1 (contar como prova de latente) foi recusada.
- **(13/12) Fernanda escolheu a opção 1 para "confirmado pela entrada pública":** só conta quando o pipeline **achou e reproduziu no CPython uma chamada pública concreta** que dispara o erro (por exemplo `calcular_media([])`). Caminho "possível" sem chamada reproduzida não conta (a opção 2, média, foi recusada); se algum dia entrar, terá outro nome na tabela.
- **(13/12) Chamadores que o grafo não enxerga:** Fernanda disse "ok" à sugestão do assistente (opção 1): quando o grafo não acha chamador, o resultado é **"chamador não encontrado"**, um grupo próprio, e nunca "latente". Nada é descartado. (Se ela quis a opção 2, tratar como latente, é só mudar aqui.)
- **(13/12) Fernanda escolheu a opção 2 para o que fica automático:** o pipeline **prepara a evidência** (acha os chamadores, tenta reproduzir a chamada pública, escreve "chamada que reproduziu" ou "chamador não encontrado" ao lado de cada achado). **A decisão de abrir a issue continua sendo dela.** A opção 1 (tudo automático, ela só confere) foi recusada. Isso permite medir o tempo da conferência com e sem a evidência pronta.
- **Todas as decisões científicas da B5 estão tomadas.** A versão mínima está feita (abaixo); a etapa com ESBMC não.
- **Feito em 13/12 (versão mínima, atrás de chave desligada):** `--public-entry-check` (`verify_hypothesis(public_entry_check=True)`), com `--public-entry-levels N` (padrão 2). Código em `verify/public_entry.py` e `verify/public_entry_worker.py`. Ao lado de cada CONFIRMED o JSON ganha o campo `public_entry`; o veredito não muda e nada é descartado. O campo tem `status`:
  - `confirmed_public`: o pipeline subiu pelo grafo de chamadas até uma função de nome público (no máximo N níveis), levou as entradas do contraexemplo até essa função e **rodou a chamada pública no CPython, no código original**, e ela levantou o mesmo erro dentro da função alvo. O campo `call` guarda a chamada (por exemplo `average([])`).
  - `caller_not_found`: o grafo não mostra nenhum chamador e o alvo não é público. Grupo próprio; nunca "latente".
  - `not_reproduced`: há caminho, mas nenhuma chamada pública foi reproduzida (o `reason` diz por quê: argumento que é expressão, literal diferente do contraexemplo, método, outro arquivo, entrada que o replay não registrou, o programa não pode rodar no host). Não conta como confirmada.
  - O campo traz sempre `esbmc_caller_check: false`.
- **Como as entradas chegam à chamada pública:** só quando cada salto passa um parâmetro direto (`f(x)` dentro de `g(x)`) ou um literal igual ao valor do contraexemplo. Listas e dicionários pequenos de valores simples são recuperados reexecutando no replay as mesmas entradas (`concrete_replay(..., capture_containers=True)`, opção nova, desligada por padrão; o campo `arguments` das rodadas antigas não muda).
- **Testado (LLM e ESBMC falsos; a reexecução da chamada pública roda de verdade, em processo separado, no código pequeno do teste):** `tests/test_public_entry.py`, `tests/test_verify_loop.py`, `tests/test_cli.py`, `tests/test_verify_replay_pinned.py`.
- **Não testado:** nenhuma rodada com LLM real nem scan; não sei quantos CONFIRMED reais cairiam em cada status (o grafo do scan, com muitos arquivos, não foi exercitado); só roda para função livre no mesmo arquivo do alvo, e só no caminho de exceção (o caminho de "resultado errado" e o CONFIRMED por timeout parcial não gravam o campo).
- **Ficou de fora:** a etapa 2 com ESBMC ("o chamador consegue passar esse valor?") e, portanto, o status "provavelmente latente, falta conferir"; métodos (precisa construir o objeto); cadeias que cruzam arquivos; argumento que é expressão (`[0] * n`); medir o tempo da conferência manual com e sem a evidência. Nada rodou com LLM real.
- `[x] quali   [ ] dissertação   [ ] fora`

### Do *Agentic Model Checking* (lido no texto completo em 10/12; seções III-C a III-F e ameaças)

Artigo: Sun, Liu, Alqasimi, Cordeiro, Kroening e Xue, arXiv:2605.21434 v2. É sobre C e Rust (CBMC, ESBMC 8.3.0,
Kani), com código de sistema operacional escrito com ajuda de LLM; não é Python. O que dá para trazer, na leitura
do assistente (a conferir com Fernanda):

| No artigo | Aqui |
|---|---|
| Etapa 1, "callee feasibility": refazer a verificação com os corpos reais das funções chamadas e as entradas do contraexemplo fixas; se sobrevive, não dependia de stub permissivo | **é a B4** |
| Etapa 2, "input reachability": subir pelo grafo de chamadas, uma aresta chamador-chamado por vez, perguntando ao verificador se o chamador consegue passar aqueles valores | **é a B5**; desenho concreto de como automatizar |
| Etapa 3, reexecução dinâmica; só conta o sinal que dispara dentro ou depois da chamada à função alvo | já existe: `replay_worker.py` só marca `reproduced` se a exceção passa pelo quadro da função alvo (`in_target`) |
| Etapa 4, auditoria de realismo: detectores determinísticos primeiro; o julgamento da LLM é registrado como evidência, não decide | confirma a regra 2 da B6 ("a LLM só marca") |
| Refinamento admissível (Definição 1): uma restrição nova só vale se for eficaz, satisfazível, não apagar outros contraexemplos e **justificada** (nenhum chamador observado entra na função com estado que a viole). "O desaparecimento de um contraexemplo não carrega informação por si só" | dá uma regra segura para a **B10** (hoje sem marca) |
| A LLM não pode tirar uma chamada do conjunto copiado; se a proposta falhar, volta à configuração padrão | proteção para a **B9** |

**Diferenças que impedem copiar:** eles trocam as chamadas por stubs com pós-condição; aqui o pipeline copia a
dependência real. O ground truth deles é híbrido (reproduzir e conferir à mão cada achado). Resultados em C e Rust.

### B6. Regras de solidez (seção 3.3; itens 8, 9 e 12)

- Função pública não recebe suposição tirada dos chamadores; o julgamento da LLM só marca, não apaga.
- **Feito em 11/12 (regra 1 da B6, ainda desligada por padrão):** `verify_hypothesis(..., guards_for_public=False)` não
  usa as guardas dos chamadores como suposição em função pública (`scan/exposure.is_public` com `__all__` do módulo);
  `prepare_spec(..., use_guards=False)` mantém os tipos vindos dos chamadores e tira só as guardas. O padrão
  (`True`) mantém o comportamento de todas as rodadas anteriores. 2 testes novos (`test_verify_caller_facts.py` e
  `test_verify_loop.py`), os dois arquivos passam inteiros. **Ligada em 11/12 à opção `--no-guards-for-public`** (V2 e scan; o valor vai para o `config` do relatório; suíte: 2153 passam). Falta medir o efeito: nos programas do piloto, os
  `assume` não vieram dos chamadores (ver B23), então esta regra não muda esses casos.
- **Fernanda (08/12):** "faz sentido? não sei". Fica para conversar com o orientador.
- Já feito em 07/12: o critério de "público" (`scan/exposure.py`) e a contagem: 1 a 2 hipóteses por rodada
  dos 47 receberam suposição. O critério ainda é proposta (decisão 1 da seção 9 do plano).
- **(10/12) Fernanda: "vamos fazer agr sim" (sugestão do assistente aceita): quali, versão mínima** (regra 1: função pública não recebe suposição dos chamadores), em par com a B23, como parte da B22 (jeito de passar o código ao verificador). A regra 2 fica para o orientador.
- `[x] quali   [ ] dissertação   [ ] fora`

### B7. Revisão de contrato num conjunto separado (item 19)

- Comentário do orientador (27/11): a revisão foi ajustada nos mesmos casos que a avaliam.
- **08/12:** depois do exemplo `velocidade(distancia, tempo)` e da comparação com a prova decorada,
  Fernanda disse que entendeu ("faz sim e tá correto") e escolheu **quali**.
- `[x] quali   [ ] dissertação   [ ] fora`

### B8. Self-healing: manter, virar último recurso ou tirar (item 17)

- **Fernanda disse (28/11):** "foi experimento, mas não teve tanto benefício". Dos 8 confirmados, só 1
  dependeu dele.
- - **Fernanda (08/12): "deixa como recurso"**: self-healing fica como último recurso, depois dos consertos fixos (B1) e da escada (B3).
`[ ] quali   [ ] dissertação   [ ] fora`

### B9. Configuração escolhida pela LLM (itens 13 e 15)

- A LLM escolhe, para cada hipótese, o degrau, o limite e o tempo. Só entraria se ganhasse da regra fixa.
- - **Fernanda (08/12): quali.** Proposta do plano antigo, mantida como ordem: testar antes a regra fixa (B3).
`[x] quali   [ ] dissertação   [ ] fora`

### B10. Ajustar o contraexemplo falso (item 14)

- Quando o CPython não reproduz, a LLM aperta o tipo de uma entrada e o ESBMC roda de novo. Risco: um bug
  real virar "seguro".
- - **08/12:** Fernanda: "não faço ideia, o que você acha?". **Sugestão do assistente: dissertação**, porque é a ideia que mais pode esconder bug real, depende de B5 e B9, e a quali já está cheia. A confirmar por ela e pelo orientador.
`[ ] quali   [ ] dissertação   [ ] fora`

### B11. Documentação do projeto como especificação (seção 8 do plano)

- **Ideia de Fernanda (30/11), a partir do SpecVerify:** usar o README e a documentação para escrever a
  propriedade esperada. Ligada a A2.
- - **Fernanda (08/12): quali.**
`[x] quali   [ ] dissertação   [ ] fora`

### B12. Tempo esgotado e limite de laço nos scans (seção 10 do plano)

- 45 das 234 hipóteses da Amazon. Ideia: trocar a dependência mais pesada por stub.
- **Fernanda (08/12): quali.** Vale a mesma regra da B3: "seguro" depois de simplificar conta como inconclusivo.
- **Conferido em 13/12 (assistente):** tentar outros solvers e subir o tempo (180 para 300 s) já existe em `verify/esbmc_run.py`. O que falta da B12 é trocar por stub a dependência que causou o tempo esgotado, e isso é um degrau da escada da B3 (que ainda não existe no código). Por isso B12 e B3 seguem juntas, pelo plano `docs/superpowers/plans/2026-11-24-niveis-de-verificacao-fase1.md`.
- **Feito em 13/12 (Tarefa 1 do plano):** `verify/rejection_origin.py` localiza de onde vem a recusa do ESBMC (corpo do alvo, dependência real, driver, código gerado). 13 testes passam, com `ruff` e `mypy` limpos. **Só testado com ESBMC falso;** ainda não rodei com o ESBMC real, e os scans da Amazon de 22/11 não estão em `artifacts/` nesta máquina. Faltam as Tarefas 2 a 4 (medição, stub das chamadas, recorte até a suspeita).
- **Feito em 13/12 (Tarefas 3 e 4 do plano):** `verify/callee_stubs.py` (nível A: troca por stub as funções chamadas, com o tipo de retorno declarado; as sem anotação ficam como estão e são contadas) e `verify/suspect_slice.py` (nível B: recorta o alvo até a expressão suspeita, mantendo laços, `if`, `try` e saídas antecipadas que levam até ela). 20 testes novos; suíte inteira 2190 passam, 3 puladas, sem os de integração. **São protótipos, ainda fora do pipeline:** nada chama esses módulos e eles não foram rodados com o ESBMC real. Limite do recorte: uma chamada `f(xs)` que muda `xs` dentro de `f` não conta como mudança de `xs`. Em ambos, "seguro" depois da transformação vale só como inconclusivo.
- **Teste de sanidade em 13/12 (ESBMC oficial v8.8, 10 programas do motor do piloto de 08/12; script temporário, não está no repositório):** 4 programas já convertiam; nesses 4, os níveis A e B mantiveram a conversão e o veredito (3 `FAILED`, 1 `SUCCESSFUL`). Os outros 6 já eram recusados e **nenhum nível recuperou algum**. Amostra pequena: serve para dizer "não quebrou", não para dizer "ganhou". Achado: o `suspect_expression` real costuma ser uma instrução inteira, não uma expressão; o nível B foi corrigido para aceitar as duas formas (4 testes novos). No B, 2 dos 6 recusados trocaram de erro (`Variable ... is not defined`, `rebinding ... to a list`); **não investiguei** se o recorte tirou uma definição que devia ficar.
- **Feito em 13/12 (achado do teste de sanidade, investigado):** os 2 programas em que o nível B trocou o erro **não** perderam definição nenhuma. Conferi com `ruff` (regra F821, nome indefinido): o recorte não criou nenhum nome indefinido nos 6 programas recusados, em comparação com o original. A causa é outra: o erro antigo vinha antes e escondia o seguinte. No `run` (luigi) o novo erro `Variable 'setup_interface_logging' is not defined` vem de uma função que grava atributo em si mesma (`f.has_run = True`); um programa de 6 linhas com isso, sem o recorte, dá o mesmo erro no ESBMC oficial v8.8. No `_clone_functional_model` o erro novo (`rebinding 'ESBMC_iter_0' to a list of other element types`) é limite do ESBMC com dois laços sobre listas de tipos diferentes, e esses laços já estavam no original. Ou seja: limites do ESBMC que apareceram porque o recorte tirou a primeira recusa; não é defeito do recorte. Nenhum código foi mudado por isso.
- **Feito em 13/12 (ligação ao pipeline, chave desligada):** `verify/ladder.py` (novo) e um ponto de ligação em `verify/loop.py`, `verify_hypothesis(..., ladder=False)`. Liga com `--ladder` na linha de comando (modos de verificação e `scan`); sem a flag nada muda. Funcionamento: só depois que os reparos pela LLM acabaram e o ESBMC ainda recusa (`repairable`), ou deu tempo esgotado sem contraexemplo parcial, tenta o nível A (funções chamadas viram stub) e depois o B (recorte até a suspeita): no máximo 2 tentativas, e vale a primeira em que o ESBMC dá veredito. Regras já decididas por Fernanda, aplicadas no código: (1) "seguro" depois de simplificar vira o veredito novo `SIMPLIFIED_INCONCLUSIVE` (não entra em `CHECKED`); (2) violação continua precisando da reexecução no CPython, que roda no código **original** (o programa simplificado só é enviado ao ESBMC); (3) chave desligada por padrão; (4) cada resultado grava `ladder: {level: "A"|"B"|"none", tried: [...]}` (com o que foi trocado por stub ou cortado, e por que um degrau não rodou). Hipóteses de resposta errada (oráculo de valor) ficam de fora, porque o recorte tiraria o `return` e a pós-condição.
- **Testado em 13/12:** 6 testes novos com ESBMC falso e LLM falsa (chave desligada não muda nada; seguro no A vira inconclusivo; violação no B só vira CONFIRMED se o CPython reproduz; nenhum degrau dá veredito; tempo esgotado também entra na escada; flag da linha de comando). Conferi que 4 deles falham quando desligo o gancho. Um teste ponta a ponta com o ESBMC oficial real e LLM falsa, em um programa pequeno recusado (`list.pop(0, 1)` em uma função chamada): sem a chave, `UNSUPPORTED`; com a chave, o nível A fez o ESBMC aceitar, e o veredito final foi `OTHER_FAILURE` (o CPython falha antes, por causa do próprio `pop`). Suíte inteira: 2200 passam, 3 puladas, sem os de integração; `ruff` limpo nos arquivos tocados.
- **Não testado:** nada foi rodado com LLM de verdade (nem `claude_cli`, `codex` ou `openai`), nem scans. A escada ainda não foi medida nos programas reais recusados (ganho de aceitação, veredito mudado, regressão); o teste de sanidade acima só mostrou que os níveis não quebram o que já convertia. Limites conhecidos: o contraexemplo do ESBMC vem do programa simplificado, com outra ordem de valores livres, então a reexecução pode não reproduzir (o resultado fica `UNVALIDATED`/`OTHER_FAILURE`, que é conservador); a B4 (stub permissivo) continua não existindo no motor: um CONFIRMED obtido pelo nível A ainda pode depender de valor inventado pelo stub, e o degrau gravado em `ladder` é o que permite separá-lo depois.
- **Falta:** Tarefa 2 (medir nas rejeições reais, precisa dos relatórios do scan da Amazon, que não estão nesta máquina) e Tarefa 5 (medir aceitação e regressão com o ESBMC real). A ligação ao pipeline (chave desligada) está feita, ver acima.
`[x] quali   [ ] dissertação   [ ] fora`

### Melhorias que vieram da matéria (acrescentadas em 08/12)

Fernanda disse (08/12): "realmente não tem mais melhoria? Vimos bastante durante a matéria: o esquema de
contagem, ser apenas 20 funções, ter orquestração de prompts para bugs e code smells, ter um front que mostre
um relatório final etc."; "acho que tem bastante melhoria ainda". As B13 a B16 são as que ela citou; as B17 a
B20 o assistente achou no artigo da PGENE601 e nas revisões de 03/12.

### B13. Esquema de contagem: o que conta como acerto (itens 27 e 29)

- Hoje há critérios diferentes entre rodadas e ferramentas (pela função, pela expressão, pela exceção); 5
  confirmados têm outra exceção que a do gabarito, e a divisão dos 20 recusados não se reproduz por script.
- Já feito em 07/12: `scripts/auditar_rodada.py`; falta Fernanda decidir a regra.
- **Fernanda (08/12), depois do exemplo `pymodbus_2980`:** "não quero muito rígido".
- **Proposta do assistente:** escrever a regra antes da rodada e relatar em níveis (função; linha; linha e
  exceção), para que a regra mais solta não esconda os casos em que o pipeline achou outra falha.
- **Fernanda (08/12):** "não quero fazer gabarito na mão também". Conferido: o gabarito dos 47 e do BugsInPy
  sai da linha que o PR de correção mudou (`label_sources.expression = changed_line`), então os três níveis
  saem por script. Fernanda: sim, quali.
- **Feito em 10/12:** `count_levels` em `scripts/auditar_rodada.py` (3 testes passam) conta os bugs em três níveis (função; linha; linha e exceção), cada um contido no seguinte. Só testado com dados de teste; **ainda não rodei em uma rodada real dos 47** (não achei o relatório de rodada no disco). A regra de contagem final continua sendo decisão dela e do orientador.
- `[x] quali   [ ] dissertação   [ ] fora`

> **Decisões provisórias do assistente, 13/12/2026 (Fernanda disse "pode ir fazendo tudo"; NÃO são decisões dela; ela e o orientador podem mudar):**
> 1. **Regra de contagem (B13):** o número principal da quali é o nível **"linha"** (o pipeline apontou a mesma linha que o conserto mudou). Os outros dois níveis (função; linha e exceção) saem **ao lado**, sempre os três. Motivo: ela disse "não quero muito rígido" (08/12), o nível função é frouxo demais (conta acerto mesmo quando o pipeline achou outra falha na mesma função), e a linha é o meio-termo. A regra deve ser escrita antes de cada rodada.
> 2. **Quando a escada entra (B3):** como está hoje, **só depois dos reparos da LLM** (poupa chamadas). A alternativa (escada antes dos reparos) fica para comparar depois, como outra rodada.
> 3. **Ordem dos degraus:** **A depois B**, como no plano antigo (o A mantém mais código real que o B). A ordem inversa não foi comparada.
> 4. **Nome `SIMPLIFIED_INCONCLUSIVE`:** mantido; fica fora de `CHECKED`. No grupo "não confirmado" da B18.
> 5. **`BOUND_INCONCLUSIVE` no programa simplificado:** segue como `BOUND_INCONCLUSIVE` e conta como veredito da escada (sem tentar o próximo degrau). Não foi discutido com ela.
> 6. **`CONFIRMED` que passou pela escada (nível A ou B):** continua `CONFIRMED` se o CPython reproduz, e o campo `ladder.level` separa esses casos na análise. Não muda o número principal; entra uma coluna à parte.

### B14. Scans com mais de 20 funções por projeto

- Os scans de CPS analisaram 20 funções por projeto (gps, 39), escolhidas por uma pré-seleção
  (`dados_para_o_artigo.md`, seção 5.6). Um projeto inteiro tem muito mais funções.
- Liga com a escalabilidade (C7) e com a B12 (tempo esgotado).
- **Fernanda (10/12):** "eu quero colocar pra quali tb". Proposta do assistente era dissertação; ela decidiu quali.
- `[x] quali   [ ] dissertação   [ ] fora`

### B15. Orquestração de prompts para bugs e code smells

- O pipeline já tem variantes de prompt de detecção (`src/research_pipeline/prompts/v2_variants`), uma opção
  `--scan-smells` (smells de arquitetura pelo grafo e Feature Envy, "exploratório, sem gabarito") e 379
  trechos com smells rotulados por humanos em `dataset/code_smell/`.
- No plano de 24/11 isso era a "fase 4" (prompts de detecção e code smells), que saiu para "Depois" em 28/11.
- Smells não têm oráculo formal como bugs (nota da própria Fernanda no fichamento, *Beyond Strict Rules*).
- **Fernanda (10/12): dissertação** (sugestão do assistente aceita; smells não têm oráculo formal e a quali já está cheia).
- `[ ] quali   [x] dissertação   [ ] fora`

### B16. Interface (front) com o relatório final

- Hoje o resultado sai em JSON e em relatórios Markdown por scan. Uma tela que mostre o relatório final:
  hipótese, veredito, contraexemplo, reprodução e custo.
- É melhoria de uso, não de pesquisa; pode entrar como ferramenta da dissertação.
- **Fernanda (10/12): "se for rápido pode ser pra quali".** Marcada quali **com condição**: só entra se for rápida. Proposta do assistente: limite de tempo (a combinar), e só depois dos experimentos; se passar do limite, vai para a dissertação.
- **Feito em 15/12 (pedido de Fernanda: "todo mundo consiga usar como uma extensão, um relatório no final"):** `verify/html_report.py` grava `relatorio.html` ao fim de todo scan (uma página, abre em qualquer navegador, sem servidor): resumo nos 5 grupos (B18), confirmados com contraexemplo e teste, pistas, barrados pelos controles, suspeitas não confirmadas por veredito, suspeitas que o ESBMC não verifica, fora da fila por economia e custo ("não medido" quando o backend não informa). `scripts/relatorio_html.py PASTA` gera a página de scans antigos; testado no scan real do pyathena de 13/12. A extensão virou `/verify` (pasta, arquivo ou `arquivo.py::função`; `/verify-repo` continua valendo), com opções `backend=`, `harness=agente|motor`, `economia=on`, `limite=N`, e `extension/instalar.sh` (ambiente Python e ESBMC v8.8 oficial conferido pelo sha256). O scan agora aceita arquivo e função em `--input`. **Não testado:** nenhuma rodada com LLM real pelo comando novo; o download do ESBMC pelo instalador não foi rodado (nesta máquina ele já estava instalado).
- `[x] quali   [ ] dissertação   [ ] fora`

### B17. Usar as mensagens do mypy e do Pylint como pista (trabalho futuro escrito no artigo)

- Artigo PGENE601, Conclusão: "usar as mensagens do mypy e do Pylint como pista para o modelo e para o
  harness, combinando análise estática, modelo de linguagem e verificação formal". Nos 47, o pipeline perdeu
  5 dos 6 defeitos que as ferramentas estáticas acertaram.
- **Fernanda (08/12): "não quero o B17".**
- `[ ] quali   [ ] dissertação   [x] fora`

### B18. Menos vereditos, e decidir quem está errado quando ESBMC e CPython discordam

- Fernanda disse (03/12, revisando o artigo): "tá com muitos vereditos"; "às vezes o ESBMC aponta violação e
  o Python não [reproduz], mas aí temos que ver qual tá errado".
- Liga com `UNVALIDATED` por degrau (item 10) e com a B10.
- **(10/12) Decisão do assistente, a pedido de Fernanda ("você que me fale e me ajude"): quali.** Motivo: reduzir os vereditos andaria junto com a B13; "quem está errado" já está coberto pela B4 e pela B5. Fernanda pode mudar.
- **13/12 (nada mudado no código):** o documento não propõe quais vereditos juntar; só diz que andaria com a B13. Juntar nomes muda o que cada número do artigo significa, então fica como decisão dela. Ao fazer a B4 reaproveitei `DEPENDS_ON_LIBRARY` em vez de criar nome novo.
- **13/12 (decisão do assistente; Fernanda disse "ok" à proposta de 5 grupos, ela pode mudar):** a tabela mostra 5 grupos (confirmado; violação sem confirmação completa; não confirmado; não deu para verificar; só a LLM disse). Os 21 nomes continuam no JSON. `VALUE_VIOLATION` foi para o grupo 2 por escolha do assistente. Feito: `verify/verdict_groups.py` com 5 testes (todo veredito tem um grupo; nome novo dá erro). **Ainda não ligado a nenhum relatório ou tabela.** O mapa cobre a lista principal (21 nomes, mais `NOT_CONFIRMED_VACUOUS`). Existem outros nomes em outras camadas (braço do agente e níveis de validação: `STUB_INDUCED`, `HARNESS_BROKEN`, `CONFIRMED_SIMPLIFIED`, `FUZZ_*`, `PINNED_*` e outros) que **não foram mapeados**; então a contagem total de nomes no projeto é maior que 21.
- **15/12: ligado ao `relatorio.md` e ao `relatorio.html`** (tabela "Resumo em 5 grupos"). Os vereditos do braço do agente e dos níveis de validação continuam **sem grupo**: aparecem pelo nome, numa linha à parte ("fora dos 5 grupos"), para não pôr nenhum deles num grupo que ninguém escolheu. Decidir o grupo deles continua sendo de Fernanda.
- `[x] quali   [ ] dissertação   [ ] fora`

### B19. Exemplos no prompt escolhidos por semelhança (few-shot)

- O fichamento marca *On the Difficulty of Selecting Few-Shot Examples* como "altíssima" relevância: escolher
  exemplos parecidos com o código analisado dá ganho em Python. O pipeline já tem `--example-pool` e
  `--example-k` (Fase 16, `docs/experimentos/README.md`); a comparação ficou para depois e não foi feita.
- **(10/12) Decisão do assistente, a pedido de Fernanda ("não sei, me ajude"): quali, como mais uma variante da comparação de prompts (B22) e a primeira a cortar se o tempo apertar.** Precisa de conjunto de exemplos separado dos bugs de teste. Fernanda pode mudar.
- `[x] quali   [ ] dissertação   [ ] fora`

### B20. Uma mudança por vez entre rodadas, com custo e variação relatados

- Avaliação crítica de 03/12: entre as rodadas de novembro várias coisas mudaram juntas, então não dá para
  dizer qual mudança melhorou o resultado; o custo total e a variação entre rodadas não apareciam no texto.
- É regra de método (liga com C1 e C4), mas muda como cada experimento da quali é feito.
- **(10/12) Fernanda: "aham ta ok".** Quali, como regra obrigatória de todos os experimentos (uma mudança por vez, repetição para medir ruído, custo relatado).
- **Feito em 13/12:** `scripts/custo_rodada.py PASTA [PASTA...]` (3 testes com dados de teste). Lê `v2_verify_report.json` e conta hipóteses, funções, hipóteses por função, chamadas de LLM, tokens e segundos da verificação, e vereditos; com 2 ou mais pastas dá mínimo, máximo e média (ruído). Rodei só nas duas pastas antigas de `docs/experimentos/fase-6` para ver a saída (elas são configurações diferentes, não repetições). **Falta:** tokens de detecção (estão em `registro_rodadas.py`, não juntei), dólar (claude_cli não tem), e rodar repetições reais da mesma configuração. Tokens 0 em todos os casos aparece como `n/d`. Nada rodou com LLM real.
- **15/12:** `custo_rodada.py` agora soma também os tokens de detecção e de síntese (da telemetria, numa rodada de conjunto; do bloco `detection`, num scan) e o custo que o próprio backend informou (`cost_usd_reported`; pela assinatura é um equivalente, não dinheiro pago), e lê pasta de scan. Conferido nos dados reais: base de 13/12 (15 hipóteses) 160 mil tokens de detecção, 695 mil de síntese, US$ 3,37 equivalentes; scan do pyathena de 13/12 (10 funções) 598 mil e 243 mil, US$ 7,57.
- `[x] quali   [ ] dissertação   [ ] fora`

### B21. Menos suspeitas por função, para gastar menos token

- **Fernanda disse (08/12):** "a LLM levanta muita suspeita pra uma só função, tamo usando muito token".
- **Números que existem:** nos 47, 106 hipóteses para 47 funções na rodada de 16/11 (cerca de 2,3 por
  função), e o "LLM sozinho" fez 122 apontamentos; nos 9 scans de CPS, 269 achados em 199 funções, dos quais
  100 não chegaram ao ESBMC (`dados_para_o_artigo.md`, seção 5.6). A rodada dos 47 custou cerca de US$ 42.
- **Medido na rodada de 16/11 (`docs/experimentos/README.md`, linha 1821):** 560 chamadas e 11,4 milhões de
  tokens, "equivalente a US$ 42 de API, pela assinatura" (não foi dinheiro pago por token). Detecção (levantar
  suspeitas): 53 chamadas, 2,0 milhões de tokens (18%). Síntese (montar o programa de teste, com reparos): 507
  chamadas, 9,4 milhões (82%). **O maior gasto não é levantar suspeitas, é montar o programa para o ESBMC**;
  liga com a B22.
- O que já existe: agrupamento de suspeitas repetidas (`scan/dedupe.py`), pré-filtro sem LLM
  (`scan/prefilter.py`) e o detector marcando o que não é verificável.
- Liga com a escalabilidade (C7) e com a B14 (mais funções por projeto custam mais).
- **(10/12) Decisão do assistente, a pedido de Fernanda ("sla, me ajude"): dissertação.** Só 18% do gasto é levantar suspeitas, e cortar pode perder bugs. Na quali, a B20 relata suspeitas por função, tokens e custo, para registrar o tamanho do problema. Fernanda pode mudar.
- **15/12 (pedido de Fernanda: "quero economia de tokens"), só como opção de uso, desligada por padrão:** o scan passou a respeitar `--max-hypotheses-per-function N` (antes só valia fora do scan). As suspeitas além do limite vão para `detection.capped` no JSON e para a seção "fora da fila por economia" do HTML: não são bug nem seguras. A extensão liga isso com `economia=on` (N = 2, mais `--scan-dedupe`). Desligado, nada muda nas rodadas da quali. **Não medido:** quanto economiza e quantos bugs reais perde.
- `[ ] quali   [x] dissertação   [ ] fora`

### B22. Revisar com rigor se o jeito de passar o código ao ESBMC é o melhor

- **Fernanda disse (08/12):** "precisamos revisar rigorosamente se do jeito que tá realmente é o melhor pra
  passar o código pro ESBMC".
- **Como é hoje:** a LLM devolve só um JSON com os tipos (parâmetros, atributos, retorno dos stubs); o
  pipeline copia a função e as dependências do mesmo arquivo e monta o programa; a LLM não escreve código
  (artigo PGENE601, Método). Existe também um braço em que a LLM escreve o programa com ferramentas
  (`verify/agent_arm.py`).
- **O que já foi medido (24/11, sem LLM, scans da Amazon;
  `docs/superpowers/specs/2026-11-24-comparacao-arquiteturas-llm-esbmc-design.md`):** de 234 hipóteses, 43
  tiveram veredito do ESBMC. Das 117 rejeições na conversão, 54 vêm do corpo da própria função alvo, 27 de
  outra função real copiada, 25 dos stubs e declarações gerados, 2 do driver e 9 não testáveis. Leitura do
  desenho: a maior parte é código real cujo tipo o ESBMC não descobre; a parte montada pelo pipeline
  responde por no máximo 27 (dependências) + 25 (stubs) + 2.
- **Limite dessa medição:** mede só se o ESBMC aceita o programa, não quantos bugs são confirmados; foi feita
  nos scans da Amazon, não no BugsInPy.
- O desenho de 24/11 já propõe comparar arquiteturas (degraus A, B, D, ligados a B3 e ao nível de tipos);
  estava "aguardando aprovação de Fernanda".
- **Fernanda (08/12):** "o ideal mesmo era jogar o programa direto no verificador; lembro que eu pedia pra LLM
  montar o harness, mas isso não deu bom, né?"; "essa realmente foi a melhor forma mesmo?". Quali.
- **Histórico conferido em `docs/experimentos/README.md`:**
  - Setembro (Fases 1 a 3): a LLM escrevia o harness. Os números eram altos (71 de 100 em 08/09), mas a
    auditoria mostrou que muitos harnesses testavam uma versão abstrata escrita pela LLM, não o código real;
    depois, com o dataset auditado, dominaram "harness inválido" e "inconclusivo". Decisão: trocar o motor.
  - 29/09 em diante: o motor atual (a LLM só dá os tipos; regras montam o programa).
  - Outubro (Fases 28 a 30, a pedido do orientador): a LLM como agente monta o harness, com uma trava que exige
    o corpo da função intacto. Na amostra de 30: 3 bugs do gabarito confirmados; corpo intacto em 24 de 30.
  - **A comparação dos dois jeitos no mesmo conjunto não foi feita:** o braço do motor de regras nessa amostra
    "ainda não foi rodado" (Fase 30, "Falta S6").
  - "Jogar direto no verificador": nos scans da Amazon, 54 das 117 rejeições vinham do próprio código da função,
    então o ESBMC-Python sozinho também recusa boa parte do código real.
- **Fernanda (08/12):** aprovou testar várias formas ("eu gostei dos testes, pfv faça"); quer comparar também
  prompts e formas de detectar; "utilize pesquisas como base de tudo"; "pode usar os bugs do BugsInPy como
  teste"; **"não quero traduzir nada pra C"** (fica fora o caminho do EVA e do PyVeritas). Autorizou usar a cota
  da assinatura num piloto de 10 bugs, o ESBMC 8.8.0 instalado e o plugin do ESBMC do PR #7 dela
  (`esbmc/agent-marketplace#7`, branch `feralice:feat/update-for-esbmc-8.5`, commit `09a0812`, versão 1.2.0),
  instalado em 08/12.
- **Leitura do assistente:** não há medida que diga que o jeito atual é o melhor; essa é a pergunta da B22.
- `[x] quali   [ ] dissertação   [ ] fora`

### B23. Validar o programa de teste antes de aceitar o veredito (a partir do *Evident*)

- **Origem (09/12):** Fernanda leu *The Hitchhiker's Guide to Program Analysis, Part III: Mostly Harmless LLMs*
  (Li, Zhou, Sridharan, Zhang, Qian; arXiv:2606.15122, v2 de 21/10/2026) e anotou no fichamento o que dá para
  trazer. As anotações são dela; a ligação com os itens abaixo é do assistente.
- **O que o artigo faz (conferido em 09/12 no texto completo, `2606.md` na raiz do repositório, seções 3 a 5 e 6.4):** um detector
  estático aponta um alarme; a LLM monta um *harness* (programa de teste) para o Frama-C/Eva; **regras
  verificam o harness**; o alarme só é descartado se a validação passa e o Eva exclui o erro. A LLM não decide.
  Validação (seção 4.3): faixa de entrada (4.3.1), alcançabilidade do ponto do erro (4.3.2) e do caminho
  (4.3.3). Resultado: 200 alarmes de drivers Android (40 bugs, 160 falsos); descarta 48,8% a 63,8% dos falsos
  "sem perder nenhum bug confirmado"; a LLM decidindo sozinha perdeu 11 a 18 bugs. **Não achei código público.**
- **Limites (do artigo e do assistente):** C e kernel, não Python; interpretação abstrata, não BMC (a garantia
  de "não é bug" não é a mesma que "sem violação até o limite do ESBMC"); só 3 repetições por modelo; as
  verificações cobrem erros comuns de montagem e **não provam** que o erro continua alcançável. Sonnet 4.6 (98
  falsos descartados) e GLM-5.1 (94) conferem com a tabela do artigo.
- **Mapa das anotações dela para o que já existe:**
  | Anotação | Já existe / liga com |
  |---|---|
  | 1. contexto estruturado (fonte, ponto do erro, fluxo, chamadas) | variantes A12 (chamadores), A19 (chamadas), A20 (fatias) do piloto; B22 |
  | 2. validar o harness | **em parte já existe:** `verify/validation.py` (V1 corpo preservado pela AST; V2 alcançabilidade com `__ESBMC_unreachable()` antes da linha suspeita, que marca `NOT_CONFIRMED_VACUOUS`; V3 mutantes) e `verify/preservation.py`. Falta: faixa de entrada, caminho, e usar isso como retorno ao reparo. É a defesa do "esconder o bug" (B3, B4, B5) |
  | 3. restringir a LLM | o motor atual já faz (a LLM só devolve tipos; regras montam); o braço agente tem a trava do corpo intacto |
  | 4. feedback com limite de tentativas | B8 (self-healing como último recurso); B21 (token) |
  | 5. três resultados | B18 (menos vereditos) |
- **Correção (09/12):** a primeira versão desta ideia dizia que o pipeline "não olha o caso seguro". Está
  errado: `validation.py` já checa o veredito `NOT_CONFIRMED`. Pelo que vi, roda depois, por
  `scripts/v2_validate.py`, e não dentro do laço de montagem; a conferir.
- **O que o artigo tem e o pipeline não tem (leitura do assistente, a conferir no código):**
  1. **Faixa de entrada.** O Evident checa que nenhuma entrada numérica foi estreitada antes do ponto de
     entrada (§4.3.1): (a) pela AST, toda entrada numérica recebe o valor abstrato do tipo inteiro, sem
     constante nem intervalo; (b) uma análise barata compara o valor logo após inicializar (A) e logo antes da
     função original (B); B tem de conter A. `preservation.py` cobre o corpo da função alvo, mas não o código
     de montagem que vem antes. Em Python: nenhum `if`/`assume`/constante sobre parâmetro antes da chamada,
     exceto o que veio de `caller_facts` e fica marcado.
  2. **Alcançabilidade do caminho** (§4.3.3): pontos intermediários do fluxo, não só a linha suspeita.
  3. **Falha de validação volta para a LLM** como diagnóstico, com limite de tentativas (§4.2, §4.3). Aqui a
     validação só mede depois.
  4. **Regras de construção** (§5): sem `memset`/`memcpy` do objeto inteiro; tudo numérico via primitiva
     única `abstract_value`. Em Python: valor numérico só por `nondet_*`.
- **O que o artigo prova com número (§6.4, GPT-5.5, 160 alarmes falsos):** (A) LLM escolhe os valores:
  116 falsos descartados, mas **9 bugs perdidos, 8 por estreitar o valor**; (B) valor abstrato: 1 bug perdido;
  (D) com validação e reparo: 0 perdidos, 5 não resolvidos viram 1. A LLM decidindo no fim (C) perde 4.
  Leitura: estreitar a entrada é a maior fonte de bug escondido, e é o que o braço "agente" do piloto pode
  fazer. **Ligação direta com a parte 2 do piloto (motor × agente).**
- **Diferenças que impedem copiar:** o Evident descarta alarmes (filtro); aqui a LLM acha e o ESBMC confirma.
  O Evident usa interpretação abstrata (garantia de "não é bug"); aqui é BMC com limite. A AST deles vem do
  Frama-C sobre C; aqui seria `ast` do Python. Não achei código público.
- **Pergunta que ela responderia:** quantos "seguros" ou confirmações do agente vêm de montagem que estreitou a
  entrada? Medida possível: aplicar a checagem 1 aos programas do agente e do motor do piloto (sem LLM nova).
- **Feito em 09/12 (primeiro teste, ainda não é resultado):** `verify/input_range.py` e
  `tests/test_verify_input_range.py` (12 testes passam). Olha só o `_esbmc_main` do programa montado e aponta
  constante, `__ESBMC_assume` e saída antecipada sobre as entradas que vão para a função alvo. Só relata; não
  diz que o estreitamento está errado. Rodado nos 8 programas do motor do piloto (sem LLM nova): 4 têm
  estreitamento (3 `assume`, 1 constante), 4 não; nenhum desses 8 tinha veredito "seguro" do ESBMC (6 `LLM_ONLY`,
  1 timeout, 1 outra falha, 1 confirmado), então ainda não mostra se um estreitamento escondeu um bug. Falta:
  conferir de onde vêm os `assume` (se são de `caller_facts`), ligar ao braço agente quando ele rodar, e medir
  nos bugs do gabarito.
- **Conferido em 10/12 (sem LLM nova): de onde vêm os `assume` do piloto (motor).** Em `passagem/motor/programs`,
  17 programas têm 1 a 3 estreitamentos (constante ou `assume`), em 5 hipóteses diferentes (ex.: `arr.ndim == 2`,
  `axis in (0, 1)`, `histogram_freq > 0`, `b'ab'` fixo). No relatório, `caller_guards` está vazio nas 10
  hipóteses, então **nenhum veio dos chamadores**. Pelo código (`render.py:426`, `spec.py:119`), as suposições
  vêm do campo `assumptions` do JSON que a LLM devolve (e das guardas do `__init__`, `init_guards`). A origem
  exata de cada `assume` não foi rastreada uma a uma. **Consequência:** a regra mínima da B6 (não usar suposição dos
  chamadores em função pública) não toca esses casos; quem pega suposição escrita pela LLM é o `input_range`
  (B23). Ainda não sabemos se algum desses `assume` escondeu bug (nenhum tinha veredito "seguro").
- **Fernanda (10/12):** na B22 ficou combinado ver se o *Evident* ajuda em algo e o que dá para trazer para cá;
  quer os dois estudos (principal e A2) juntos. Como usar o Evident ainda está em discussão (ver o plano da quali, seção 3).
- O resumo colado traz uma "recomendação para a qualificação" e prazos; isso é do resumo (de IA), não decisão dela.
- `[x] quali   [ ] dissertação   [ ] fora` (marcado em 10/12 a pedido de Fernanda: "isso vamo")

### B24. Usar outros solvers do ESBMC

- **Fernanda disse (10/12):** "precisamos usar outros solvers também do ESBMC, dá pra add isso no plano". Marcada quali a pedido dela.
- **O que já existe (conferido no código, `verify/esbmc_run.py`):** quando uma execução esgota o tempo, ela é repetida
  com outros solvers (`FALLBACK_SOLVERS = ("--boolector", "--z3")`); o conjunto de opções reconhecidas inclui
  também `--bitwuzla`, `--cvc5`, `--cvc4`, `--yices`, `--mathsat` e `--smtlib`. Comentário do código: "Boolector e Z3
  terminaram alguns programas que o Bitwuzla não terminou (30/09/2026)".
- **O que falta:** não há medida sistemática de quantos programas cada solver decide, nem de quanto tempo gasta. Não
  conferi quais solvers a versão instalada (8.8.0) aceita: o binário não está no PATH desta sessão
  (`~/esbmc-master/build/src/esbmc/esbmc`).
- **Achado em 11/12 (conferido):** o ESBMC instalado em `~/esbmc-master` (8.8.0) tem **só o Z3 compilado**
  (`CMakeCache.txt`: `ENABLE_Z3=On`; `BITWUZLA`, `BOOLECTOR`, `CVC4`, `CVC5`, `MATHSAT` e `YICES` em `OFF`;
  `ESBMC_VERSOES.md` já dizia "Bitwuzla desligado no cache"). Rodando `--boolector`, `--cvc5`, `--yices`,
  `--mathsat`, `--cvc4` e `--bitwuzla` num programa trivial, todos respondem "o solver não foi compilado nesta
  versão". Pelo código (`esbmc_run.py`, linhas 150 a 158), no tempo esgotado o pipeline tenta `--boolector` e depois
  `--z3`; **com este binário a repetição com Boolector falha na hora e a com Z3 repete o solver que já esgotou o
  tempo** (leitura do código; não rodei o pipeline para ver esse caminho). Ou seja, "usar outros solvers" hoje não
  acontece nesta máquina. A comparação de solvers pede um ESBMC com mais solvers. A release oficial v8.8 de
  23/11/2026 (`esbmc-linux.zip`, 303 MB) existe; **não baixei nem rodei**, e não confirmei quais solvers ela traz (as
  notas citam correções de cvc5 e Boolector).
- **Medido em 11/12 (`scripts/medir_solvers.py`, ESBMC oficial v8.8; saída em `artifacts/solvers_2026-12-11/`):** nos 42
  programas do QuixBugs do SV-COMP, com `--unwind 10`, limite de 30 s, opções padrão, uma execução por par e 6
  execuções em paralelo (os tempos sofrem com isso):
  | Solver | Decididos (de 42) | Tempo esgotado |
  |---|---|---|
  | Bitwuzla | 6 | 36 |
  | Boolector | 6 | 36 |
  | Z3 | 3 | 39 |
  | cvc5 | 2 | 40 |
  Os solvers decidem **programas diferentes**; a união dos quatro cobre 8 programas. Cuidado ao ler: não são as opções do
  SV-COMP (k-indução, sem `--unwind`, `--python-check-exceptions`), então o número baixo diz pouco sobre o ESBMC no
  SV-COMP; o que ele mostra é que, com este ajuste, quase tudo esgota o tempo e que escolher outro solver muda quais
  programas são decididos. Não comparei com o veredito esperado das tarefas porque sem limitar a propriedade o ESBMC
  pode acusar outra exceção (ver B26).
- **Pergunta possível (proposta do assistente):** quantas hipóteses "sem decisão" (tempo esgotado, limite) passam a ter
  veredito se o pipeline tentar outro solver? Mede-se nos programas já montados, sem LLM nova; liga com a B12.
- `[x] quali   [ ] dissertação   [ ] fora`

### B25. O que o SV-COMP 2027 tem de Python (a partir da pergunta de Fernanda, 10/12)

- **Conferido em 10/12 em `sv-comp.sosy-lab.org/2027/benchmarks.php` e `python/CONVENTIONS.md` do sv-benchmarks:** o
  SV-COMP 2027 considera 5 linguagens (C, Java, SV-LIB, Python e MoXI). Python tem 4 propriedades (`arithmetic`,
  `assertion-safety`, `data-lookup`, `dynamic-typing`) e as categorias Type, Semantics e SoftwareSystems
  (Pyperformance, Boto3, Chromium-Dashboard e Vllm). Convenções: Python 3.14, `sys.argv` é qualquer lista de
  strings, biblioteca padrão permitida, cabeçalho de direitos com a origem do programa. Testemunhos (witnesses) só em
  modo demonstração. Há um canal para enviar programas (merge requests no GitLab do sv-benchmarks).
- **Não li:** as definições das 4 propriedades nem os programas das tarefas; o que as propriedades cobrem é leitura
  pelo nome (aritmética, asserção, acesso a dados, tipagem dinâmica).
- **O que pode servir (proposta do assistente, a conferir):** (a) as 4 propriedades como taxonomia padrão do que o
  ESBMC-Python verifica, para comparar com as categorias dos seus bugs; (b) as tarefas de SoftwareSystems como programas
  reais de Python já preparados para o ESBMC, para ver o que ele aceita (liga com B1 e B3); (c) os seus reprodutores em
  `possiveis_problemas/` poderiam virar tarefas enviadas ao sv-benchmarks (liga com A6).
- **Lido em 10/12 (clone só da pasta `python/` do sv-benchmarks, sem executar os programas):**
  - Cada tarefa é um arquivo `.py` mais um `.yml` com o veredito esperado por propriedade. Propriedades, pelos
    arquivos `properties/*.md`: `arithmetic` = sem `ZeroDivisionError` nem `FloatingPointError`; `assertion-safety` =
    sem `AssertionError`; `data-lookup` = sem `KeyError` nem `IndexError`; `dynamic-typing` = sem `AttributeError`
    nem `TypeError`. Combinam com as categorias de exceção dos seus bugs.
  - Pastas: `quixbugs` (42 tarefas), `vllm` (47), `boto3` (11), `chromium-dashboard` (44), `pyperformance` (32),
    `typpete` (47), `type-eval-py` (306), `ion` (2). Tarefas com algum veredito "false" (bug esperado): quixbugs 21,
    vllm 26, chromium-dashboard 24, boto3 6, pyperformance 7, typpete 7, type-eval-py 155.
  - **QuixBugs no SV-COMP:** cada programa tem `NAME_1.py` (com bug) e `NAME_2.py` (corrigido), com as entradas dos
    testes trocadas por entradas não determinísticas limitadas e uma especificação escrita no programa
    (adaptado de James Koppel, 2026 por Bruno Farias). É o mesmo desenho do oráculo de valor da A2, com versão
    corrigida como controle.
  - **vllm:** o exemplo que li (`vllm_block_pool_get_new_blocks_buggy.py`) tem como autores vLLM Team, Lucas Cordeiro e
    Weiqi Wang (Manchester), é uma **versão modelada à mão** do código real (`K = 4`, entradas limitadas, um `main()`
    escrito para o ESBMC), com par limpo e par "buggy". Ou seja, mesmo no SV-COMP o "código real de projeto" é um
    modelo escrito por gente, não o arquivo original. Li só esse arquivo; os outros podem ser diferentes.
  - **Teste rápido, não é resultado:** o ESBMC 8.8.0 (`~/esbmc-master`) com opções padrão e limite de 60 s deu
    tempo esgotado em `bucketsort_1.py`. Eu não usei as opções do SV-COMP (limite de laço etc.), então isso não diz
    que o ESBMC falha nesses programas.
- **Leitura do assistente, a conferir:** (a) para a pergunta A, as tarefas com par bug/corrigido e veredito esperado
  são um conjunto pronto, com gabarito, para o controle "ESBMC sozinho, sem LLM"; (b) o fato de os projetos reais do
  SV-COMP serem modelados à mão mostra o mesmo obstáculo que você descreveu (passar código real ao ESBMC) e dá um
  padrão-ouro para comparar com o programa que o pipeline monta; (c) memorização: tarefas de 2026 têm menos chance de
  estar no treino, mas QuixBugs é antigo.
- `[ ] quali   [ ] dissertação   [ ] fora`

### B26. Opções do ESBMC que o script do SV-COMP usa em Python e o pipeline não usa (descoberta de 11/12)

- **Origem:** Fernanda perguntou qual solver o SV-COMP usa. A ficha do ESBMC (`fm-tools`, `esbmc.yml`) traz só
  `-s kinduction` (estratégia), sem solver. Li o script que o próprio ESBMC entrega à competição, no checkout local:
  `~/esbmc-master/scripts/competitions/svcomp/esbmc-wrapper.py`. Para Python ele monta:
  `esbmc --sv-comp ARQ --k-induction --max-inductive-step 3 --k-step 2 --unlimited-k-steps --python-check-exceptions FAMÍLIA`.
  Sem `--unwind` e sem escolher solver (usa o padrão do binário).
- **Três coisas que o pipeline não usa** (busca em `src/` e `scripts/` por esses nomes: 0 ocorrências):
  1. **`--python-check-exceptions TIPOS`** (existe nas duas versões testadas, a sua build e a release oficial):
     reporta só a exceção cujo tipo está na lista; qualquer outra exceção "termina o caminho sem ser reportada, como o
     CPython", e as asserções do programa viram suposições, "para que uma falha fora da família não esconda a que foi
     pedida" (comentário do script). As famílias são as 4 propriedades do SV-COMP. **Liga com o seu problema de cinco
     confirmados com exceção diferente da do gabarito** (item 27) e com `esbmc_outra_excecao`.
  2. **Reexecução com `--ir --z3`:** o script confirma uma violação rodando de novo com aritmética de inteiros e reais
     (`--ir`, sem limite de faixa). Comentário do script: os inteiros de Python são ilimitados, mas a codificação padrão
     do ESBMC os faz dar a volta em 64 bits (esbmc#8892); "uma violação que só a codificação com volta alcança é falsa".
     Bitwuzla não aceita essa codificação, por isso `--z3`. **Liga com a B18** ("às vezes o ESBMC aponta violação e o
     Python não reproduz; temos que ver qual está errado") e com a B4/B5.
  3. **Reprodução no CPython:** o script também pega os valores dos `nondet_*` do caminho com falha, repete no CPython e
     só confirma se o programa termina com exceção da família. O pipeline já tem uma reexecução parecida
     (`replay_worker.py`). Frase do script: "uma execução real em que toda chamada nondet devolve valor no seu domínio é
     uma prova, seja qual for o contraexemplo; a reexecução pode acrescentar uma confirmação, nunca um veredito".
- **Primeira medida (11/12, `scripts/medir_solvers.py --extra`, release oficial v8.8, limite de 30 s, uma execução, 6 em paralelo e
  uma recompilação do ESBMC rodando na mesma máquina, então os tempos estão piores do que seriam):** nos 42 programas do
  QuixBugs do SV-COMP, com as opções do script do SV-COMP (`--sv-comp --k-induction --max-inductive-step 3 --k-step 2
  --unlimited-k-steps --python-check-exceptions AssertionError`), o ESBMC **decidiu 9 e esgotou o tempo em 33**. Dos 9,
  **os 9 batem com o veredito esperado** da propriedade `assertion-safety`: 8 violações achadas nas versões com bug
  (`bucketsort_1`, `get_factors_1`, `is_valid_parenthesization_1`, `max_sublist_sum_1`, `next_palindrome_1`, `pascal_1`,
  `sieve_1`, `to_base_1`) e 1 "seguro" na versão corrigida (`max_sublist_sum_2`). Das 20 tarefas com bug esperado, 8
  foram achadas em 30 s. Contra a primeira medida (sem `--python-check-exceptions`, `--unwind 10`: 6 decididos com
  Bitwuzla), são configurações diferentes e não dá para atribuir a diferença a uma opção só (B20). Isso é um número do
  "ESBMC sozinho, sem LLM" nesse conjunto, a ser repetido com mais tempo e sem a recompilação em paralelo antes de entrar
  em qualquer texto.
- **Teste em um programa do piloto (11/12; `artifacts/b26_2026-12-11/`; um programa, uma execução; não é resultado):**
  `3d6ecb695f09_a1.py` (caso `OTHER_FAILURE`: na build da master o ESBMC acusou "dereference failure" e o CPython
  levantou `TypeError` em outro ponto). Com a release oficial v8.8, `--unwind 5`, **com e sem**
  `--python-check-exceptions TypeError,AttributeError,KeyError,IndexError,ZeroDivisionError,ValueError,AssertionError`,
  a saída foi a **mesma nos dois**: `VERIFICATION FAILED` por "unwinding assertion loop 2" em `strcmp`, ou seja, limite de
  voltas curto na biblioteca, e não a falha de memória que a build da master mostrou. Portanto este caso **não
  demonstra** o efeito da opção, e mostra que o mesmo programa dá leitura diferente entre a build da master e a release
  (o pipeline faria ainda o reforço de voltas da biblioteca, que eu não repeti). Para medir de verdade a opção, é preciso
  repetir em vários programas com um desfecho "outra exceção" ou "violação não reproduzida" e usar o mesmo binário nas
  duas condições.
- **B24 em 2 programas do motor (11/12; `artifacts/solvers_2026-12-11/motor_sem_decisao.json`; `--unwind 5`, 120 s; só 2
  programas, não é resultado):** o `37d2ee2f6a12` (que deu `ESBMC_TIMEOUT` na build da master, só com Z3) foi decidido pelo
  **Bitwuzla em 38 s** (violação); Z3, Boolector e cvc5 esgotaram os 120 s. No `71ebe46686d2` o Bitwuzla decidiu em 2 s e
  o Z3 em 4 s. Bitwuzla decidiu os 2; os outros 1 de 2 cada. Indício a favor de testar o Bitwuzla como solver padrão ou
  como plano B, mas ainda sem reexecutar o pipeline inteiro (a violação precisa passar pela reexecução no CPython).
- **Também existe** `--python-typecheck` (mypy --strict; só na release oficial) e `--python-ignore-assertions`. Não li
  o que fazem além da linha de ajuda.
- **Não medi nada ainda.** Medidas possíveis, sem LLM: (a) rodar de novo com `--ir --z3` os casos em que o ESBMC acusa e o
  Python não reproduz; (b) usar `--python-check-exceptions` com a família de cada hipótese e contar quantos "outra
  exceção" viram confirmação ou desaparecem. Antes de ligar qualquer uma ao pipeline, medir (B20: uma mudança por vez).
- **(11/12) Fernanda: confirmou quali, na versão só de medir** (sugestão do assistente: medir `--python-check-exceptions` e `--ir --z3` sem ligar ao pipeline antes de medir).
- `[x] quali   [ ] dissertação   [ ] fora`

---

### B27. LangChain, LangGraph e RAG (pergunta de Fernanda, 15/12)

- **Fernanda perguntou (15/12):** "tava dando uma estudada langchain langgraph e rag, seria algo interessante pro pipeline?"
- **Leitura do assistente (não é decisão):** LangChain e LangGraph são bibliotecas de orquestração; o pipeline já tem a
  dele, em Python determinístico (detecção, síntese, ESBMC, reexecução, checkpoint e retomada). Trocar por elas não
  mudaria o resultado e seria engenharia, não pesquisa. RAG (buscar texto relevante e colocar no prompt) já existe em
  partes: exemplos por semelhança (`--example-pool`, B19), evidências do repositório (`--scan-repository-context
  evidence`) e o caderno de reparos do agente. Onde um RAG novo poderia ajudar: na montagem do programa para o ESBMC
  (82% dos tokens na rodada de 16/11), buscando as limitações conhecidas do ESBMC-Python e reparos que já deram certo
  para erros parecidos, para gastar menos reparos. Seria uma variante medida contra a base (B20), não uma troca.
- `[ ] quali   [ ] dissertação   [ ] fora`

### B28. `None` inventado pelo harness em atributo (caso do boto3, 15/12)

- **Caso:** scan da Amazon com o Codex (15/12), boto3, `ConditionExpressionBuilder._build_name_placeholder`
  (`boto3/dynamodb/conditions.py`). CONFIRMED com `AttributeError: 'NoneType' object has no attribute 'split'`
  quando `value.name` é `None`. No programa de teste, a LLM declarou `name: Optional[str]`; no boto3,
  `AttributeBase.__init__(self, name)` só faz `self.name = name`, então `None` só vem de `Attr(None)` (uso errado da API).
  A checagem pela entrada pública (B5) não achou função pública que reproduza (`not_reproduced`).
- **Fernanda (15/12): é falso positivo** ("vamos usar pra melhorar o harness e falar que é falso positivo").
- **Proposta do assistente:** quando um atributo só recebe um parâmetro do construtor, sem padrão `None` e sem
  chamador passando `None`, não declarar `Optional`; ou marcar o resultado como "`None` vindo do harness", como a B4
  faz com stub. Não implementado: os scans estavam rodando (uma mudança por vez, B20).
- **Fernanda (17/12): marcar, "faz igual ao stub"** (entre impedir e marcar, escolheu marcar). Feito como
  `--none-check` (ligado no perfil `completo`): um CONFIRMED cujo operando que era `None` é uma entrada (`self`,
  parâmetro ou atributo deles) sem sinal no módulo de que pode ser `None` (padrão `None`, anotação `Optional`,
  `x is None`, `x = None`) vira `INVENTED_NONE`, uma pista com o registro `none_origin`. Variável local nunca é
  marcada. Reavaliação sem LLM dos 8 confirmados do boto3 (15/12 e parte 2): 6 marcados; os outros 2 são o
  `UnprocessedItems` (já `DEPENDS_ON_LIBRARY` pela B4) e este `_build_name_placeholder`, em que o `None` chega a
  um auxiliar (`_split_attribute_name`) e a checagem, que só olha a própria função, não o vê.
- `[ ] quali   [ ] dissertação   [ ] fora`

### B29. Marcar quando o ESBMC morre por falta de memória (caso do aws-cli, 18/12)

- **Caso:** scan do aws-cli com o Codex (18/12), `utils.py::find_bucket_key`. O ESBMC passou de 11 GB num único
  programa; na primeira vez derrubou a fila inteira, na segunda o kernel matou só o ESBMC (a fila agora roda com
  teto de 11 GB e `OOMPolicy=continue`). Antes do teto, a fila tinha caído do mesmo jeito em 18/12 de manhã.
- **O que acontecia até 18/12 (conferido no código):** o executor direto do ESBMC
  (`verification/esbmc_runner.py`) classificava um processo morto pelo kernel (código de saída -9) como
  `inconclusive`; a leitura do veredito (`verify/outcome.py`) não conhece esse estado e o mandava para
  `ESBMC_ERROR`, que o relatório descreve como "erro interno do ESBMC (bug da ferramenta)". Ou seja, falta de
  memória da máquina contava como bug do ESBMC.
- **Proposta do assistente:** um veredito ou marca própria (por exemplo `ESBMC_OUT_OF_MEMORY`), separado de
  inconclusivo e de timeout, e um teto de memória passado ao próprio ESBMC (`--memlimit`), não só à fila. Para a
  quali, isso separa "o ESBMC não conseguiu decidir" de "a máquina não aguentou".
- **Feito em 18/12 (Fernanda: "faça tudo"), numa cópia separada enquanto a fila rodava:** veredito
  `ESBMC_OUT_OF_MEMORY` (grupo "não verificado", limite `esbmc_out_of_memory`) quando o ESBMC recebe SIGKILL sem
  imprimir veredito. O `--memlimit` no próprio ESBMC não foi feito: o teto da fila (systemd) já cobre a máquina, e
  o `--memlimit` mudaria o comando do ESBMC de todos os scans.
- `[ ] quali   [ ] dissertação   [ ] fora`

### B30. Reexecutar no CPython as suspeitas que o ESBMC recusa (caso do chalice, 19/12)

- **Caso:** chalice, `deploy/deployer.py::ChaliceDeploymentError._get_error_message_for_connection_error`. A LLM
  apontou `connection_error.args[0].args[0]`; o ESBMC recusou o programa ("Cannot resolve attribute 'args' on
  Subscript result") e a suspeita ficou `LLM_ONLY`. Conferida à mão em 19/12, é bug real (um `SSLError`,
  `ConnectTimeoutError` ou `ProxyConnectionError` do botocore faz o `chalice deploy` quebrar com `AttributeError`):
  aws/chalice#2222, aberta com o ok de Fernanda.
- **O que acontece hoje (conferido no relatório do scan):** a reexecução no CPython só valida contraexemplo do
  ESBMC; sem veredito, fica `replay.status = unavailable` ("ESBMC produced no verdict to validate"). A escada de
  simplificação (nível A/B) não mudou nada nesse caso (`no_change`). Nos 4 scans terminados em 19/12 há 124
  suspeitas `LLM_ONLY` que ninguém executou. Dos bugs reais da AWS achados em 18 e 19/12, nenhum veio de um
  `CONFIRMED` que se sustentou; dois vieram de suspeitas que o ESBMC não decidiu (`held` e `LLM_ONLY`).
- **Proposta do assistente:** quando o ESBMC recusa, executar no CPython a função com a entrada que a LLM escreveu
  no gatilho e registrar se a exceção apontada aparece. Isso confirma comportamento **sem** o ESBMC, então teria de
  ficar separado dos confirmados pelo ESBMC (nome próprio no relatório). Limite: a entrada pode ser inventada como
  nos falsos positivos de sempre; a checagem pela entrada pública (B5) continua necessária.
- **Fernanda (19/12): ok para registrar.**
- **Feito em 20/12 (commit `d1aaa71`, M20, atrás da flag `--cpython-fallback`, desligada por padrão e ligada no perfil `completo`):**
  quando o ESBMC recusa ou não decide o programa montado (mesmo após o self-healing), o pipeline reexecuta o programa
  no CPython confinado (sem rede, Landlock + seccomp). Se a expressão suspeita levantar exceção e passar pelos mesmos
  filtros de valores inventados (`DEPENDS_ON_LIBRARY`, `INVENTED_NONE`, `INVENTED_KEY`) e de exceção capturada pelos
  chamadores, o caso recebe o veredito `REPRODUCED_CPYTHON` (no grupo `VIOLATION_UNCONFIRMED`, separado de `CONFIRMED`
  e fora de `CHECKED`), mantendo também a checagem de entrada pública (`public_entry_check`).
- **Medição offline sem LLM nos harnesses `LLM_ONLY` salvos (20/12):**
  - `chalice` (31 `LLM_ONLY`): 21 continuam `UNSUPPORTED`, 7 falsos positivos filtrados (`INVENTED_KEY: 3`,
    `INVENTED_NONE: 2`, `DEPENDS_ON_LIBRARY: 2`), e **3 `REPRODUCED_CPYTHON`** (2 deles na função real da issue
    `aws/chalice#2222`).
  - `aws-lambda-builders` (38 `LLM_ONLY`): 32 `UNSUPPORTED`, 3 `DEPENDS_ON_LIBRARY` e 3 `REPRODUCED_CPYTHON`.
- **Do lado do ESBMC:** o mesmo caso mostrou que o ESBMC 8.8 dá **alarme falso** em `Exception("x").args[0]`
  (`AttributeError` que o CPython não lança). Reprodutores em
  `artifacts/scan_amazon_codex_2026-12-15/repro_esbmc_exc_args/`; falha igual no master de 19/12; aberta como
  esbmc/esbmc#12543 (já corrigida no ESBMC pelo PR `esbmc/esbmc#12571`, mesclado em 19/12).
- `[ ] quali   [ ] dissertação   [ ] fora`

## Parte C. Regras de medição

Não são estudos: são o que faz qualquer número da quali ser confiável. **Fernanda disse (01/12):** "número
só entra em slide ou artigo depois de auditado". Leitura do assistente: valem para qualquer escolha da parte
A.

| Regra | O que é | Estado |
|---|---|---|
| C1. Faixa de ruído (item 20) | a diferença entre rodadas iguais; um ganho só conta fora dela | r1 a r3 feitas com o ESBMC 8.6.0, que foi apagado; decisão A do plano (refazer com o 8.8.0 custa cerca de US$ 125) |
| C2. Auditoria por script (item 27) | todos os números de uma rodada saem do mesmo script | `scripts/auditar_rodada.py` feito em 07/12; falta Fernanda decidir a regra de estágio |
| C3. Regra de contagem (item 29) | o que conta como "confirmado" (mesma exceção? mesma expressão?) | 5 casos confirmados com outra exceção, a conferir um a um |
| C4. Mesmo lote (item 11) | os braços comparados rodam com o mesmo modelo, a mesma API e o mesmo ESBMC | regra proposta |
| C5. Ambiente reproduzível (item 23) | o binário do ESBMC e as versões gravados em cada rodada | parcial |
| C6. Origem de cada achado (item 21) | ao abrir uma issue, gravar o que veio da ferramenta e o que foi feito à mão | regra proposta |
| C7. Soundness, precisão e escalabilidade (item 25) | **Fernanda disse (29/11):** "sobre a quali temos que ter isso" | precisão tem medida; soundness só indireta; escalabilidade sem relação com o tamanho do código |

---

## Parte E. O que o fichamento de Fernanda já diz sobre cada ideia

Fonte: planilha `fichamento` no Google Drive, aba "Fichamento" (lida em 08/12/2026). Fernanda disse
(08/12): "meu fichamento, dá pra usar as coisas de lá". "Lido" e "a ler" vêm da coluna de status dela. O
texto entre aspas é da planilha; a ligação com cada ideia é do assistente.

| Ideia | Entrada do fichamento (ordem) | Status | O que a planilha diz |
|---|---|---|---|
| B3, B4, B5 | *Agentic Model Checking* (5) | lido | "a diferença principal é que eles trocam toda chamada por stub, e o seu pipeline copia a dependência real" |
| A1 | *Are LLMs Memorizing Bug Benchmarks?* (7) | a ler | "BugsInPy com menor risco" de memorização; "principal ameaça à validade do seu dataset derivado do BugsInPy" |
| A1 | BugsInPy (62) | lido | só título e DOI na planilha |
| A2 | *How Powerful are LLMs in Generating Formal Program Specifications?* (46) | a ler | "geração de especificações continua difícil e avaliar a especificação é parte crítica do problema" |
| A2 | *Evaluating GPT-4o … VeriFast* (47) | a ler | "frequentemente gera especificações que não verificam ou são redundantes" |
| A3 | *An Empirical Evaluation of Locally Deployed LLMs for Bug Detection in Python* (10) | a ler | "trabalho mais próximo do seu dataset; métrica fraca e sem verificação formal" |
| A4 | *Towards Automated Verification of LLM-Synthesized C Programs* (SynVer, 22) | a ler | verificação de código sintetizado por LLM, em C |
| A4 | *From Natural Language to Verified Code … Dafny* (23) | a ler | "feedback formal iterativo melhora fortemente a taxa de sucesso" |
| A4 | *Formal-Method-Guided Vibe Coding* (45) | a ler | "falhas formais se tornam prompts de correção"; foco em código gerado |
| A5 | *Agentic Property-Based Testing* (33) | a ler | "56% eram bugs válidos e 32% reportáveis"; mesmo objetivo dos scans, com teste no lugar do ESBMC |
| A5 | *RepoAudit* (9) | a ler | "referência direta do modo scan" |
| B1 (9 de tipo) | *Automated Type Annotation in Python Using LLMs* (29) e *Prompt Less, Infer More* (31) | a ler | anotação de tipo pela LLM conferida por ferramenta; "base do nível D" |
| B3 (degrau B) | *Program Slicing in the Era of LLMs* (51) | a ler | o recorte "deve ser feito por algoritmo sobre a AST, não pedido à LLM" |
| B8 | *A New Era … Self-Healing Software* (32) | a ler | reparo com feedback formal; "possível extensão futura" |

---

## Parte D. Para levar ao orientador

Perguntas que esta lista deixa abertas (redação do assistente; Fernanda ajusta):

1. Qual é o estudo principal da quali, e se há um secundário (parte A)?
2. Das melhorias da parte B, quais são necessárias para esse estudo, e quais ficam para a dissertação?
3. Qual ESBMC usar daqui em diante, e se vale pagar para refazer a faixa de ruído (C1)?
4. Qual conjunto de bugs, que o pipeline nunca viu, serve de teste final (A1)?
5. Data da qualificação e formato do texto.

---

## Uso de IA

Claude Code montou esta lista em 08/12/2026, a pedido de Fernanda, a partir do `PLANO_QUALI_2026-11-28.md`
(seções 2 a 10 e anexo). Não acrescentou ideia que não estivesse lá, exceto a divisão em estudos da parte A
(A3 vem da conversa de 08/12), a estimativa de tempo e as perguntas da parte D. As frases de Fernanda estão
marcadas; agrupamentos, riscos e propostas são do assistente. As etiquetas ficam em branco para Fernanda e o
orientador.
