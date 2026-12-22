# Plano até a qualificação, versão 2 (28/11/2026)

Estado: **proposta do assistente, aguardando revisão de Fernanda**. É o único plano da qualificação:
substitui o de 24/11, que foi juntado aqui. O detalhe de cada ideia, com a conferência no código, está
no anexo, no fim deste arquivo (itens 1 a 25). No texto eles aparecem como "anexo, item N".

Desenho que este plano segue: `docs/desenho/specs/2026-11-24-comparacao-arquiteturas-llm-esbmc-design.md`.
Datas são sugestão e dependem da data da qualificação, que falta confirmar com o orientador.

## 0. Foco depois de 02/12/2026 (acrescentado em 01/12/2026)

- **Decisão de Fernanda (01/12):** depois de amanhã (02/12), o trabalho passa a ser só a qualificação, "seguindo
  o processo científico completo": ler a literatura, pesquisar, melhorar o pipeline e usar tudo o que foi
  aprendido nos dois artigos lidos (a confirmar com ela quais dois: o plano cita o *Agentic Model Checking*
  e o *SpecVerify*). Avaliação dela: "ainda está bem raso o que temos".
- **Ordem do processo (proposta do assistente, para Fernanda avaliar):**
  1. Pergunta e hipótese escritas por Fernanda (seção 2 e item 25), antes de qualquer rodada nova.
  2. Leitura e pesquisa dirigidas por essas perguntas (itens 1 a 25 do anexo e a lista de leituras em
     `docs/literatura/leituras_recomendadas.md`), com fichamento no estilo da planilha do artigo.
  3. Melhorias no pipeline, uma por vez, cada uma com a medida que ela deve mover (seção 6).
  4. Rodada com critério e regra de contagem escritos antes (item 27), em conjunto independente dos 47.
  5. Auditoria dos números por script (item 27) antes de qualquer texto ou slide.
- **O que a revisão dos slides e do artigo de 01/12 deixou como pendência (cada um tem item no anexo):**

  | Pendência | Onde está no plano |
  |---|---|
  | Os 20 defeitos que o ESBMC não aceitou (9 de tipo, 7 de construção, 2 de biblioteca, 2 de falha) e a divisão por motivo só existir para a rodada de 16/11 | item 26 |
  | Auditoria dos números das rodadas com um script só (unidades diferentes, 106/105/103 hipóteses, "5 de 6", "9 de 13") | item 27 |
  | O "LLM sozinho" tem dois números conforme o critério: 47 de 47 pela função e 8 de 47 pelo trecho exato (122 apontamentos); decidir qual entra e medir também em conjunto independente | itens 25 e 27 |
  | Solver: os logs das três rodadas dos 47 mostram **Bitwuzla 0.9.0**; o artigo e o slide diziam Z3. O `esbmc.sh` com Z3 é o build de 22/11. Registrar em `ESBMC_VERSOES.md` o solver de cada binário | item 23 |
  | Issues e PRs no ESBMC-Python: 43 e 8 nos slides (até 30/11) contra 42 e 6 no levantamento de 25/11; a tabela por grupo soma 42 | item 27, ponto 5 |
  | Self-healing: o slide 9 tem a nota "(foi desligado)", o slide 16 diz "ligado em 02/11" e a Discussão diz "rendeu pouco"; deixar escrito em quais rodadas ficou ligado | item 23 e `cli_args.py` |
  | O modo scan precisa de conferência manual no fim (conferida issue por issue); medir quanto tempo isso custa e quais filtros automáticos poderiam reduzir | itens 22 e 25 |
  | Linha do tempo das mudanças do pipeline (set. a nov.): hoje está em `docs/experimentos/README.md`, mas sem a razão de cada decisão em uma linha; para a quali, escrever "mudança, medida antes e depois, decisão" | item 26 e seção 8 |
  | Notas de fala: os tempos acumulados dos slides ficaram desatualizados depois dos slides novos (LLM, linha do tempo) | só apresentação |

- **Regra de trabalho (de Fernanda, 01/12):** número só entra em slide ou artigo depois de auditado; toda
  melhoria vista na revisão entra aqui na hora (já valia: "sempre inclua as melhorias no plano da quali").

## 1. O que mudou em relação a 24/11

- Fernanda leu o *Agentic Model Checking* (Sun, Liu, Alqasimi, Cordeiro, Kroening e Xue,
  arXiv:2605.21434, versão 2) e o código dele, e decidiu em 28/11 aproveitar o máximo das ideias no
  pipeline. O código não roda aqui (é para C e CBMC). O que passa são as regras, reescritas em Python.
- As ideias foram organizadas em quatro frentes: montar o programa para o ESBMC (seção 3.1), validar o
  contraexemplo (seção 3.2), regras de solidez (seção 3.3) e defeitos de resultado errado (seção 3.4).
- A fase 4 de 24/11 (prompts de detecção e code smells) sai para "Depois". No lugar entra a validação
  do contraexemplo. **Proposta do assistente:** no plano de 24/11, a fase 4 já era a primeira a cortar
  em caso de atraso, e a validação ataca o alarme falso, que é a medida principal. Decisão de Fernanda.
- O artigo da disciplina PGENE601 tem prazo em 07/12. Até lá, este plano só avança no que não
  concorre com ele (fase 0).
- Defeitos de resultado errado entram no núcleo, não em "Depois" (seção 3.4), por decisão de Fernanda.
- Prazo: experimentos até 31/01/2027; fevereiro só para a escrita.

## 2. O que a qualificação precisa mostrar

Três coisas, cada uma com número medido:

1. **O que o método faz:** a LLM aponta um defeito em código Python real, o ESBMC acha a falha e o
   CPython reproduz na função real. O defeito pode ser uma exceção ou um resultado errado. Fernanda,
   28/11: "falei várias vezes que não queria só bug de exceção". A restrição a exceções é o limite da
   confirmação automática de hoje, não o escopo do trabalho (seção 3.4).
2. **Quanto ele rende e onde perde:** o funil por etapa em bugs reais conhecidos, com a taxa de
   alarme falso medida nas versões corrigidas.
3. **O que foi feito para render mais:** cada degrau e cada etapa de validação, com o ganho e o custo
   medidos, e a fonte de cada escolha (boa parte vinda do Agentic Model Checking, adaptada).

Avaliação de Fernanda sobre o artigo da PGENE601 (30/11/2026, noite, revisando as perguntas de pesquisa
nos slides): "não gostei muito dessa pesquisa, ficou bem rasa, mas é o que temos e iremos melhorar muito
pra quali". Pediu para registrar aqui todas as melhorias que aparecerem (ver também a seção "Melhorias vistas
na escrita do artigo PGENE601" no anexo). Pendente: ela dizer o que achou raso, para virar item concreto.

### 2.1 As três qualidades da análise (Fernanda, 29/11; anexo, item 25)

Fernanda, 29/11: "sobre a quali temos que ter isso":

| Qualidade | Significa |
|---|---|
| Soundness | Na dúvida, avisa, então nunca deixa bug passar |
| Precisão | Quase não dá alarme falso |
| Escalabilidade | Roda rápido em código grande |

Onde cada uma já aparece nas medidas da seção 6 (leitura do assistente, a conferir por Fernanda):

| Qualidade | Medida da seção 6 |
|---|---|
| Soundness | medida 1 (bugs conhecidos confirmados; os que faltam são bugs que passaram) e medida 4 (hipóteses que viraram "seguro" num degrau com stub, anotação ou aperto) |
| Precisão | medida 2 (confirmações na versão corrigida) |
| Escalabilidade | medida 6 (tokens e segundos); falta medir em função do tamanho do código |

As perguntas de pesquisa formais estão em `docs/historico/planejamento/desenho_completo_qualificacao_2026-11-17.md`,
seção 3, ainda marcadas "a decidir" com o orientador. Este plano não as fixa.

Formato do texto da qualificação: falta conferir com o orientador o que o programa exige. Proposta de
partes, a confirmar: introdução e problema, trabalhos relacionados, método, resultados preliminares,
ameaças à validade e cronograma até a defesa.

## 3. O pipeline depois das mudanças

O princípio do artigo é "a LLM propõe, o verificador decide". Aqui ele já vale: a LLM levanta a
hipótese, o ESBMC procura a falha e o CPython reproduz. As mudanças propostas ficam em volta disso.

```
hipótese da LLM
  → 3.1 montar o programa: sonda escolhe o degrau inicial; desce a escada até o ESBMC aceitar
  → ESBMC: veredito, contraexemplo ou inconclusivo
  → 3.2 validar o contraexemplo: etapa 1 (funções chamadas reais), etapa 2 (chamadores),
        etapa 3 (entrada pública), revisão de contrato (só marca)
  → relatório: veredito, degrau, etapa que confirmou, ativo ou latente, custo
```

### 3.1 Montar o programa para o ESBMC: a escada

Cada hipótese tenta os degraus em ordem e para no primeiro que o ESBMC aceita. Cada resultado grava
o degrau em que saiu.

| Degrau | O que vai para o ESBMC | De onde vem a ideia | Custo de LLM | Anexo |
|---|---|---|---|---|
| 0 (atual) | função alvo e dependências do mesmo arquivo, copiadas | pipeline atual | nenhum | |
| 0,5 | copia só as funções chamadas simples: até 30 linhas, mesmo arquivo, sem laço, sem recursão, sem `*args`/`**kwargs`; o resto vira stub | regra fixa do BMC-Agent (`_should_inline_callee`) | nenhum | 1, 7 |
| R | troca por stub só a dependência de onde vem o erro, e converte de novo (no máximo 2 vezes) | nova tentativa do BMC-Agent (`auto_retry_registry.py`); aqui já feito para biblioteca (`verify/oracle.py`) | nenhum | 16 |
| A | todas as funções chamadas viram stub | desenho de 24/11 | nenhum | |
| D | anotações de tipo propostas pela LLM, conferidas pelo ESBMC | desenho de 24/11 | sim | 2, 18 |
| B | recorte da função até a expressão suspeita | desenho de 24/11 | nenhum | |

A ordem entre 0,5 e R é proposta do assistente: os dois preservam mais código real que o A.

**Configuração por hipótese (Fernanda gostou da ideia, 28/11; anexo, itens 13 e 15).**
- No artigo, um agente escolhe, para cada função, o que checar, o limite, o tempo, e se cada função
  chamada é copiada ou vira stub. As garantias continuam relativas a essas escolhas (§III-B2).
- Em Python, a parte de "o que checar" quase não passa, porque a propriedade é a exceção da
  hipótese. Passam a escolha do degrau de partida, do limite de laço, do tempo, e de quais
  dependências copiar.
- Proposta em dois passos, do barato ao caro:
  1. **Configuração fixa (fase 1):** uma sonda sem LLM escolhe o degrau de partida. Exemplo: se uma
     dependência tem uma construção que o ESBMC recusa, começa no 0,5 ou no R. O limite e o tempo
     seguem as regras de `verify/esbmc_run.py`, que já existem.
  2. **Configuração pela LLM (fase 3, como braço medido):** a LLM propõe, para cada hipótese, quais
     dependências copiar, o limite e o tempo. As travas são as do artigo (Tabela I):
     - a LLM não pode tirar da cópia o que a regra fixa mandou copiar;
     - uma proposta que falha volta à configuração fixa;
     - cada resultado grava a configuração usada.
     Só entra se ganhar da configuração fixa acima do ruído.

**Pré-requisito dos degraus com stub (proposta do assistente; anexo, item 22).** Hoje a reexecução
no CPython recoloca só o corpo original da função alvo. As funções chamadas continuam as do harness
(`verify/source_replay.py`). Nos degraus 0,5, R e A, a reexecução usaria os stubs e deixaria de
proteger contra stub permissivo. Regra proposta: **degrau que troca dependência por stub só vale se a
reexecução usar as funções chamadas reais.** Base possível: o "nível real" de `verify/differential.py`,
que importa o módulo verdadeiro sem rede.

### 3.2 Validar o contraexemplo

No artigo, mais da metade da dificuldade está aqui, não na verificação (§III-D). Etapas propostas,
na ordem do artigo (anexo, item 22):

| Etapa | O que faz | Aqui hoje | Proposta |
|---|---|---|---|
| 1. Funções chamadas reais | reexecuta com os corpos reais e as entradas do contraexemplo | só o alvo é recolocado; as entradas fixas já existem (`seeds_only=True`) | reexecutar com o módulo verdadeiro (pré-requisito da seção 3.1) |
| 2. Chamadores | cada chamador pode passar os valores do contraexemplo? | quase ausente; `HANDLED_BY_CALLER` só vê se o chamador trata a exceção | começar sem ESBMC: chamador que passa um valor fixo diferente fecha a ligação (`caller_facts.py`); depois, um harness por chamador |
| 3. Entrada pública | um programa chama a entrada pública e chega à falha | feito à mão por Fernanda antes de cada issue | a LLM escreve o programa, o CPython decide; só conta exceção cujo rastro passa pela função alvo, na linha da hipótese |
| 4. Revisão de contrato | a LLM julga se a entrada é permitida no projeto | existe, mas julga sozinha e foi ajustada nos mesmos casos que a avaliam | rodar depois das etapas 2 e 3, e só marcar ("provavelmente irrealista"), sem tirar da contagem |

Resultados novos no relatório: "confirmado pela entrada pública", separado do `CONFIRMED` da função
isolada, e "ativo ou latente" (anexo, itens 4 e 12).

**Ajuste do contraexemplo falso (§III-E; anexo, item 14).** Quando o ESBMC acha a falha e o CPython
não reproduz (`UNVALIDATED`), a LLM poderia propor apertar o tipo de uma entrada, e o ESBMC rodaria
de novo. O aperto só entraria se os chamadores o sustentassem, e nunca em função pública. Risco: um
bug real virar "seguro". Proposta: fica para depois das etapas 1 a 3.

### 3.3 Regras de solidez

Valem em todos os degraus e etapas. As três primeiras vêm do código do BMC-Agent.

1. **A LLM só marca, não apaga** (`soundness_policy.py`; anexo, item 9). Só uma checagem fixa ou uma
   reprodução tira um achado da contagem. A revisão de hipóteses (`hypothesis_review.py`) e a
   revisão de contrato, se usadas, só marcam.
2. **Função pública não recebe suposição tirada dos chamadores** (`boundary_detector.py`; anexo,
   itens 8 e 12). Hoje `guard_assumptions`, `HANDLED_BY_CALLER` e a variante A12 do scan usam os
   chamadores do repositório também em função pública. Quem chama de fora pode passar qualquer coisa.
   Falta decidir o critério de "público" em Python. Proposta: nome sem `_`, ou o `__all__` quando o
   módulo tiver um.
3. **Restrição nova precisa de justificativa** (Definição 1 do artigo; anexo, item 2). Uma anotação
   ou suposição proposta pela LLM só entra se nenhum chamador observado a contradisser e se ainda
   existir entrada que a satisfaça. Hoje `caller_facts.py` faz isso para as entradas. A regra
   estende a checagem às anotações da opção D.
4. **`CONFIRMED` não muda** (regra de 24/11): mesma exceção, na linha da hipótese, na função real no
   CPython. Para resultado errado, `VALUE_CONFIRMED` continua exigindo as duas coisas: a versão com
   bug viola a pós-condição, e a versão corrigida a cumpre.

### 3.4 Defeitos de resultado errado (anexo, item 24)

- Situação: o scan já **acha** defeitos de resultado errado. As 9 issues de origem "leitura" no artigo
  PGENE601 são desse tipo. O que falta é a **confirmação automática**. Hoje quem escreve a
  propriedade é Fernanda, à mão: `assert` em 7 das 14 issues.
- O que já existe: o oráculo de valor. A LLM escreve uma pós-condição, o ESBMC procura entrada que a
  viole e o CPython confirma (`VALUE_CONFIRMED`, `VALUE_VIOLATION`, `PROPERTY_REJECTED`). Ele só foi
  usado na rodada de 17/10.
- Proposta do assistente, em ordem de custo:
  1. **Os 7 `assert` de Fernanda como gabarito:** rodar o oráculo de valor nessas funções e ver se a
     pós-condição da LLM pega o mesmo defeito.
  2. **Versão corrigida como controle:** onde a issue tem correção, a pós-condição precisa passar na
     versão corrigida (`PROPERTY_REJECTED` mede o alarme falso do oráculo).
  3. **Os 176 bugs de resultado errado do V2** como conjunto de avaliação, com bug e corrigidos.
  4. **Oráculo de valor ligado no scan**, para as hipóteses que hoje ficam só como suspeita da LLM.
- As ideias do artigo também valem aqui:
  - a pós-condição é uma proposta da LLM, e só a versão corrigida e o CPython decidem (regra 1 da
    seção 3.3);
  - a escada da seção 3.1 serve para o programa que verifica a pós-condição;
  - a validação da seção 3.2 também se aplica.

## 4. Regras de trabalho

As de 24/11 continuam: uma frente por vez; fonte conferida para cada técnica; barato antes de caro;
rodada paga só com estimativa e autorização; toda rodada registrada em `docs/experimentos/README.md`;
números do dataset atual são de desenvolvimento; nada de commit sem pedido; tags congeladas intocadas.

Novas (propostas):

- **Régua de ruído** (anexo, item 20): a diferença entre r1, r2 e r3 da rodada de referência é a faixa
  de ruído. Um ganho só conta se ficar fora dela. A faixa é refeita quando o modelo ou o ESBMC mudam.
- **Mesmo lote** (anexo, item 11): os braços de uma comparação rodam no mesmo lote, com o mesmo modelo,
  o mesmo caminho de API e o mesmo binário. No artigo, a falta disso enfraqueceu a ablação.
- **Custo com cobertura** (anexo, item 6): cada rodada paga diz quantas chamadas têm tokens e custo
  conhecidos (`llm/usage_summary.py`), e não só o total.
- **Origem de cada achado** (anexo, item 21): ao abrir uma issue, gravar o veredito do pipeline, a pasta
  do scan e o que foi feito à mão.
- **Ambiente reproduzível** (anexo, item 23): o binário do ESBMC fica em disco interno, com o SHA-256 em
  `ESBMC_VERSOES.md`. Cada rodada grava as versões do Python e do Claude Code.

## 5. Fases

**Prazo (Fernanda, 28/11):** "a quali eu preciso ter tudo ok até janeiro", e "fevereiro ser só a
escrita". Então todos os experimentos terminam até 31/01/2027, e fevereiro fica só para o texto e
os slides. A data da qualificação ainda falta confirmar com o orientador.

### Núcleo e extras

Para caber em janeiro, o trabalho foi dividido em duas partes (proposta do assistente):

- **Núcleo, sem o qual a qualificação não fecha os três pontos da seção 2:**
  - faixa de ruído (r1 a r3);
  - degraus 0, 0,5, R, A e B medidos sem LLM;
  - reexecução com as funções chamadas reais;
  - os degraus que ganharem, dentro do pipeline;
  - regra de função pública;
  - oráculo de valor medido nos 7 `assert` e nas versões corrigidas (seção 3.4);
  - rodada de desenvolvimento com bug e corrigida, exceção e resultado errado;
  - etapa 1 da validação e a taxa de alarme falso dos scans na conferência manual;
  - bugs novos rodados uma vez.
- **Extras, só se o núcleo estiver em dia:**
  - opção D (anotações pela LLM);
  - configuração pela LLM;
  - etapa 2 com harness do chamador;
  - etapa 3 automática;
  - revisão de contrato no conjunto separado;
  - oráculo de valor ligado no scan;
  - self-healing comparado com os degraus.
  O que não couber entra no texto como trabalho em andamento.

### Cronograma

| Fase | Período sugerido | O que entrega | Custo de LLM | Porta de saída |
|---|---|---|---|---|
| 0. Em paralelo ao artigo | 28/11 a 07/12 | repetições r2 e r3 (feitas em 28 e 29/11, com o ESBMC 8.6.0 de `de72a905`, hoje apagado) e a faixa de ruído; ambiente (item 23), incluindo conferir se o `--boolector` falha em silêncio. **Em 01/12 o ESBMC passou a ser o 8.8.0; ver decisão A no calendário** | só as repetições | faixa de ruído registrada |
| 1. Medir sem LLM | 08/12 a 14/12 | medição de 24/11 como script com teste (plano `2026-11-24-niveis-de-verificacao-fase1.md`); degraus 0,5, R, A e B medidos nas 117 rejeições (aceitação); contagem de funções públicas com suposição ou `HANDLED_BY_CALLER` (item 8) | nenhum | Fernanda escolhe os degraus, com a tabela |
| 1b. Bugs novos e oráculo de valor | 08/12 a 14/12 | regra de inclusão dos bugs novos escrita **antes** da coleta (a coleta corre em paralelo até 08/01, com exceção e resultado errado); oráculo de valor nos 7 `assert` de Fernanda | baixo (oráculo em 7 funções; estimar antes) | regra aprovada; oráculo comparado com os `assert` |
| 2. Construir | 15/12 a 21/12 | reexecução com as funções chamadas reais (pré-requisito); degraus escolhidos, atrás de opção desligada por padrão; regras 1 a 3 da seção 3.3 | nenhum no núcleo | suíte passando; reexecução real testada |
| Pausa | 22/12 a 04/01 | | | é a maior reserva de tempo do plano, se for preciso |
| 3. Rodada de desenvolvimento | 05/01 a 11/01 | braços comparados nos bugs com bug e corrigidos: exceção pela escada, resultado errado pelo oráculo de valor (os 176 do V2, ou uma amostra); `UNVALIDATED` por degrau | **pago, com autorização** | braço escolhido pela regra da seção 6 |
| 4. Validação do contraexemplo | 12/01 a 18/01 | etapa 1 já pronta na fase 2; taxa de alarme falso dos scans na conferência manual; etapas 2 e 3 como extra | baixo | taxa de alarme falso dos scans registrada |
| 5. Teste em bugs novos | 19/01 a 25/01 | pipeline rodado **uma vez**, com o braço escolhido | **pago, com autorização** | número de desempenho da qualificação |
| Folga dos experimentos | 26/01 a 31/01 | repetir o que falhou por ambiente; fechar os números | | todos os números registrados em `docs/experimentos/README.md` |
| 6. Texto e slides | 01/02 a 28/02 | só escrita: método, trabalhos relacionados, resultados, ameaças à validade, cronograma até a defesa, slides | nenhum | versão para o orientador por volta de 20/02; ajustes até 28/02 |

As fases 1b e 5 se ligam: os bugs novos são coletados em dezembro e começo de janeiro, mas só rodam
na fase 5, uma vez.

### Calendário de 01/12 a 31/01 (refinado em 01/12/2026; proposta do assistente, datas dependem de Fernanda)

Serve de lista de tarefas do dia a dia. Cada linha liga ao item do anexo. "Pago" = rodada com LLM, só com
estimativa e autorização (seção 4). Perto de entrega vale o mínimo do dia: até 07/12 só entra o que está
marcado como "quali, pouco".

| Semana | Artigo e disciplina | Quali (o que fazer) | Entrega da semana |
|---|---|---|---|
| **01 a 07/12** | artigo PGENE601 até 07/12 (prioridade) | quali, pouco: (1) **02/12, Fernanda revê** as candidatas a issue (`possiveis_problemas/README.md`; hoje só a nº 83 é candidata de verdade) e decide se comenta na #9312; (2) decide o ESBMC das próximas rodadas (decisão A abaixo); (3) trocar o caminho do binário nos scripts de 28/11 (`rodar_47_repeticao_*`), que apontam para um build apagado | decisões A, B e C registradas |
| **08 a 14/12** | | **Fase 1 e 1b, sem LLM**: (a) script que divide os motivos de parada nas rodadas de 16/11, 28/11 e 29/11 com a mesma regra (item 26.3; item 27 pede o mesmo script para todos os números, porque a de 16/11 deu 18 e não 20 ao recalcular); (b) **degraus 0,5, R, A e B** medidos nas 117 rejeições; (c) contagem de funções públicas com suposição (item 8); (d) **os 9 de tipo não inferido, teste com anotação escrita à mão** (barato, sem LLM): quantos passam a chegar ao ESBMC 8.8.0; (e) oráculo de valor nos 7 `assert` de Fernanda (pequeno, estimar antes); (f) regra de inclusão dos bugs novos escrita **antes** da coleta | tabela dos degraus; tabela dos 9; regra dos bugs novos aprovada |
| **15 a 21/12** | | **Fase 2, construir**: (a) reexecução com as funções chamadas reais (pré-requisito dos degraus com stub); (b) degraus escolhidos, atrás de opção desligada; regras 1 a 3 da seção 3.3; (c) **consertos de pipeline achados em 01/12**: não anotar atributo de `set` (mavproxy_989 e 741, reprodutor 80), nome único para o stub duplicado (pyserial_820), incluir métodos auxiliares no recorte (pythoncan_1811), desempacotar em atributo (pymodbus_2977, reprodutor 82), versão síncrona para `async` (opcua_1826) e stub de `array.array` (pymavlink_1058 e 1259); (d) anotação de tipo para os 9, no pipeline | suíte passando; cada conserto com teste |
| **22/12 a 04/01** | | **Pausa** (maior reserva do plano). Se sobrar tempo: coletar bugs novos, só coleta, sem rodar nada pago; reduzir os casos sem reprodutor (pythoncan_1293, udsoncan_291, minimqtt_5) | lista de bugs novos coletados |
| **05 a 11/01** | | **Fase 3, rodada de desenvolvimento (paga, com autorização)**: braços nos bugs com bug e corrigidos; exceção pela escada, resultado errado pelo oráculo de valor; **inclui rodar de novo os 20 casos recusados com o pipeline consertado** (item 26) e o relatório de `UNVALIDATED` por degrau | braço escolhido pela regra da seção 6 |
| **12 a 18/01** | | **Fase 4**: taxa de alarme falso dos scans na conferência manual; etapa 1 da validação já pronta; etapas 2 e 3 só como extra; segunda leitura dos números de cada rodada pelo script de auditoria (item 27) | alarme falso dos scans registrado |
| **19 a 25/01** | | **Fase 5, teste em bugs novos (pago, com autorização), uma vez**, com o braço escolhido | número de desempenho da qualificação |
| **26 a 31/01** | | **Folga**: repetir o que falhou por ambiente; fechar os números; tudo em `docs/experimentos/README.md` e `ESBMC_VERSOES.md`; atualizar `possiveis_problemas/` com o ESBMC usado | todos os números registrados; **31/01: fim dos experimentos** |
| **Fevereiro** | | só escrita (fase 6) | versão para o orientador por volta de 20/02 |

**Decisões que dependem de Fernanda (02/12 em diante):**

- **A. Qual ESBMC nas próximas rodadas.** O 8.6.0 de `de72a905`, usado nas rodadas r1, r2 e r3 e nos
  números do artigo, foi apagado em 01/12 a pedido dela (o commit pode ser recompilado, uns 40 minutos).
  Opção 1: usar o ESBMC 8.8.0 (master de 01/12) daqui para frente e **refazer a faixa de ruído** (3
  repetições de 47; a rodada de 16/11 custou cerca de US$ 42, ou seja uns US$ 125 no total, pago,
  precisa de autorização). Opção 2: recompilar `de72a905` e manter a faixa de ruído que já existe, e usar o
  8.8.0 só nas comparações pequenas. Recomendação do assistente: opção 1, porque o ESBMC do texto da
  qualificação deve ser o mais novo e um braço só pode ser comparado com a faixa feita no mesmo binário
  (regra "mesmo lote", seção 4). Os números do artigo da PGENE601 ficam como estão, com o ESBMC antigo.
- **B. Quais candidatas a issue abrir.** Regra dela: só se não houver contorno. Hoje só o reprodutor 83
  (`except` com tipo com ponto, #9312 fechada mas ainda reproduz). O 80 (crash de 3 linhas) tem contorno
  no pipeline; abrir ou não é escolha dela.
- **C. Quando é a data da qualificação** (falta confirmar com o orientador); o calendário acima vale até
  31/01 de qualquer jeito.

**O que já foi feito em 01/12/2026** (registro): ESBMC do master compilado; os 20 casos recusados rodados
de novo (a recusa continua em quase todos); `possiveis_problemas/` atualizado (20 e 79 saíram, 80, 82 e 83
entraram); descoberta de que 3 das "recusas do ESBMC" são do nosso pipeline.

Em caso de atraso, cortar nesta ordem: extras; degrau B; amostra menor dos 176 bugs de resultado
errado; braços além de `base`, `base+0,5`, `base+R` e `base+A`. Nunca a fase 5 nem a faixa de ruído.
Fevereiro não recebe experimento novo: o que não fechar até 31/01 entra no texto como trabalho em
andamento.

### Roteiro de estudo e escrita, de 08/12 a março (proposta do assistente, em 01/12/2026; Fernanda ajusta)

Meta dela: **qualificar em março**, com tudo pronto no fim de **fevereiro**; o prazo final é abril, que
fica como reserva. Feriados (Natal, Ano Novo) entram na conta: por isso há uma regra de **mínimo do dia**.

**Regra do dia.** Todo dia faz uma coisa pequena, mesmo em feriado:

- dia normal: 1 bloco de leitura (um artigo da lista da semana) **ou** de escrita, e 1 linha no registro
  de achados (abaixo);
- feriado e semana de entrega: só o mínimo, que é ler o resumo e a conclusão de um artigo e escrever 1
  linha no registro;
- sexta-feira: ela escreve, com as palavras dela, 1 parágrafo curto "o que li esta semana e o que muda no
  nosso trabalho". Esse parágrafo vira rascunho de trabalhos relacionados.

**Lista de leitura = o fichamento** (`docs/literatura/fichamento.md`, 64 entradas: 21 S, 25 A, 18 B). Os
artigos S vêm primeiro. Eles estão agrupados por tema para cada semana ter uma pergunta só. A ordem é
sugestão; Fernanda troca o que quiser. Os itens "A" e "B" entram só quando o capítulo de trabalhos
relacionados pedir.

| Semana | Tema e pergunta da semana | Artigos S do fichamento |
|---|---|---|
| 01 a 07/12 | **nada novo.** Artigo da PGENE601 até 07/12; só a linha do dia no registro | nenhum |
| 08 a 14/12 | Python e ESBMC: o que já existe para verificar Python? | ESBMC-Python (2407.03472); LLM-Assisted Translation and BMC of Python (Shivaji); PyVeritas |
| 15 a 21/12 | LLM e verificação formal: como outros ligam as duas coisas? | Can LLMs Model Programs Formally? (Chen); Dafny (Erfan); SynVer (Mukherjee) |
| 22/12 a 04/01 | autocorreção com retorno de ferramenta (leve, feriados) | Self-Debug; Reflexion (CRITIC, que é A, se sobrar tempo) |
| 05 a 11/01 | invariantes e BMC (semana da rodada paga: leitura leve) | LLM Generated Invariants (Pirzada); LLM Meets BMC (Wu); Overview de Tihanyi |
| 12 a 18/01 | confiabilidade do LLM e exemplos no prompt | Are LLMs Reliable Code Reviewers? (Jin); Few-Shot Examples (Hannan); LLMVul-MFI (Gu) |
| 19 a 25/01 | code smells, qualidade e contaminação | Beyond Strict Rules (Souza); Sycophancy (Fahad); Code Quality SLR (Alomari); Memorizing Bug Benchmarks (Ramos) |
| 26 a 31/01 | agentes e análise de programas, bugs em Python | RepoAudit; Hitchhiker's Guide Parte III; Bug Detection in Python (Vulićević) |

Os 21 S ficam lidos até 31/01. Cada artigo recebe uma linha no registro de achados.

**Estudar por fora** (o que não está no fichamento): em vez de eu inventar referência, ela escolhe os
temas e eu só ajudo a achar e conferir a fonte. Temas que o próprio plano já pede: como o BMC e o SMT
funcionam (os dois artigos clássicos B do fichamento, Biere 1999 e Cordeiro 2009, servem de porta de
entrada), inferência de tipos em Python (3 artigos A/B do fichamento), e como medir variação entre
execuções (faixa de ruído). Sugestão de ritmo: 1 tema por semana, só no sábado.

**Escrita (fevereiro)** — datas da fase 6, abertas por tema:

| Semana | Escrita |
|---|---|
| 01 a 07/02 | método (a partir da seção 3 deste plano) |
| 08 a 14/02 | trabalhos relacionados (a partir dos parágrafos de sexta e do registro de achados; entram os A que faltarem) |
| 15 a 21/02 | resultados e ameaças à validade; **versão para o orientador por volta de 20/02** |
| 22 a 28/02 | ajustes do orientador, cronograma até a defesa, slides; **28/02: tudo pronto** |
| março | ensaio dos slides e qualificação (data: decisão C); abril fica de reserva |

**Registro de achados dos estudos.** Cada leitura deixa uma linha aqui. Quem escreve é Fernanda (a IA
só ajuda a conferir o que ela leu). Coluna "muda no projeto" é onde as ideias viram melhoria; se virar
tarefa, vai também para o calendário acima.

| Data | Artigo (entrada do fichamento) | O que diz, em 1 frase | Ligação com o nosso trabalho | Muda no projeto? |
|---|---|---|---|---|
| | | | | |

### O que cada fase responde

- **Fase 0:** quanto o resultado varia entre execuções iguais?
- **Fase 1:** quanto da perda vem do harness e quanto do código real? Os degraus que preservam mais
  código (0,5 e R) recuperam tanto quanto o A? Quantas funções públicas estão recebendo suposição dos
  chamadores?
- **Fase 2:** com as funções chamadas reais na reexecução, os degraus com stub continuam sem
  confirmação falsa?
- **Fase 3:** aceitar mais programas vira mais bug confirmado? O alarme falso sobe? A configuração
  pela LLM ganha da fixa?
- **Fase 4:** quantos `CONFIRMED` dos scans caem quando se pergunta aos chamadores e à entrada
  pública?
- **Fase 1b:** a pós-condição escrita pela LLM pega o mesmo defeito que o `assert` de Fernanda?
- **Fase 5:** o resultado se mantém em bugs que o pipeline nunca viu?

## 6. Como medir

Conjuntos, braços e regra de decisão seguem o desenho de 24/11 (seções 5.1 a 5.4), com estes ajustes:

- **Braços:** os 5 do desenho, mais `D+B` (sem A) e um com o degrau R. Assim a mesma rodada dá as duas
  leituras: acrescentar um degrau por vez, e tirar um por vez da versão completa (anexo, item 3).
  Proposta; cada braço a mais aumenta a rodada paga em cerca de 1/5.
- **Medidas, na ordem do relatório:**
  1. bugs conhecidos confirmados na função certa;
  2. confirmações na versão corrigida (alarme falso);
  3. `UNVALIDATED` por degrau: se sobe, o stub está solto demais (anexo, item 10);
  4. hipóteses que viraram "seguro" num degrau com stub, com anotação de D ou com aperto: são as que
     podem esconder bug;
  5. hipóteses com veredito do ESBMC e programas aceitos;
  6. custo: tokens, segundos e cobertura do registro. Para a escalabilidade (seção 2.1), relatar
     também por tamanho: segundos e tokens por função e por mil linhas do repositório (proposta do
     assistente; anexo, item 25).
- **Regra de decisão:** um braço é adotado se confirma mais que `base` fora da faixa de ruído e não
  aumenta as confirmações na versão corrigida. Mostrar, bug a bug, quais mudaram de lado.
- **Scans, sem gabarito:** relatar "defeitos aceitos na conferência manual / hipóteses enviadas", e quem
  conferiu (anexo, item 5).

## 7. Se der errado

| Resultado | O que fazer |
|---|---|
| Degraus 0,5, R e A ganham pouco na fase 1 | seguir com D; o funil e os limites do ESBMC entram no texto como achado |
| A reexecução com as funções reais não fica pronta | os degraus com stub não entram na rodada paga |
| Mais aceitação sem mais confirmação | relatar assim; não mudar a regra de `CONFIRMED` |
| Alarme falso sobe com um degrau | o degrau não é adotado, mesmo confirmando mais |
| Configuração pela LLM não ganha da fixa | fica a fixa; o resultado entra no texto |
| Harness do chamador (etapa 2) recusado pelo ESBMC | ficar com a parte sem ESBMC e com a etapa 3 |
| Cota de LLM acaba no meio de uma rodada | retomar pelo checkpoint; não misturar repetições |
| Atraso | cortar na ordem da seção 5 (extras primeiro); nunca a fase 5 nem a faixa de ruído |

## 8. Para o texto da qualificação

- Escrever "regras adaptadas do BMC-Agent para Python", não "usamos o BMC-Agent". O código deles não
  foi copiado. A licença do repositório é "All rights reserved", com condições no estilo BSD (anexo,
  seção do código).
- Fatos do artigo úteis no posicionamento (a decisão de usar é de Fernanda):
  - o artigo é em C e Rust;
  - o critério de bug real na comparação com o FM-Agent é a revisão manual dos autores (§IV-C), e eles
    escrevem que falta gabarito (§IV-F);
  - não há medida de alarme falso em versões corrigidas;
  - a ablação comparou rodadas de lotes diferentes, e cada braço rodou uma vez
    (`rq2/ablation/RESULTS.md`).
- Diferença a declarar: o stub do artigo é restrito por pós-condição; o daqui devolve qualquer valor do
  tipo de retorno. A guarda aqui é a reexecução com as funções reais.
- O orientador é coautor. Detalhes que o PDF não dá podem ir direto a ele.
- Trabalhos correlatos, subseção "Modelos de linguagem e hipóteses de defeitos" (decisão de Fernanda,
  30/11/2026: fica para a quali, não entra no artigo da PGENE601). Leitura: *An Empirical Evaluation of
  Locally Deployed LLMs for Bug Detection in Python Code* (2026, arXiv 2604.23361; nº 10 da lista de
  leituras de 26/11). Motivo de estar na lista: usa o BugsInPy e avalia LLMs locais para achar bugs em
  Python, sem verificação formal. Ainda não lido; ler antes de citar. No `artigo.tex` o título da
  subseção está comentado (linha 155).
- Trabalhos correlatos de LLM com análise estática (decisão de Fernanda, 30/11/2026: ficam para a quali;
  no artigo da PGENE601 a subseção passou a se chamar "LLM com verificação formal"). Citados no slide
  de 16-23/11, só o resumo foi lido: LLift (Li et al., OOPSLA 2024), LLM4PFA (Du et al., arXiv
  2506.10322) e ZeroFalse (Iranmanesh et al., arXiv 2510.02534); metadados em
  `docs/literatura/referencias_candidatas_2026-11-23.bib`. Lidos e do mesmo tipo, sobre code smells: nº 8
  (Beyond Strict Rules) e nº 34 (GPT-4 vs DeepSeek). Ficaram de fora por decisão dela: IRIS ("não faz
  sentido"), Ullah et al. e ESBMC-AI (o self-healing de lá é outra coisa: repara o programa, não o
  programa de teste).
- Documentação do projeto como especificação (ideia de Fernanda, 30/11/2026, a partir do SpecVerify,
  `wang2025specverify`, RE 2025: LLM traduz requisitos escritos em asserções que o ESBMC verifica).
  Hoje a varredura já passa trechos do README e de `doc/`/`docs/` ao agente que monta o programa de
  teste, só como contexto ("não presumir que exemplos são invariantes"; `verify/doc_context.py`,
  `verify/agent_arm.py:384`): nos scans de CPS de 17-18/11, 97 de 172 resultados receberam trechos
  (`artifacts/cps/*/scan_report.json`, campo `documentation`). O que ficaria para a quali: usar a
  documentação para escrever a propriedade esperada (oráculo de valor), o que atacaria defeitos de
  resultado errado, e medir se isso ajuda. O artigo da PGENE601 não descreve esse uso da documentação.

## 9. Decisões de Fernanda, da mais urgente para a menos

0. **Os 176 bugs de resultado errado do V2 na fase 3: todos ou uma amostra?** Muda o custo da rodada
   paga. A estimativa vem antes.
1. **Critério de "função pública" em Python.** Trava as regras 2 e 3 da seção 3.3 e a fase 1. Proposta:
   nome sem `_`, ou o `__all__` quando o módulo tiver um.
2. **Trocar a fase 4 de 24/11 (prompts e smells) pela validação do contraexemplo** (seção 1).
3. **Regra "degrau com stub só vale com a reexecução real"** (seção 3.1).
4. **Quais degraus entram na fase 1** (0,5, R, A, B) e a ordem entre 0,5 e R.
5. **Regra "a LLM só marca, não apaga"** (seção 3.3, regra 1).
6. **Braços da fase 3**, incluindo `D+B`, o degrau R e a configuração pela LLM.
7. **Self-healing** (anexo, item 17): vira último recurso, ou sai, se os degraus fixos resolverem os
   mesmos casos.
8. **As 20 recusas dos 47** (anexo, item 18): conferir os grupos.
9. **Como o texto da quali chama a garantia do método** frente às três qualidades da seção 2.1
   (anexo, item 25): se "soundness" entra como medida (bugs que passaram) ou como propriedade.
11. **Conferência na AST que rejeita hipóteses existentes** (anexo, item 28): entra no núcleo da fase 1 ou
   nos extras. A causa ainda não foi achada.
12. **Explicação dos 5 `struct.error` no artigo** (anexo, item 29): reescrever com a causa real (3 sem replay,
   2 com `IndexError`) e decidir se a regra do nome entra nas ameaças.
10. De 24/11, ainda abertas: aprovar o desenho; branch nova ou atual antes da fase 2; link do trabalho
   de HumanEval/MBPP; data da qualificação.

## 10. Depois (não entra agora)

- Prompts de detecção e code smells (a fase 4 de 24/11), se a decisão 2 for aceita.
- Ajuste do contraexemplo falso (§III-E; anexo, item 14).
- Ler os chamadores com ferramentas só de leitura, quando `caller_facts.py` não bastar (anexo, item 15).
- Casos de tempo esgotado e limite de laço (45 das 234 hipóteses Amazon), com a ideia de trocar a
  dependência mais pesada por stub (anexo, item 16).
- Controle em HumanEval/MBPP, depois que o link chegar.
- **Ideia de Fernanda, 08/12/2026, em aberto (ainda sem decisão):** verificar também código gerado por LLM
  e tornar o método "bem genérico", talvez com um benchmark. Ela perguntou se o repositório pode continuar
  nessa direção (resposta do assistente: o pipeline recebe qualquer função Python, então sim). Falta ela
  dizer se o benchmark é só uma forma de medir o pipeline (HumanEval, MBPP, QuixBugs, HumanEvalFix, esse
  último de memória do assistente e ainda não conferido) ou uma contribuição da dissertação (montar um
  conjunto nosso, a partir de `dataset/bugs_reais` e `dataset/sv_quixbugs_amostra`). Pontos levantados
  pelo assistente, a conferir: bugs de código gerado tendem a ser de resultado errado (depende do oráculo
  de valor, seção 3.4); a LLM pode ter visto o HumanEval no treino; o prazo de 31/01 já está cheio com o
  núcleo; "genérico" só vale com número em mais de uma origem de código.
- Issues no ESBMC para as construções sem reescrita que preserve o comportamento (regra de Fernanda, 01/12: só se não houver contorno; hoje, só o reprodutor 83).
- Ideias vistas em 01/12 no repositório `elementalsouls/Claude-BugHunter` (conjunto de skills para caça a falhas de segurança em aplicações web; só li o README, o `triage-validation` e o README do `eval/`; nada instalado): a comparação com e sem as skills pelo `claude -p` (`eval/run_eval.py`) e um conjunto de casos de alarme falso (`eval/fp_cases.json`, só vi o nome do arquivo) lembram a faixa de ruído e a versão corrigida deste plano; o "7-Question Gate" lembra a validação da seção 3.2. O conteúdo é sobre segurança ofensiva de web, não de verificação formal, então só a ideia de método serve. Decisão de Fernanda.

## Anexo: detalhe de cada ideia (itens 1 a 25)

Este anexo veio do plano de 24/11, que foi juntado a este arquivo em 28/11/2026 para ficar um plano só.
As fases, pendências e regras originais de 24/11 foram substituídas pelas seções 1 a 10 acima; a versão
original está no histórico do git (commit f61fbb7).

### Ajustes a partir do Agentic Model Checking (acrescentado em 28/11/2026)

Estado: **todos os itens são proposta do assistente, aguardando decisão de Fernanda**. Nada foi
implementado.

Fonte: Sun, Liu, Alqasimi, Cordeiro, Kroening e Xue, *Agentic Model Checking*, arXiv:2605.21434,
versão 2 (25/11/2026). O Claude Code leu o PDF inteiro. Fernanda ainda não leu. (Correção de 08/12/2026:
Fernanda leu o artigo; ela confirmou nessa data.) Os números e as
seções abaixo vêm do PDF. O que "já existe" foi conferido no código do pipeline em 28/11.

O artigo em uma frase: agentes LLM propõem contratos (pré e pós-condições), configurações e
reescritas. O verificador limitado (CBMC, ESBMC ou Kani) e checagens fixas, sem LLM, decidem o que
fica. É em C e Rust, não em Python.

#### O que o artigo confirma sem mudar o plano

| O que o artigo faz | Onde | Como já está aqui |
|---|---|---|
| Separa os resultados em "limpo", "contraexemplo" e "inconclusivo". Sucesso com zero condições checadas conta como inconclusivo | §III-C1 | `NOT_CONFIRMED_VACUOUS`, `no_vcc_generated` e `BOUND_INCONCLUSIVE` (`src/research_pipeline/verify/outcome.py`, `levels.py`) |
| Um contraexemplo não vira bug direto: antes, é reexecutado com as funções chamadas reais e de dentro do programa | §III-D, etapas 1 e 3 | `CONFIRMED` exige a exceção na reexecução da função real inteira no CPython |
| Relata o funil por etapa: 546 de 600 harnesses compilam, 3.670 contraexemplos agrupados em 785, 21 de 43 candidatos confirmados | §IV-C-c | o funil por etapa já é a medida 2 de "Aonde se quer chegar" |
| Mostra, caso a caso, que o método não perde o que o verificador sozinho já resolvia (os 10 alvos do CBMC sozinho estão nos 18) | §IV-B-d | o desenho (seção 5.4) já manda mostrar, bug a bug, quais mudaram de lado |
| Contraexemplos repetidos são agrupados antes da validação | §III-C2 | `src/research_pipeline/scan/dedupe.py` agrupa funções e expressões iguais |
| Registra tokens e custo, e diz quantas chamadas ficaram sem registro (42,8% registradas; o resto foi estimado) | §IV-C-d | `src/research_pipeline/llm/usage_summary.py` já conta à parte as chamadas sem token ou custo. Falta só escrever essa contagem no relatório de cada rodada (item 6) |

Diferença a declarar no texto: o stub do artigo é restrito por uma pós-condição. O stub da opção A
daqui devolve um valor qualquer do tipo de retorno. Os autores apontam o próprio risco (o stub
devolver o que a função real não devolve, §IV-F). Aqui, a guarda contra isso é a reexecução no CPython.

#### O que mudaria no plano

**1. Nível intermediário entre o 0 e o A (fase 1, sem LLM).**
- Artigo (§III-B2): uma regra fixa copia o corpo real só das funções chamadas pequenas, do mesmo
  arquivo e sem laço, alocação, recursão ou chamada por ponteiro de função. As outras viram stub.
  O artigo não diz o que conta como "pequena".
- Aqui hoje: o nível 0 copia tudo o que a função alvo alcança no mesmo arquivo
  (`src/research_pipeline/verify/context.py`, `context_module`). O que vem de outro módulo já vira
  stub. Basta uma linha não suportada numa dependência para o ESBMC recusar o programa: são 27 das
  117 rejeições, pela medição de 24/11.
- Proposta: um nível "0,5". Ele copia só as funções chamadas do mesmo arquivo sem laço, sem
  recursão e sem chamar função recebida como argumento, e troca as outras por stub. Medir junto
  com A e B nas 117 rejeições.
- A decidir: o limite de tamanho, e se o 0,5 entra como degrau da escada ou só como comparação.

**2. Guarda das anotações da opção D (fase 2, sem LLM a mais).**
- Artigo (§III-E, Definição 1): uma pré-condição proposta pela LLM só é aceita se nenhum chamador
  observado a violar ("justified") e se ainda existir alguma entrada que a satisfaça
  ("satisfiable"). A razão: uma restrição a mais pode esconder um bug real.
- Aqui hoje: `src/research_pipeline/verify/caller_facts.py` já faz duas coisas para as entradas da
  função. `usage_problems` rejeita o tipo que o próprio uso contradiz: método chamado, índice,
  iteração. `guard_assumptions` recusa a suposição que nenhum valor satisfaz.
- Proposta: aplicar as mesmas duas checagens às anotações que a LLM propõe na opção D, antes de
  chamar o ESBMC. A opção D anota variáveis locais, e a checagem hoje só cobre entradas. Para
  estender, é preciso ver se o uso de uma variável local dá a mesma informação.
- Limite: a anotação não muda a execução no CPython. Então ela não cria `CONFIRMED` falso, mas um
  tipo errado pode fazer o ESBMC dizer "seguro" e perder um bug. Por isso vale contar à parte as
  hipóteses que a opção D levou a "seguro".

**3. Forma da comparação entre braços (fase 3, decisão de Fernanda).**
- Artigo (§IV-C-e, Tabela VII): parte da versão completa e tira um componente por vez.
- Aqui hoje: os 5 braços do desenho (seção 5.1) vão acrescentando degraus: `base`, `base+A`,
  `base+A+D`, `base+A+B`, `base+A+D+B`.
- Fato conferido: tirar um por vez da versão completa daria `base`, `A+D+B`, `A+D`, `A+B` e `D+B`.
  Quatro deles já estão no desenho. Falta só `D+B` (sem A). Com 6 braços, as duas leituras saem da
  mesma rodada paga, que fica cerca de 1/5 maior.
- Cuidado ao citar: o conjunto de referência do artigo são os achados da própria versão completa,
  o que favorece a versão completa. Aqui a referência são os bugs rotulados.

**4. Bug ativo e bug latente nos scans (vai para "Depois", porque é frente nova).**
- Artigo (§I e §II-c): o verificador precisa separar o que os chamadores do próprio repositório
  alcançam do que só uma chamada de fora, pela API pública, alcança. Senão, relata demais ou de
  menos.
- Casos daqui que se encaixam: o mantenedor do pymodbus respondeu que `Log` não faz parte da API
  pública (`docs/experimentos/scans/scan_pymodbus_codex_2026-11-10.md`). Os 2 `CONFIRMED` do PyAthena
  dependiam de chaves que o S3 sempre devolve (`docs/experimentos/scans/registro_scan_amazon_2026-11-22.md`).
- Aqui hoje: o scan grava quantos chamadores a função tem no repositório (`callers` em
  `src/research_pipeline/scan/pipeline.py`). Não grava se a função é pública.
- Proposta: no relatório do scan, uma coluna com quatro valores: "alcançado por chamador do
  repositório", "só pela API pública", "interno e sem chamador" e "depende da resposta de serviço
  externo". As duas primeiras partes saem do grafo de chamadas e do nome (com ou sem `_`, presença
  em `__all__`), sem LLM. Saber se o chamador passa de fato o valor que quebra é a etapa 2 do artigo,
  e isso é mais caro.

**5. Confirmados sobre candidatos nos scans (vai para "Depois", junto com o item 4).**
- Artigo (Tabela V): sem gabarito, relata quantos candidatos sobreviveram à revisão manual: 21 de
  43 (49%), contra 20 de 120 (17%) do FM-Agent.
- Aqui hoje: o registro dos scans conta os vereditos, mas um `CONFIRMED` pode não ser defeito do
  projeto (os 2 do PyAthena).
- Proposta: em cada scan, relatar "defeitos aceitos na revisão manual / hipóteses enviadas" e
  dizer quem revisou.

**6. Cobertura do registro de custo (regra para todas as fases).**
- Proposta: cada rodada paga relata quantas chamadas têm tokens e custo conhecidos, e não só o total.
  O código já conta essas chamadas (ver tabela acima).

#### O que o código do artigo acrescenta (conferido em 28/11/2026)

Repositório: `https://github.com/agentic-prover/aprover/tree/paper-artifacts`. Licença: a API do
GitHub diz Apache-2.0, mas o arquivo `LICENSE` da branch é outro texto: "(C) 2026, Youcheng Sun.
All rights reserved", com quatro condições no estilo BSD. A cópia de código é permitida se o aviso
de direitos for mantido. Há também uma cláusula de agradecimento ("This product includes software
developed by Youcheng Sun") e a proibição de usar o nome do autor para endossar o trabalho derivado.
Correção de 28/11: a primeira versão desta seção dizia Apache-2.0. Proposta do assistente:
reescrever as ideias, sem copiar código. Se algum trecho for copiado, manter o aviso de direitos.
O Claude Code baixou uma cópia para uma pasta temporária e leu os módulos ligados aos itens acima.
Ninguém rodou o código. O pacote é feito para C e CBMC, então não há código para usar direto em
Python: o que serve são as regras e os cuidados. Um limite: o código publicado é o "current public
code" (`bmcagent/VERSION_MANIFEST.tsv`). Para o RQ2, a revisão usada foi a `f2f31711e`, então o
código lido pode diferir do que gerou as tabelas.

**7. A regra fixa de cópia tem números (completa o item 1).**
- Código (`bmc_agent/harness_generator.py`, `_should_inline_callee`), nível 1: a função chamada é
  `static` e definida no mesmo arquivo, tem até 30 linhas sem contar linhas vazias e comentários, e
  não tem laço, alocação, recursão direta nem chamada por ponteiro de função. Nível 2: funções que
  calculam tamanho (retorno `size_t`), até 200 linhas e com no máximo um laço. Funções com número
  variável de argumentos nunca são copiadas: segundo o comentário do código, copiar o corpo gerava um
  erro de conversão que derrubava a verificação inteira da função que as chamava. É o mesmo efeito
  das 27 rejeições daqui.
- Há também um conselheiro com LLM que pode promover um stub a cópia (`bmc_agent/inlining_advisor.py`),
  desligado por padrão.
- Proposta para o nível 0,5: até 30 linhas, mesmo arquivo, sem laço, sem recursão, sem `*args` ou
  `**kwargs`, e sem chamar função recebida como argumento. O limite de 30 é o do código deles, não
  foi medido aqui.

**8. Função pública não recebe suposição tirada dos chamadores (fase 1, sem LLM).**
- Código (`bmc_agent/boundary_detector.py`): a função declarada num cabeçalho público recebe
  especificação vazia, sem nada tirado dos chamadores. O motivo, dito no próprio arquivo: os
  chamadores de dentro do repositório passam entradas bem formadas. Uma especificação tirada deles
  exclui justamente as entradas ruins que vêm de fora, e o bug some.
- Aqui hoje (conferido em `src/research_pipeline/verify/caller_facts.py` e `verify/outcome.py`):
  - `guard_assumptions` transforma em suposição do harness toda guarda que aparece em todas as
    chamadas do repositório. Não olha se a função é pública.
  - `HANDLED_BY_CALLER` tira o `CONFIRMED` quando todas as chamadas do repositório tratam a exceção.
    Também não olha se a função é pública.
- Risco: numa função pública, quem chama de fora não tem a guarda nem trata a exceção. Isso não cria
  `CONFIRMED` falso, mas pode esconder um bug real: um bug que deveria ser confirmado fica como
  "seguro" ou como `HANDLED_BY_CALLER`.
- Proposta de medição, sem LLM: as suposições já ficam gravadas (`caller_assumptions`, em
  `verify/loop.py`). Contar quantas hipóteses em função pública receberam suposição ou
  `HANDLED_BY_CALLER`. Depois, rodar de novo só essas sem as suposições, com o
  `scripts/v2_replay_specs.py`, que já reaproveita as especificações sem chamar a LLM.
- A decidir: o que conta como público em Python (sem `_` no nome, presença em `__all__`, ou
  documentação). Sem isso não dá para medir.

**9. Julgamento da LLM só rebaixa uma hipótese, não apaga (regra a decidir).**
- Código (`bmc_agent/soundness_policy.py`): só duas coisas podem tirar um achado do relatório: uma
  checagem formal ou fixa, ou um reprodutor que compila e reproduz a falha exata. Qualquer veredito
  de LLM só baixa a confiança. O motivo, dito no arquivo: um "pode tirar" errado esconde um bug real,
  e um "fica" errado só acrescenta ruído.
- Aqui hoje: a segunda passada de LLM (`src/research_pipeline/hypothesis_review.py`) dá nota de 0 a
  10 e descarta abaixo do corte. Ela vem desligada por padrão (`--review-threshold` sem valor) e
  grava as descartadas no relatório (`review_dropped`). O pré-filtro (`scan/prefilter.py`) não usa
  LLM, mas é uma heurística. O arquivo deles diz que determinístico não quer dizer seguro.
- Proposta: acrescentar às "Regras que valem em todas as fases" que, nas rodadas medidas, nenhum
  julgamento de LLM tira uma hipótese da contagem. Se a revisão for usada, ela só marca a hipótese.

**10. `UNVALIDATED` como sinal de harness frouxo (fases 1 e 3).**
- Código (`bmc_agent/oracle_disagreement.py`): quando o verificador acha a falha e a reexecução real
  não a reproduz, eles tratam isso como sinal de que o harness deixa passar estados que o programa
  real não alcança.
- Aqui hoje: esse caso já tem nome. Em `verify/outcome.py`, violação no ESBMC sem reprodução no
  CPython, ou com outra exceção, vira `UNVALIDATED`.
- Proposta: em cada braço, relatar `UNVALIDATED` por nível. Se A ou o nível 0,5 aumentarem
  `UNVALIDATED`, os stubs estão soltos demais, mesmo que `CONFIRMED` não mude.

**11. Cuidado ao citar a ablação (completa o item 3).**
- O `rq2/ablation/RESULTS.md` do repositório diz que a versão completa não foi rodada no mesmo lote
  que os três braços sem componente. Os braços rodaram em 23/11 pelo OpenRouter. A versão completa
  veio de uma rodada anterior, direto pela Anthropic, e o próprio arquivo diz que só serve como
  referência externa. Cada braço rodou uma vez.
- O `coverage.tsv` mostra que só 5 a 7 das 47 funções terminaram todas as checagens do CBMC em cada
  braço.
- Para o plano daqui: isso reforça duas regras que já estão no desenho. Todos os braços rodam no
  mesmo lote, com o mesmo modelo e o mesmo caminho de API. E o ruído entre duas repetições (r1 e r2)
  é a régua.

**Já existe aqui e não precisa mudar.**
- Reverificar harnesses salvos com outra versão do ESBMC, sem chamar a LLM: eles usam
  `scripts/replay_esbmc.py`, e aqui existe o `scripts/v2_replay_specs.py`.
- ESBMC que diz "sucesso" sem nenhuma condição gerada conta como inconclusivo, nos dois projetos
  (`bmcagent/docs/ESBMC.md` e `no_vcc_generated` aqui).
- Custo por braço: o `rq2/ablation/validity.tsv` deles traz chamadas, custo e tempo por módulo, e
  serve de modelo para a tabela do item 6.

#### O que passa para Python e o que não passa

O código do BMC-Agent não roda neste pipeline: ele monta harness em C e lê a saída do CBMC. O que
passa são as regras. Decisão de Fernanda em 28/11: aproveitar o máximo dessas ideias no pipeline.
Quais, e em que ordem, ainda está por decidir.

| Ideia do BMC-Agent | Onde está lá | Em Python, aqui |
|---|---|---|
| Copiar só as funções chamadas simples e trocar o resto por stub | `harness_generator.py`, `_should_inline_callee` | passa: até 30 linhas, mesmo arquivo, sem laço, sem recursão; `*args` e `**kwargs` no lugar das funções C com número variável de argumentos (item 7) |
| Função pública não recebe suposição tirada dos chamadores | `boundary_detector.py` | passa, mas "pública" precisa de outro critério: em C é o cabeçalho; em Python, nome sem `_`, `__all__` ou documentação (item 8) |
| Julgamento de LLM só rebaixa, não apaga | `soundness_policy.py` | passa sem mudança: é regra de método (item 9) |
| Verificador e reexecução discordando é sinal de harness frouxo | `oracle_disagreement.py` | passa: aqui já se chama `UNVALIDATED` (item 10) |
| Todos os braços no mesmo lote, repetidos, mesmo caminho de API | `rq2/ablation/RESULTS.md`, como lição do que faltou lá | passa sem mudança (item 11) |
| Rebaixar o veredito de "seguro" sem condição checada para inconclusivo | `docs/ESBMC.md` | já existe aqui |
| Reverificar harness salvo com outro ESBMC, sem LLM | `scripts/replay_esbmc.py` | já existe aqui (`scripts/v2_replay_specs.py`) |
| A falha precisa estar na função testada e ser da mesma classe da propriedade | `post_validator.py` | já existe aqui, e mais estrito: mesma exceção, na linha da hipótese, na função real |
| Separar valor que vem do argumento de valor lido de fora (memória, global, dispositivo) | `reachability_grounding.py` | parecido com o que já existe aqui: `external_origin.py` e `DEPENDS_ON_LIBRARY` (valor vindo de stub de biblioteca) |
| Contratos de memória e ponteiro (`valid_range(p, 0, 4)`), pares de ponteiros | `spec.py`, `universal_contracts.py` | não passa: Python não tem ponteiro, e o erro típico é de tipo ou de exceção. O paralelo mais próximo são as anotações de tipo da opção D |

Um fato para quando se discutir as lições automáticas (`verify/lessons.py`): no BMC-Agent, as
restrições aprendidas a partir da recusa da LLM (`feedback_loop.py`) ganharam uma versão que tira
as restrições do próprio código, com origem registrada (`global_invariants.py`). O comentário do
arquivo diz que deixar a LLM como autoridade de uma restrição válida para o projeto inteiro era "a
poor fit". Isso é só registro; a decisão de 05/11 sobre as lições é de Fernanda.

No texto, escrever "regras adaptadas do BMC-Agent para Python", não "usamos o BMC-Agent".

#### Seção III do artigo, parte por parte (discussão de 28/11/2026)

Fernanda está lendo a seção III e perguntando, parte por parte, o que dá para usar. A coluna "aqui"
foi conferida no código em 28/11. A coluna "proposta" é do assistente.

| Parte | Ideia | Aqui | Proposta |
|---|---|---|---|
| A | 5 etapas; a LLM sugere e o solver confirma | mesmo princípio: a LLM levanta a hipótese, o ESBMC procura a falha, o CPython reproduz | nenhuma mudança |
| B1 | contrato a partir do corpo e dos chamadores; os chamadores têm prioridade | já existe em dois lugares: variante A12 do scan e `caller_facts.py` | item 12 |
| B2 | o agente escolhe o que checar, quanto tempo, e se copia ou troca por stub | tempo e limite de laço já são ajustados por regra fixa, sem LLM | item 13 |
| C | o solver roda e acha contraexemplos | igual | nenhuma mudança |
| D | cada contraexemplo é testado antes de virar bug | igual, e mais estrito (mesma exceção, na linha, na função real) | item 10 (`UNVALIDATED` por nível) |
| E | se o contraexemplo era falso, o contrato é ajustado e roda de novo | em parte: `UNVALIDATED` já manda a hipótese para outro harness | item 14 |
| F | truques para escala | já existe: uma hipótese por vez, agrupamento de repetidas (`scan/dedupe.py`), reaproveitamento sem LLM (`llm/detection_cache.py`, `scripts/v2_replay_specs.py`) | nenhuma mudança |

**12. B1 no modo scan: chamadores não apagam achado de função pública.**
- Aqui hoje: o scan usa as variantes A1, A2 e A12 por padrão (`DEFAULT_VARIANTS`, em
  `src/research_pipeline/scan/pipeline.py`). A A12 mostra os chamadores à LLM e diz para não relatar
  quando todos bloqueiam o valor que quebra (`prompts/v2_variants/A12_chamadores.txt`).
- Medido: na Fase 26, a A12 deu 22 de 48, dentro do ruído de 22 a 26 (`docs/experimentos/README.md`).
  Nos scans da Amazon ela estava ligada e os alarmes falsos continuaram.
- Diferenças em relação ao BMC-Agent:
  1. Lá a prioridade aos chamadores só vale para função interna, e função pública recebe contrato
     vazio (`boundary_detector.py`). Aqui a A12 suprime também em função pública.
  2. Lá a discordância entre corpo e chamadores fica registrada. Aqui a LLM deixa de relatar e o
     achado some sem rastro, o que vai contra o item 9.
- Proposta:
  - Função pública: mostrar os chamadores, mas não suprimir. Quando eles protegem, marcar o achado
    como "latente: os chamadores protegem, mas a API pública não".
  - Função interna: manter a regra, mas pedir à LLM que liste à parte o que deixou de relatar por
    causa dos chamadores.
- Depende de: o critério de "público" (item 8). Proposta do assistente: nome sem `_`, ou o `__all__`
  quando o módulo tiver um. Falta Fernanda decidir.
- Como medir: mesmas funções do scan, com a A12 de hoje e com a A12 ajustada. Contar os achados
  marcados como latentes e conferir alguns na mão.

**13. B2: o que checar e quanto tempo dar.**
- O que passa:
  - Copiar o corpo ou trocar por stub: é o nível 0,5 (item 7), por regra fixa. O conselheiro com
    LLM deles (`inlining_advisor.py`, desligado por padrão) fica para depois, se a regra fixa não
    bastar.
  - Tempo e limite de laço: aqui já há regra fixa (`verify/esbmc_run.py`). Quando a leitura diz só
    "limite de laço curto", roda de novo com limite maior. Quando dá tempo esgotado, tenta outros
    solvers.
- O que não passa: escolher as checagens. Em C elas são estouro de inteiro, ponteiro e conversão.
  Aqui a propriedade é a exceção da hipótese, e inteiro de Python não estoura.
- Número do artigo: sem o agente de configuração, os candidatos caem de 26 para 6 e os confirmados
  de 11 para 2 (Tabela VII). Ver o cuidado do item 11 antes de citar.
- Proposta: não pôr LLM na configuração agora. Medir antes a regra fixa do item 7.

**14. E: ajustar a especificação quando o contraexemplo não se reproduz.**
- Aqui hoje: `UNVALIDATED` (o ESBMC achou a falha, o CPython não reproduziu) já é classificado como
  limite do harness, e a hipótese vai para outro harness (`verify/routing.py`, `limit_class`). Não
  existe o passo deles de apertar a especificação e rodar de novo.
- O que seria: a LLM propõe apertar o tipo ou a suposição de uma entrada. A proposta só entra se
  os chamadores a sustentarem (`caller_facts.py`) e nunca em função pública (item 8). Depois, o
  ESBMC roda de novo.
- Risco: apertar a especificação não cria `CONFIRMED` falso, porque o CPython continua sendo a
  guarda. Mas pode transformar um bug real em "seguro". Seria preciso contar à parte as hipóteses
  que viraram "seguro" depois de um aperto.
- Proposta: fica para depois dos itens 7, 8 e 12, porque depende do critério de função pública e
  custa chamadas de LLM.

**15. Orquestração e uso da LLM (Fernanda achou a orquestração interessante, 28/11).**
- Qual LLM eles usam: Claude. O artigo diz Claude Sonnet 4.5/4.6 (§IV-A). No código, o modelo
  padrão é `claude-sonnet-4-6` (`bmc_agent/config.py`). Há três caminhos:
  - a API da Anthropic, direto ou pelo OpenRouter;
  - uma API no formato da OpenAI;
  - o Claude Code em modo não interativo (`claude -p`), com a assinatura local, sem chave de API.
  A ablação rodou pelo OpenRouter, e a versão completa direto pela Anthropic (item 11).
- Aqui: o mesmo tipo de caminho já existe. `verify/llm_client.py` fala com OpenAI, Gemini, Ollama,
  Codex CLI e Claude CLI. Os scans de 22/11 usaram `claude_cli` com Sonnet. Não é preciso trocar
  de LLM para usar as ideias.
- Como eles organizam o uso da LLM:
  1. **Um agente por tarefa** (`agents/base.py`): especificação, configuração, reprodutor, realismo,
     ajuste. Cada um tem o próprio prompt e o próprio formato de resposta.
  2. **Modelo escolhido por papel** (`agent_registry.py`): cada papel pode usar um modelo diferente,
     definido por variável de ambiente. Aqui o pipeline já separa alguns papéis por opção
     (`--synth-model`, `--agent-model`). Não conferi se todos os papéis podem ter modelo próprio.
  3. **A LLM pode ler o código quando precisa.** Em modo agêntico, o `claude -p` recebe só
     ferramentas de leitura (`Read,Grep,Glob`). O agente que confere se uma restrição vale em todos
     os chamadores usa isso para ler os chamadores de verdade. Aqui o backend `claude_cli` nega todas
     as ferramentas de propósito, porque o prompt já leva o contexto (`llm/backends/claude_cli.py`).
     Só o braço de agente (`verify/agent_arm.py`) usa ferramentas.
  4. **Um planejador escolhe a estratégia antes** (`agents/plan_agent.py`). As opções são copiar
     tudo a partir da entrada, copiar só o caminho até a propriedade, verificar função por função
     com contratos, ou o programa inteiro. Primeiro decide uma sonda fixa, sem LLM. A LLM pode
     ajustar, e em caso de falha volta à regra segura. O plano traz uma escada de alternativas para
     quando a estratégia trava.
- Paralelo aqui: a escada de níveis do desenho (0, 0,5, A, D, B) já é uma escada de alternativas.
  A diferença é que aqui toda hipótese começa no nível 0 e desce. Lá, uma sonda escolhe por onde
  começar.
- Proposta do assistente, em ordem de custo:
  1. **Sonda fixa (sem LLM):** se o fecho de dependências tem uma construção que o ESBMC recusa, já
     começar no nível 0,5 ou no A. Isso poupa rodadas do ESBMC e não muda o resultado, se a escada
     continuar a mesma. Medir com o `scripts/v2_replay_specs.py`.
  2. **Ler os chamadores com ferramentas só de leitura**, para a guarda dos itens 8 e 14, quando o
     `caller_facts.py` não bastar. Custa chamadas e só faz sentido depois desses itens.
  3. **Modelo por papel**: conferir o que o pipeline já permite antes de mexer.

**16. Nova tentativa trocando só a dependência que quebrou (§III-C1; fase 1, sem LLM).**
- Artigo: quando o verificador devolve erro em vez de veredito, por limite de recurso ou falha de
  codificação, o BMC-Agent tenta de novo com outra configuração. A nova tentativa pode trocar por
  stub uma função chamada que antes era copiada.
- Código deles: uma regra fixa classifica o erro do CBMC (`cbmc_error_classifier.py`) e escolhe a
  ação (`auto_retry_registry.py`, sem LLM), com no máximo 2 tentativas por função.
  - Erro de conversão localizado numa função (`STUB_FUNCTION`): só aquela função vira stub.
  - Tempo esgotado (`STUB_CALLEE`): vira stub a função chamada com o maior corpo. Se não houver,
    o tempo dobra, até 600 s.
- Aqui hoje:
  - Com funções de biblioteca isso já é feito. O `verify/oracle.py` pergunta ao ESBMC
    (`--goto-functions-only`) quais membros ele recusa, troca só esses por stub e converte de novo.
  - Tempo e limite de laço já têm nova tentativa (`verify/esbmc_run.py`).
  - Funções do próprio repositório não recebem esse tratamento: uma dependência copiada que o
    ESBMC recusa derruba o programa inteiro. São 27 das 117 rejeições, pela medição de 24/11.
- Proposta: um degrau novo na escada, antes do A. Localiza a dependência de onde vem o erro, troca
  só ela por stub e converte de novo, no máximo 2 vezes. A peça que localiza a origem é a Tarefa 1
  de `docs/desenho/planos/2026-11-24-niveis-de-verificacao-fase1.md` (ainda não implementada).
- Diferença para o A: o A troca todas as dependências. Este degrau troca só a que quebrou e mantém
  mais código real.
- Mesmas regras de sempre: `CONFIRMED` continua exigindo a reexecução no CPython, cada resultado
  grava o degrau, e `UNVALIDATED` é contado por degrau (item 10).
- Para depois: aplicar a mesma ideia ao tempo esgotado (trocar a dependência mais pesada) nos 28
  casos de tempo dos scans da Amazon, que estão em "Depois".

### Melhorias vistas na escrita do artigo PGENE601 (acrescentado em 28/11/2026)

Saíram da conversa de 28/11, ao montar a Discussão do artigo e responder aos comentários do orientador
(27/11). Os números foram contados pelo assistente nos relatórios da rodada `congelado-2026-11-16-r1`.
As propostas são do assistente; a decisão de quais entram é de Fernanda.

**17. Self-healing: medir se vale o custo.**
- Fernanda (28/11): "foi experimento, mas não teve tanto benefício".
- Medido na rodada de referência: 66 hipóteses passaram pelo self-healing; 52 continuaram sem veredito,
  14 chegaram a um veredito e 3 foram confirmadas. Dos 8 defeitos confirmados, só `pymodbus_2921`
  dependeu dele (4 rodadas).
- Proposta: medir o custo em tokens do self-healing na mesma rodada (campo `healing` e telemetria) e
  comparar com os degraus sem LLM dos itens 7 e 16. Se o degrau fixo resolver os mesmos casos, o
  self-healing passa a ser o último recurso, ou sai.

**18. As 20 recusas dos 47, por grupo.**
- Leitura do assistente das mensagens em `RELATORIO_BUGS.md` (Fernanda confere os grupos):
  - tipo não resolvido (9): o JSON de tipos cobre parâmetros e atributos, mas não variáveis de laço
    nem retornos de outras funções. Exemplo: `cps_cantools_595`, onde `l_2` vem de
    `_get_arxml_children` e o ESBMC pede anotação;
  - construção de Python não suportada (7): `except` com tipo pontuado, `async`, desempacotar tupla
    em atributo, classe definida duas vezes, `__init__` sem chamar a base, entre outras;
  - biblioteca externa (2): `array.array`;
  - falha interna do ESBMC (2): `symbolic_type_excp`, nos dois MAVProxy.
- Fernanda (28/11): "era para o pipeline ter ajustado para o ESBMC aceitar".
- Propostas:
  - tipo não resolvido: deixar o JSON anotar também o retorno das funções auxiliares e as variáveis de
    laço; ou inferir esses tipos sem LLM, a partir do stub da função chamada;
  - construções não suportadas: reescrita fixa no harness quando preserva o comportamento (como já
    foi feito para `bytearray`); quando não houver, issue no ESBMC (já em "Depois");
  - falha interna: conferir se as duas já têm issue aberta.

**19. Revisor de contrato num conjunto separado (comentário do orientador, 27/11).**
- Problema: a versão 2 foi ajustada nos mesmos 8 confirmados que a avaliam, e os 3 falsos positivos
  vinham dos scans da Amazon, que não entram no artigo.
- Proposta: montar um conjunto com os `CONFIRMED` dos scans de CPS, marcando à mão, **antes** de
  rodar o revisor, quais são defeitos reais e quais são falsos positivos (pela conferência manual já
  feita para as issues). Rodar o revisor uma vez, sem ajustar nada, e contar acertos nos dois grupos.

**20. Variação entre execuções como régua (comentário do orientador, 27/11).**
- Em andamento: repetições r2 e r3 da rodada de referência (`docs/experimentos/README.md`, seção de
  28/11).
- Proposta: usar a diferença entre r1, r2 e r3 como faixa de ruído. Uma melhoria só conta como ganho
  se ficar fora dessa faixa. Repetir a medição de ruído quando o modelo ou o ESBMC mudarem.

**21. Registrar a origem de cada achado no momento do relato.**
- Problema: para o artigo, a origem das issues (ESBMC, CPython, leitura da LLM com conferência manual,
  busca manual) foi reconstruída depois, e duas issues (gluonts, statsforecast) estavam contadas como
  vindas do scan, mas vieram da busca manual de agosto.
- Proposta: ao abrir uma issue, gravar num registro único o veredito do pipeline, a pasta do scan e o
  que foi feito à mão. Assim a pergunta "o que veio da ferramenta e o que veio de você" se responde
  sem reconstrução.

**22. Validação do contraexemplo fora do harness (ligado à §III-D do Agentic Model Checking).**
- Observação: as etapas automáticas (reexecução no CPython e `HANDLED_BY_CALLER`) olham pouco o
  contexto real; quem olha de fato é a revisão de contrato (LLM) e a conferência manual de Fernanda.
- Proposta: medir nos scans quantos `CONFIRMED` foram descartados na conferência manual. Esse número é
  a taxa de alarme falso das etapas automáticas, e mostra o quanto os itens 12 e 14 podem ajudar.
- As três etapas da §III-D (trecho trazido por Fernanda em 28/11), comparadas pelo assistente com o
  Método do artigo PGENE601:
  1. Viabilidade dos callees (recoloca os corpos reais e roda de novo com as entradas do traço):
     aqui, em parte. A reexecução no CPython usa o código original da função-alvo, e há
     `STUB_INDUCED` e `DEPENDS_ON_LIBRARY`. **Conferido em 28/11 no código:**
     - A reexecução roda o programa gerado, na versão anterior às reescritas de compatibilidade
       (`verify/replay.py`, `concrete_replay`). No braço de agente, `replay_original`
       (`verify/source_replay.py`) recoloca só o corpo original da função alvo. As funções chamadas
       continuam as do harness.
     - Consequência no nível 0: as dependências do mesmo arquivo são cópias reais, e as chamadas de
       biblioteca são stubs.
     - Consequência nos degraus que trocam dependências do repositório por stub (A, e os itens 7 e
       16): a reexecução também usaria esses stubs. Ou seja, ela não faria a etapa 1, e a guarda do
       `CONFIRMED` contra stub permissivo deixaria de valer.
     - Proposta: nesses degraus, a reexecução precisa usar as funções chamadas reais. O "nível real"
       do `verify/differential.py` já importa o módulo verdadeiro, sem rede, e pode servir de base.
     - O resto da etapa 1 já existe: fixar as entradas nos valores do contraexemplo é o
       `seeds_only=True` do `concrete_replay`.
  2. Alcançabilidade das entradas (uma consulta limitada por aresta caller–callee, asserindo que os
     argumentos não coincidem com o witness): aqui, quase ausente. `HANDLED_BY_CALLER` só vê se o
     chamador captura a exceção. Proposta: para cada `CONFIRMED` do scan, um harness por chamador em
     que o ESBMC procura entradas do chamador que produzam os argumentos do contraexemplo; usar o
     grafo de chamadas que o scan já monta (`scan_graph.json`).
     - Limite previsto (assistente): o harness do chamador passa pelo mesmo ESBMC-Python e pode ser
       recusado pelos mesmos motivos das 117 rejeições. Começar pelo barato, sem ESBMC: chamador que
       passa um valor fixo diferente do contraexemplo (os argumentos literais já aparecem em
       `caller_facts.py`) já fecha a aresta.
     - Cuidado do próprio artigo: arestas viáveis uma a uma mostram que cada passo é possível, não
       que uma única execução percorre todos. Quem fecha isso é a etapa 3.
  3. Replay dinâmico a partir do ponto de entrada do topo da cadeia: aqui, feito à mão por Fernanda
     antes de cada issue (ex.: DonkeyCar #1257, classes L298N originais). Proposta: gerar o programa de
     replay a partir da cadeia aceita na etapa 2 e executá-lo no CPython, com o código do projeto.
     - Regra que passa direto: lá, a LLM escreve o programa, mas não decide o resultado, e só conta
       a falha que acontece dentro da chamada à função alvo ou depois dela. Em Python, isso vira: o
       rastro da exceção precisa passar pela função alvo, na linha da hipótese. É a mesma checagem
       que o `concrete_replay` já faz ("line outside the hypothesis"). Falha na montagem do programa
       não conta.
     - Resultado novo para o relatório: "confirmado pela entrada pública", separado do `CONFIRMED`
       pela função isolada. Liga com os itens 4 e 8 (bug ativo ou latente).
  4. Realismo (a LLM lê o contexto e classifica o achado como realista ou irrealista; resumo trazido
     por Fernanda em 28/11): aqui, é a **revisão de contrato**, em que o modelo avalia se a entrada que
     causa o erro é permitida no projeto real. Diferenças, na leitura do assistente:
     - Lá, o realismo é o último filtro, depois de as etapas 1 a 3 já terem descartado o que não se
       sustenta. Aqui, a revisão de contrato julga sozinha, sem as etapas 2 e 3 antes, e não rodou na
       rodada de referência.
     - A medida que existe foi ajustada nos mesmos 8 casos que a avaliam (item 19).
     - Proposta: pôr a revisão de contrato depois das etapas 2 e 3, quando existirem, e seguir o item
       9: o julgamento da LLM marca o achado ("provavelmente irrealista"), mas não o tira da contagem.
  - Com 2 e 3 automatizadas, a conferência manual passaria a revisar só o que as duas não fecharam.
    Medir com o número de alarmes falsos da primeira proposta acima.

**24. Confirmar automaticamente defeitos de resultado errado (sem exceção).**
- Fernanda (28/11): "falei várias vezes que não queria só bug de exceção; o scan pegar algo que é
  errado não é necessariamente só exceção". É objetivo dela, não ajuste opcional.
- Situação: o scan já **acha** defeitos de resultado errado. As 9 issues de origem "leitura" no
  artigo (GPS #132, python-can #2140 e #2141, canopen #691 e #692, paho #979, SimGlucose #101,
  CARLA #10328, prettytable #552) são todas desse tipo. O que falta é a **confirmação automática**: o
  ESBMC precisa de uma propriedade que diga o resultado certo, e hoje quem a escreveu foi Fernanda,
  à mão (`assert` em 7 das 14 issues, `artifacts/pgene601/reproducao_issues_2026-11-25/`).
- O que já existe: o oráculo de valor (a LLM escreve uma pós-condição, o ESBMC procura entrada que a
  viole, o CPython confirma; vereditos `VALUE_CONFIRMED`, `VALUE_VIOLATION`, `PROPERTY_REJECTED`).
  Usado só na rodada de 17/10 (1 `VALUE_CONFIRMED`, 5 `VALUE_VIOLATION`, 3 `PROPERTY_REJECTED`).
  Não foi usado nos 47 nem nos scans de CPS.
- Proposta do assistente:
  1. **Gabarito pronto:** os 7 `assert` escritos por Fernanda são propriedades conferidas por uma
     pessoa. Rodar o oráculo de valor nessas 7 funções e ver se a pós-condição escrita pela LLM pega
     o mesmo defeito que o `assert` dela. Isso mede o oráculo sem gabarito novo.
  2. **Controle com a versão corrigida:** onde a issue já tem correção (python-can, prettytable e
     outras com PR), a pós-condição precisa passar na versão corrigida. Isso já é o
     `PROPERTY_REJECTED` e mede o alarme falso do oráculo.
  3. **Ligar o oráculo de valor no scan** para as hipóteses que hoje ficam em "Suspeitas do LLM que o
     ESBMC não verifica", e contar quantas viram `VALUE_CONFIRMED` contra quantas Fernanda confirmou
     na mão.
  4. Conjunto de defeitos de valor com gabarito: os 176 bugs de resultado errado do V2 (em "Depois")
     passam a ser o conjunto de avaliação desse item.
- Liga com: item 22, porque o resultado errado também precisa da conferência de contexto; e o
  "Desafios em aberto" do artigo (defeitos sem exceção precisam de propriedade escrita).

**23. Ambiente reproduzível.**
- O que aconteceu em 28/11: o WSL foi atualizado para Ubuntu 26.04 (Python 3.12 → 3.14, Boost 1.83
  removido), o `.venv` e o build do ESBMC pararam, e o binário da rodada de referência estava no disco
  E:, que não está montado. O ESBMC foi recompilado do mesmo commit em `~/esbmc-de72a905`.
- Achado a conferir: `FALLBACK_SOLVERS` (`verify/esbmc_run.py`) tenta `--boolector`, mas os logs da
  rodada de referência não mostram o Boolector nenhuma vez, e o build atual não o inclui. A tentativa
  com Boolector pode estar falhando em silêncio.
- Proposta: um script que recompila o ESBMC de um commit dado e grava o SHA-256 em
  `ESBMC_VERSOES.md`; binários em disco interno; versões do Python e do Claude Code em `commit.txt` de
  toda rodada (já feito no script de repetição de 28/11).

**25. Soundness, precisão e escalabilidade (acrescentado em 29/11/2026).**
- Fernanda disse (29/11): "sobre a quali temos que ter isso", com a tabela da seção 2.1.
- Medido até agora: precisão tem medida própria (confirmações na versão corrigida; medida 2 da seção
  6). Soundness só aparece de forma indireta: bugs conhecidos que não foram confirmados (medida 1) e
  hipóteses que viraram "seguro" em degrau com stub (medida 4). Escalabilidade: há segundos e tokens
  por rodada, mas não relacionados ao tamanho do código.
- Fatos do pipeline que pesam na soundness, para Fernanda avaliar:
  - a LLM escolhe as funções e as hipóteses; função que ela não aponta não é verificada;
  - o ESBMC é de modelo limitado (*bounded*): laços são desenrolados até um limite, e "seguro" vale
    só dentro dele;
  - `CONFIRMED` exige reprodução no CPython, o que puxa para a precisão, não para a soundness;
  - hipóteses inconclusivas (tempo esgotado, recusa do ESBMC) não viram "seguro" hoje; conferir se o
    relatório as conta como aviso.
- Proposta do assistente: (1) na rodada da fase 5, relatar as três lado a lado; (2) contar "bugs que
  passaram" separando onde a perda aconteceu (a LLM não apontou, o ESBMC não aceitou, deu "seguro",
  não reproduziu); (3) medir segundos e tokens por função e por mil linhas nos scans.
- Liga com: seção 6, medidas 1, 2, 4 e 6; decisão 9 da seção 9.

**26. Os 20 defeitos que o ESBMC não aceitou (acrescentado em 01/12/2026).**
- Fernanda disse (01/12, revisando o slide 14): "temos que anotar pra melhorar se esses 20 tem que abrir
  issue e sobre os 9 temos que melhorar nosso pipeline".
- Fato (rodada de 16/11, `RELATORIO_BUGS.md`): dos 47 defeitos, 20 pararam porque o ESBMC recusou o
  programa de teste. Motivos: 9 tipo não inferido, 7 construção não suportada, 2 biblioteca externa,
  2 falha do ESBMC. Nas rodadas de 28 e 29/11 a mesma divisão não foi feita.
- Não foi feito: o pipeline não foi ajustado para esses casos (28 e 29/11 repetiram a configuração de
  propósito) e os 20 não foram rodados de novo com um ESBMC mais novo.
- Para fazer:
  1. **Os 9 de tipo não inferido: melhorar o pipeline** (a escada do item 3.1 e os tipos pedidos ao
     LLM). Medida: quantos dos 9 passam a chegar ao ESBMC.
  2. **Os 11 restantes (7 construção não suportada, 2 biblioteca externa, 2 falha do ESBMC):**
     reproduzir cada recusa com o ESBMC atual; onde a recusa continuar, decidir com Fernanda se vira
     issue no ESBMC-Python (verificar antes se já existe issue aberta).
  3. Refazer a divisão dos motivos de parada para as rodadas de 28 e 29/11, com a mesma regra da de
     16/11, para o artigo e a quali poderem falar das três.
- Detalhe dos 20 (fonte: `docs/pgene601/dados_do_artigo/rodadas/congelado-2026-11-16-r1/RELATORIO_BUGS.md`,
  seção "O ESBMC não aceitou o programa de teste (20)"). O agrupamento abaixo foi feito pelo
  assistente, lendo a resposta do ESBMC de cada caso; **a conferir por Fernanda** (a linha entre "tipo"
  e "construção" é uma leitura). Caso a caso, com o que o ESBMC respondeu e o que falta decidir:

  **Grupo A, 9 casos: o ESBMC não sabe o tipo de algum valor (melhorar o pipeline).**

  | Caso | Função | Exceção esperada | Resposta do ESBMC (resumo) |
  |---|---|---|---|
  | opcua_1131 | `HistoryDict.read_node_history` | IndexError | não resolve o atributo `SourceTimestamp` do resultado de um índice |
  | opcua_1955 | `DataSetWriter.generate_uadp_dataset` | struct.error | não resolve o atributo aninhado `_meta` |
  | cantools_595 | `SystemLoader._load_comments` | AttributeError | não resolve o tipo do receptor em `.attrib.get()`; pede anotação de tipo |
  | udsoncan_198 | `Client.send_request` | UnboundLocalError | não resolve o tipo do receptor em `.service.use_subfunction()` |
  | pymavlink_1217 | `add_message` | TypeError | não resolve o atributo `_instances` do resultado de um índice (e 1 estouro de 180 s) |
  | pythoncan_713 | `CanutilsLogReader.__iter__` | UnboundLocalError | passar variável de tipo dinâmico a uma função não é suportado |
  | ros2cli_646 | `ListVerb.main` | AttributeError | indexar um valor de tipo desconhecido não é suportado |
  | minimqtt_5 | `MQTT.connect` | IndexError | atributo `_sock` recebe objetos de classes sem relação; chamar `on_connect`, de valor desconhecido, não é suportado |
  | umqtt_1149 | `MQTTClient.connect` | IndexError | atributo `sock` recebe objetos de classes sem relação (`socket`, `_Socket`); `bytearray` também não é suportado |

  O que fazer (proposta do assistente, para Fernanda avaliar): nesses casos a pista que falta é o tipo
  de um atributo, de um receptor ou de um resultado de índice. Testar se o pedido de tipos ao LLM
  (prompt 2) e a escada do item 3.1 conseguem dar esse tipo (por exemplo, uma anotação ou um stub para
  o receptor), e medir quantos dos 9 passam a chegar ao ESBMC. `bytearray` (umqtt_1149) tem a issue
  #10207 aberta no ESBMC-Python, então esse caso depende também do ESBMC.

  **Grupo B, 7 casos: construção que o ESBMC-Python não suporta (ver se vale issue).**

  | Caso | Função | Exceção esperada | Resposta do ESBMC (resumo) |
  |---|---|---|---|
  | pythoncan_1811 | `ASCReader.__iter__` e `_process_fd_can_frame` | ValueError | chamar `_datetime_to_timestamp` e `_check_base` sem definição convertida não é suportado |
  | pythoncan_1599 | `find_available_interfaces` | KeyError | `except` com tipo de exceção com ponto (atributo) não é suportado |
  | pythoncan_1293 | `IscanError.__init__` | AttributeError | argumento nomeado `error_code` para o método modelado `Exception` não é suportado |
  | pyserial_820 | `PosixPollSerial.read` | UnboundLocalError | classe `PlatformSpecific` definida 2 vezes; o stub de `select.select` foi rejeitado (esperava tupla de 3 itens) |
  | pymodbus_2977 | `WriteMultipleRegistersRequest.decode` | struct.error | desempacotar tupla em atributo (não só em nomes) não é suportado |
  | udsoncan_291 | `AsciiCodec.decode` | UnicodeDecodeError | `__init__` não chama o `__init__` da classe base em todos os caminhos |
  | opcua_1826 | `UaProcessor._process_message` | TypeError | ponto de entrada assíncrono (método `async`) |

  O que fazer: para cada caso, rodar de novo com o ESBMC atual. Se a recusa continuar, conferir se já
  existe issue no ESBMC-Python; se não existir, Fernanda decide se abre. O `pyserial_820` mistura uma
  recusa do ESBMC e uma rejeição do JSON de tipos (SPEC_FAILED); este pode ser um caso para o pipeline.

  **Grupo C, 2 casos: biblioteca externa.**

  | Caso | Função | Exceção esperada | Resposta do ESBMC (resumo) |
  |---|---|---|---|
  | pymavlink_1259 | `DFReader_binary.init_arrays_fast` | struct.error | `array.array` externo é chamado e lido |
  | pymavlink_1058 | `DFReader_binary.init_arrays_fast` | KeyError | o mesmo; 2 verificações estouraram o limite de laços 5 |

  Os dois são a mesma função e o mesmo motivo (`array.array`). Uma issue ou um modelo para
  `array.array` resolveria os dois.

  **Grupo D, 2 casos: falha interna do ESBMC.**

  | Caso | Função | Exceção esperada | Resposta do ESBMC (resumo) |
  |---|---|---|---|
  | mavproxy_989 | `LogModule.log_status` | ZeroDivisionError | `uncaught exception [N6type2t18symbolic_type_excpE]` |
  | mavproxy_741 | `LogModule.log_status` | ValueError | o mesmo erro interno |

  Os dois são a mesma função e o mesmo erro interno. É o caso mais claro de issue para o ESBMC-Python
  (o erro mostra o nome interno da exceção do ESBMC), com o programa de teste como exemplo mínimo.

  Para o texto: a contagem 9, 7, 2 e 2 do slide 14 e deste item foi conferida contra essa leitura e
  bate (9 + 7 + 2 + 2 = 20), mas a leitura é do assistente.
- **Issues no ESBMC-Python a abrir ou comentar (acrescentado em 01/12/2026; proposta do assistente,
  decisão de Fernanda).** Busca feita em 01/12 no GitHub `esbmc/esbmc` (rótulo `python`, abertas e
  fechadas).

  **Reproduzido em 01/12/2026** com o ESBMC 8.8.0 do master upstream (commit `8a556e9d68`, compilado
  nesse dia) e, de controle, com o 8.6.0 de `de72a905`, nos mesmos programas de teste gravados em
  `artifacts/pgene601/congelado-2026-11-16-r1/programs/`, com as flags da rodada (`--unwind 5`,
  `--multi-property`, sem checagem de ponteiro e de alinhamento). Resultado em
  `artifacts/pgene601/recusas_20_2026-12-01/`. O binário de `de72a905` foi apagado depois.
  - **Na maioria dos casos a recusa continua no master, com a mesma mensagem.** As correções fechadas
    que achei na busca (#9312, #8222, #10235) não mudaram o resultado dos casos que as citam.
  - **3 casos não puderam ser testados**: opcua_1826, pymavlink_1259 e uma das hipóteses de
    pyserial_820 (a do `SPEC_FAILED`) não têm programa de teste gravado, porque o pipeline parou antes
    de montá-lo. Para testar, é preciso montar um exemplo mínimo à mão.
  - **Só uma mensagem mudou**: em minimqtt_5, a recusa de `on_connect` virou `Element size cannot be
    zero` (outro erro, sem veredito). pymavlink_1217 e pymavlink_1058 já chegavam a um resultado em parte
    dos programas (violação dentro de `memcpy` da biblioteca, ou exceção), igual nos dois ESBMC.
  - Na tabela abaixo, onde a ação diz "reproduzir", isso já foi feito e a recusa continua.

  **Regra de Fernanda (01/12): "só abrir se não der pra contornar".** Aplicada abaixo. Os reprodutores
  mínimos estão em `docs/projeto/possiveis_problemas/` (80, 82 e 83, novos); a tabela completa e o
  estado de cada issue estão no `README.md` de lá. **Correção de 01/12:** em 3 casos a mensagem do
  relatório de 16/11 parece resposta do ESBMC, mas é recusa do nosso pipeline, antes de chamar o ESBMC
  (`async entry point` em `verify/grounding.py`; `external array.array is both called and read` em
  `verify/slicing.py`). Vale para opcua_1826, pymavlink_1259 e pymavlink_1058. Esses três não são
  candidatos a issue: são trabalho de pipeline.

  | Caso(s) | Recusa | O que já existe | Contorno (testado em 01/12) | Ação proposta |
  |---|---|---|---|---|
  | pythoncan_1599 (reprodutor 83) | `except` com tipo com ponto | #9312, fechada em 28/10, **ainda reproduz** | nenhum fiel: `from json import JSONDecodeError` dá `NameError`; `ValueError` muda o comportamento | **única candidata de verdade.** Comentar na #9312 ou abrir nova citando-a. Fernanda decide. |
  | mavproxy_989, mavproxy_741 (reprodutor 80) | crash `symbolic_type_excp` | nenhuma igual | **sim**: tirar a anotação do atributo (`self.x = ...` em vez de `self.x: set[int] = ...`) dá SUCCESSFUL. A anotação é escrita pelo nosso renderizador | pipeline: parar de anotar atributo de `set`. Issue só se Fernanda quiser (exemplo de 3 linhas). |
  | pymodbus_2977 (reprodutor 82) | desempacotar tupla em atributo | nenhuma igual | **sim**: desempacotar em nomes locais e atribuir | pipeline: reescrita que preserva o comportamento. Sem issue. |
  | minimqtt_5, umqtt_1149 | atributo com classes sem relação | #10352 e #8461, abertas | a testar: um stub único para o atributo | comentar nelas, se o contorno não funcionar |
  | umqtt_1149 | `bytearray` | #10207, sua, aberta | **sim**: regra `compat_bytearray` já existe | nenhuma ação; conferir por que a regra não disparou nesse caso |
  | pythoncan_1293 | argumento nomeado `error_code` para `Exception` | nenhuma | um exemplo mínimo **não reproduziu** | reduzir a partir do programa de teste completo antes de decidir |
  | udsoncan_291 | `__init__` sem chamar o da base em todos os caminhos | #11152, aberta, é parente | sem reprodutor | reproduzir e comparar com a #11152 |
  | minimqtt_5 (1 programa) | `Element size cannot be zero` | nenhuma | sem reprodutor | reduzir |
  | pyserial_820 | classe `PlatformSpecific` definida 2 vezes | regra declarada do ESBMC | **sim**: nome único para o stub | pipeline (defeito do renderizador). Sem issue. |
  | pythoncan_1811 | método auxiliar sem definição convertida | nenhuma | **sim**: incluir `_datetime_to_timestamp` e `_check_base` no recorte | pipeline. Sem issue. |
  | opcua_1826 | `async` como ponto de entrada | recusa do pipeline | gerar versão síncrona (`await x` vira `x`), como já anotado em 08/11 | pipeline. Sem issue. |
  | pymavlink_1259, pymavlink_1058 | `array.array` | recusa do pipeline | stub tipado de `array.array`, como já anotado em 08/11 | pipeline. Sem issue. |

  Os 7 casos do grupo A de tipo (opcua_1131, opcua_1955, cantools_595, udsoncan_198, pymavlink_1217,
  pythoncan_713, ros2cli_646) não têm issue achada, mas o contorno é anotar o tipo: resolver pelo pipeline
  primeiro (próximo item). Só o que continuar recusado **com o tipo informado** vira candidata.

- **Melhorias no pipeline para os 9 do grupo A (acrescentado em 01/12/2026; proposta do assistente).**
  O que a rodada de 16/11 **não fez**: quando o ESBMC pediu o tipo, o pipeline desistiu. A própria
  mensagem do ESBMC diz o que falta (em cantools_595: "Add a type annotation to the function parameter
  or local variable so the attribute chain can be typed"). Proposta, caso a caso:

  | Caso | Tipo que falta | Melhoria proposta | Depende do ESBMC? |
  |---|---|---|---|
  | cantools_595, udsoncan_198 | receptor de `.attrib.get()` e de `.service.use_subfunction()` | anotar a variável local ou o parâmetro com o tipo pedido ao LLM (prompt 2) | não |
  | opcua_1131, pymavlink_1217 | atributo do resultado de um índice (`results[i].SourceTimestamp`, `messages[m]._instances`) | anotar o contêiner com o tipo do elemento (`list[X]`, `dict[str, X]`) e dar um stub para a classe `X` | não |
  | opcua_1955 | atributo aninhado `_meta` | stub da classe com o atributo e seu tipo | não |
  | pythoncan_713 | variável de tipo dinâmico passada a função | dar tipo à variável antes da chamada | não |
  | ros2cli_646 | indexar valor de tipo desconhecido | dar tipo ao valor indexado | não |
  | minimqtt_5 | atributo `_sock` com classes sem relação | tentar um stub único para o atributo (a recusa fala em "atributo com instâncias de classes sem relação") | **sim**: #10352 e #8461 abertas |
  | umqtt_1149 | `sock` com `socket` e `_Socket`; `bytearray` | mesmo stub único; `bytearray` não tem reescrita que preserve o comportamento | **sim**: #10207 aberta |

  Medida: quantos dos 9 chegam ao ESBMC com cada melhoria, e quantos dos que chegam acabam em
  `CONFIRMED`, `SEGURO` ou outra recusa. Esperado (a conferir): os 7 sem dependência do ESBMC são os
  que o pipeline pode mudar; os 2 de atributo com classes sem relação ficam presos nas issues abertas.
  Cuidado de soundness (medida 4): um stub ou anotação errado pode virar "seguro" falso, então vale a
  regra do item 22 (a reexecução usa o código real).

  Também são do pipeline (ver a tabela acima): pythoncan_1811
  ("sem definição convertida": falta incluir `_datetime_to_timestamp` e `_check_base` no recorte),
  pyserial_820 (classe definida 2 vezes: recortar só a classe usada; e o JSON do stub de `select.select`
  foi rejeitado, `SPEC_FAILED`, com a forma errada de tupla) e pythoncan_1293 (o argumento nomeado
  de `Exception` pode ser tirado na montagem do programa se isso não mudar o resultado).

- Liga com: item 3.1 (escada), medida 1 da seção 6 (bugs conhecidos não confirmados) e item 25
  (onde a perda aconteceu).

**27. Auditar os números de cada rodada com um script só (acrescentado em 01/12/2026).**
- Fernanda disse (01/12, revisando os slides 14 e 15): "esses números estão estranhos, temos que auditar
  melhor na próxima, está servindo de muito aprendizado pra quali".
- O que apareceu na revisão dos slides, e que a auditoria deveria ter evitado:
  1. A divisão dos defeitos que pararam (20 que o ESBMC não aceitou; 9, 7, 2 e 2) existe só para a
     rodada de 16/11, num relatório sem script que o gere. Ao recalcular para as outras rodadas a
     partir de `v2_verify_report.json`, a de 16/11 deu 18 e não 20: a regra "estágio mais avançado por
     defeito" não está escrita em código.
  2. Cada método conta em unidade diferente: mypy e Pylint pela linha, os testes pela diferença entre as
     versões, o pipeline pela função. O LLM sozinho dá 47 de 47 pela função (todas as funções tinham
     defeito) e 8 de 47 pelo trecho exato (122 apontamentos). O critério foi afrouxado em 14/11; o slide
     precisa dizer qual vale.
  3. "5 de 6" e "9 de 13" dependem de quais mensagens do mypy e do Pylint "tratam do defeito"
     (leitura de uma pessoa, sem segundo avaliador; a contagem 3 + 3 = 6 não foi conferida contra
     sobreposição).
  4. 106 hipóteses na rodada de 16/11, 105 em 28/11 (r2) e 103 em 29/11 (r3); o resumo `levels` conta
     105 na primeira por causa de uma hipótese duplicada.
  5. Issues e PRs no ESBMC-Python: 42 e 6 no artigo, 43 e 8 no slide (a conferir; o slide 6 usou os
     números do GitHub de 30/11).
- Proposta: um script que, dado o `v2_verify_report.json` de uma rodada, gere todas as tabelas do artigo
  e dos slides (funil, onde cada defeito parou, comparação com as outras ferramentas, hipóteses por
  veredito), com a regra de cada número escrita no próprio código e a fonte de cada linha. Rodar em
  toda rodada nova e guardar a saída junto dela.
- Liga com: item 25 (onde a perda aconteceu), item 26 (os 20) e medida 1 da seção 6.

**Andamento do item 27 em 07/12/2026 (Claude Code, sem Fernanda; ela dormia).**
- Criei `scripts/auditar_rodada.py` (com `tests/test_auditar_rodada.py`): liga hipótese a bug pela função e
  conta cada bug uma vez, no estágio mais avançado. Só o estágio "confirmado" bate com o relatório de 16/11
  (8, exigindo a exceção esperada pelo gabarito). Os outros não batem: relatório 5/5/5/20/3/1, script 3/6/4/18/7/1.
  Ou seja, a regra dos estágios do relatório de 16/11 ainda é desconhecida; o 20 não se reproduz (dá 18).
- Contagem de "confirmado" por rodada, com a mesma regra: 16/11 = 8; 28/11 (r2) = 7; 29/11 (r3) = 8.
- **Decisão de Fernanda:** qual regra de estágio vale para os 47 (principalmente onde entram os que pararam
  por limite e os que o ESBMC não aceitou). Sem isso, nenhum número dessa divisão entra em texto ou slide.

**Consertos de pipeline em 07/12/2026 (Claude Code, sem Fernanda; item 26 e calendário de 15 a 21/12, alínea c).**
- **Feito: atributo de `set` não é mais anotado em `self`** (reprodutor 80, mavproxy_989 e 741). Em
  `verify/render.py`, `_shell_init` deixa de escrever `self.x: set[int] = ...`; a variável local mantém a
  anotação. Teste novo em `tests/test_verify_render.py`. Conferido com o ESBMC 8.8.0: o reprodutor 80 dá
  `symbolic_type_excp` com a anotação e `VERIFICATION SUCCESSFUL` sem ela. **Ainda não medido** nos dois casos
  reais (mavproxy_989 e 741): falta rodar o pipeline neles, o que gasta LLM (precisa de autorização).
- **Não feito, precisa de decisão:** desempacotar em atributo (pymodbus_2977, reprodutor 82). A reescrita
  `a.x, a.y = t` para atribuições separadas muda o erro quando o tamanho da tupla está errado (`ValueError`
  vira `IndexError`), então só vale se for restrita a tupla de tamanho conhecido. Também depende do sistema de
  regras de `verify/compat.py` (que preserva o número de linhas).
- **Conferido no código atual (07/12, sem LLM), sobre os outros casos da alínea c:**
  - **opcua_1826 (`async`): já passa.** `compat.async_to_sync` existe e `ground` devolve `Grounded` com
    `async_to_sync:6`. A nota de 01/12 ("pipeline: versão síncrona") estava desatualizada: a recusa vinha da
    rodada de 16/11. Falta só ver se o ESBMC aceita o programa (precisa de LLM para a especificação).
  - **pymavlink_1259 e 1058 (`array.array`): a recusa é no render**, não no `ground`: `slicing._plan` recusa
    `array.array` por aparecer chamado (`array.array('h', ...)`) e lido (`msg_types.append(array.array)`,
    `isinstance(v, array.array)`) em funções do recorte que não são a função alvo. Um stub tipado precisa
    decidir como representar o objeto lido; não implementei, porque não dá para validar sem rodar o ESBMC com
    a especificação da LLM.
  - **pythoncan_1811, pyserial_820, pymodbus_2977:** o `ground` passa; o `render_program` recusa por falta de
    tipos (`missing type`), ou seja, dependem da especificação que a LLM gera. Sem rodada paga não dá para
    reproduzir nem validar os consertos propostos (incluir métodos auxiliares; nome único do stub). Em
    pythoncan_1811, a segunda função do caso (`_process_fd_can_frame`) não acha a expressão suspeita: conferir
    o gabarito.
  - Resumo: o que resta da alínea c **só se testa de verdade com uma rodada paga** (autorização).
- **Suíte:** `tests/test_verify_esbmc_integration.py::test_member_esbmc_refuses_is_stubbed_and_the_rest_of_re_kept`
  falha, e já falhava sem esta mudança (conferido com o `render.py` original). Não investiguei a causa; parece
  ligada ao ESBMC 8.8.0.

**Itens 4 e 8 em 07/12/2026 (Claude Code, a pedido dela: "ajuste tudo que tá no plano"; sem LLM).**
- **Critério de "função pública" implementado** como estava proposto (`src/research_pipeline/scan/exposure.py`,
  com testes): se o módulo tem `__all__` literal, valem os nomes dele; senão, nome sem `_` (método público quando
  a classe e o nome são; dunder segue a classe). **Continua sendo proposta**: a decisão 1 da seção 9 é de Fernanda.
- **Coluna "ativo ou latente" no scan** (item 4): cada `Target` do scan agora grava `public` e `exposure`
  (`chamador_do_repositorio`, `so_api_publica` ou `interno_sem_chamador`) em `Target.to_dict()`. O quarto valor do
  plano ("depende de resposta de serviço externo") **não foi feito**: não sai do grafo nem do nome.
- **Contagem do item 8** (`scripts/contar_publicas_com_suposicao.py`, com teste), nos relatórios gravados:
  - 47 bugs: 1 de 106 hipóteses (16/11), 2 de 105 (28/11) e 2 de 103 (29/11) receberam suposição dos chamadores,
    e todas em função pública pelo nome; `HANDLED_BY_CALLER`: 0 nas três.
  - 9 scans de `docs/pgene601/dados_do_artigo/scans/`: 0 suposições e 0 `HANDLED_BY_CALLER` nos `results`.
  - Limite: "público" aqui é só pelo nome (os relatórios não trazem o `__all__`), então é teto; e os scans podem
    guardar `HANDLED_BY_CALLER` em outro campo (o `cantools` tem 1 ocorrência do texto fora de `results`).
  - **Leitura do assistente, a conferir por Fernanda:** com tão poucos casos, o risco da regra 2 (função pública
    sem suposição de chamadores) é pequeno nestes dados; o motivo da regra continua válido para a quali.
- **Não feito ainda:** a regra 2 no código (`guard_assumptions` e `HANDLED_BY_CALLER` continuam sem olhar se a
  função é pública) e o ajuste da A12 (item 12). Dependem da decisão 1.

**Regra do degrau 0,5 em 07/12/2026 (Claude Code, a pedido dela; sem LLM; itens 1 e 7).**
- Feito: `src/research_pipeline/verify/inline_rule.py`, com testes. A função `reason_to_stub` diz se uma função
  chamada do mesmo arquivo deve ser copiada ou virar stub: copia só se tiver no máximo 30 linhas de código (sem
  contar linhas em branco e comentários), sem laço (`for`, `while`, `async for` e comprehension), sem recursão
  direta, sem `*args` ou `**kwargs` e sem chamar um parâmetro seu. O limite de 30 é o do código do BMC-Agent, não
  foi medido aqui. Tratar comprehension como laço é escolha do assistente (o ESBMC também desenrola).
- **Não feito:** ligar a regra ao `verify/context.py` (`context_module`), medir nas 117 rejeições (precisa do
  ESBMC e da especificação da LLM) e a regra "degrau com stub só vale com a reexecução real" (decisão 3, seção 9).
  Por isso a regra ainda não muda nenhum resultado do pipeline.

**SV-Benchmarks (Python) como possível conjunto, em 07/12/2026 (Claude Code, a pedido de Fernanda).**
- Fernanda perguntou se algo de `https://gitlab.com/sosy-lab/benchmarking/sv-benchmarks/-/tree/main/python` e dos
  resultados do SV-COMP 2027 serve aqui. Leitura do assistente, a conferir por ela:
  - **QuixBugs serve para o item 24** (resultado errado): algoritmos pequenos, par bug/corrigido (`_1` e `_2`),
    com especificação que pode ser o gabarito da pós-condição. Limites: não é código de projeto real, e é um
    benchmark muito conhecido (risco de a LLM já ter visto).
  - **chromium-dashboard não serve como entrada:** os programas são modelos escritos à mão, não o código do
    projeto, e os comentários já descrevem o bug. Boto3, pyperformance e vllm não foram lidos.
  - Os 47 eram só da disciplina; o conjunto maior seria o BugsInPy (os 176 de resultado errado do V2 e a coleta).
  - Resultados do SV-COMP 2027: ESBMC aparece em 3º em Python.Type e Python.Semantics, e nenhum participante de
    Python aparece marcado como "ai" no texto lido. As pontuações só vieram em resumo e uma não bate; **não citar
    antes de conferir nas páginas `META_Python.*.table.html`**.
- Feito: `scripts/converter_quixbugs.py` e `dataset/sv_quixbugs_amostra/` com 4 programas (bucketsort, kth,
  to_base, knapsack), conferidos no CPython (o bug viola a especificação; o corrigido cumpre). Não rodado no
  pipeline nem no oráculo de valor.
- **Decisão de Fernanda:** se vale rodar o oráculo de valor nesses 4 (gasta LLM, pouco) e se QuixBugs entra como
  conjunto.

**28. A conferência da função e da expressão na AST rejeita hipóteses que existem no código (acrescentado em 07/12/2026).**

- **Fernanda disse (07/12):** "pra quali precisamos que a AST funcione e isso não acontece". Ela deixou o
  assunto de fora do artigo da disciplina; vale para a quali.
- **Medido** (`v2_verify_report.json` das rodadas congeladas r1, r2 e r3): a primeira checagem de uma
  hipótese acusou `GROUNDING_FAILED` ("suspect expression not found in ...") em 2 de 106, 2 de 105 e 1 de
  103. Nenhuma ficou com esse veredito no fim: o *self-healing* mexeu e todas terminaram `UNSUPPORTED`. A
  tabela de vereditos do artigo mostra 0 por isso, e esse 0 não quer dizer que a checagem nunca disparou.
- **Conferido no código, não é invenção da LLM:** em três casos (`self.per_cell[id]` e
  `self.current_battery[id]` em `cps_mavproxy_1447`, a compreensão de lista de `cps_pythoncan_1599` e o
  `assert resp[0] == 0x20 ...` de `cps_umqtt_1149`), a expressão está no arquivo original. Rodando
  `locate` e `expression_nodes` (`verify/astutil.py`) hoje nesses arquivos, cada uma acha 1 nó. Os outros
  dois casos (`MQTTClient.connect` na r2 e o segundo de `BatteryModule.cmd_bat`) não foram conferidos um a um.
- **Correção do assistente:** em 07/12 o assistente disse que a AST falhava em casar o texto por causa de
  chamada de várias linhas, compreensão de lista ou `assert` inteiro. O teste acima mostra que isso não
  explica: nos arquivos de `dataset/`, o casamento funciona. **A causa ainda é desconhecida.** O erro sai de
  `verify/grounding.py:675`, depois de `find_function`, então o programa que chega nessa checagem pode ser
  outro que não o arquivo do `dataset/` (recorte, nome trocado no prompt, ou o arquivo da rodada).
- **Proposta do assistente (fase 1, sem LLM, ligada ao item 26):** (1) reproduzir as 5 falhas com o código e
  o relatório da própria rodada, e achar de onde vem o programa que chega em `grounding.py:675`; (2) um
  teste que falhe se uma expressão presente no original não for achada; (3) passar a registrar no relatório
  a primeira falha de grounding, antes do reparo, e não só o veredito final; (4) só então dizer, no texto
  da quali, que a AST confere o que a LLM cita.
- **Decisão de Fernanda:** se isso entra no núcleo da fase 1 ou nos extras.

**29. O artigo explica os 5 defeitos `struct.error` por um nome de exceção que os dados não mostram (acrescentado em 07/12/2026).**

- **Fernanda disse (07/12):** `struct.error` e `error` "não são a mesma coisa"; pediu para conferir antes de
  escrever no artigo, e perguntou se, sendo a mesma coisa, isso entra nas ameaças à validade.
- **Fato no CPython** (rodado em 07/12): `struct.error` é uma classe do módulo `struct`; levantada, dá
  `type(e).__name__ == "error"` e `type(e) is struct.error` é verdadeiro. O nome curto `error` não diz o módulo.
- **Fato no código** (`v2_evaluator.py`, docstring de `evaluate_functions`): "Replay exception names must match
  exactly. A bare `error` cannot establish `struct.error`." É regra de propósito (também em
  `EXECUCAO_CODEX_2_2026-11-14.md`, linha 60).
- **Medido** (`v2_verify_report.json`, r1, r2 e r3): em nenhuma das três rodadas algum `replay` registrou
  `exception_type` igual a `error` ou `struct.error`. Os 5 defeitos que esperam `struct.error` na r1:
  - `opcua_1955`, `pymavlink_1259`, `pymodbus_2977`: o replay não rodou (o ESBMC não deu veredito ou o
    programa foi recusado; replay `unavailable` ou `None`);
  - `pymodbus_1738`: replay levantou `IndexError`;
  - `pymodbus_2980`: replay levantou `IndexError` (e outra hipótese, `ModbusException`).
- **O que isso muda:** a frase do artigo ("o CPython registra como `error`, e por isso não contam como
  reproduzidos") **não tem apoio nos relatórios**. Os cinco não contam porque o replay não rodou ou
  levantou outra exceção, e não por causa do nome. A regra do nome existe, mas nestas rodadas não alterou
  nenhuma contagem. Logo, **não há ameaça de subcontagem por esse motivo nas três rodadas**; sobra, se ela
  quiser, uma frase dizendo que a regra exige nome igual.
- **Correção do assistente:** em 07/12 o assistente escreveu a mesma explicação do artigo sem conferir os
  relatórios (e a propôs como redação). Estava sem apoio.
- **Proposta do assistente:** trocar a explicação no texto pela causa que os dados mostram (3 sem replay,
  2 com outra exceção) e, na quali, conferir se alguma outra exceção esperada tem nome qualificado que o replay
  não casaria.
- **Conferir os casos com "outra exceção" (pedido de Fernanda, 07/12).** Ela achou estranho e perguntou se o
  critério foi estrito demais e quantos acertos há "de verdade". Medido na r1, por defeito (função do
  gabarito, `v2_verify_report.json`):
  - regra oficial: 13 reproduzidos, 8 confirmados pelo ESBMC;
  - 13 defeitos têm hipótese `CONFIRMED` na função do gabarito; 5 deles estão fora dos 13 reproduzidos,
    porque a exceção confirmada não é a do rótulo (`gps_127`, `mavproxy_1032`, `mavproxy_881`,
    `pymodbus_1738`, `pymodbus_2980`);
  - união dos 13 reproduzidos com esses 5: **18 defeitos** com algo reproduzido na função certa;
  - mais 3 com `OTHER_FAILURE` (o CPython levantou outra falha; `mavproxy_1572`, `pymavlink_1058`,
    `pythoncan_225`): 21 no total. Esses 3 são mais fracos, porque o ESBMC não confirmou.
  - **Esses 18 e 21 não são "acertos"**: a leitura de que são defeitos reais não foi feita. É medida, e a
    avaliação é de Fernanda.
  - Dois casos olhados no gabarito (`dataset/disciplina_pgene601/ground_truths.json`): no `pymodbus_2980` o
    pipeline apontou a mesma expressão do gabarito (`byte_count = int(data[0])`) e o CPython levantou
    `IndexError`, enquanto o rótulo diz `struct.error`; no `pymodbus_1738` apontou outra expressão da mesma
    função (`count = int(buffer[7])`, `IndexError`), e o gabarito é `struct.unpack(">BB", ...)`.
  - **Os 5 `CONFIRMED` com outra exceção, um a um** (rótulo de `ground_truths.json`; pipeline e replay de
    `v2_verify_report.json`, r1; lido em 07/12):
    - `gps_127`: rótulo `raw[1]`, `IndexError`; o pipeline apontou `degrees = int(raw[0]) // 100 * ...` e o CPython
      levantou `ValueError` (`int()` de `'0<4'`). Outra expressão, outra exceção.
    - `mavproxy_1032`: rótulo `now = time.time()`, `AttributeError`; o pipeline apontou uma divisão por
      `1.0 / self.FakeGPS_settings.rate` e levantou `ZeroDivisionError`. Outra expressão.
    - `mavproxy_881`: rótulo `self.last_gap_send = None`, `TypeError`; o pipeline apontou
      `self.read_gap_times[g]` e levantou `KeyError`. Outra expressão.
    - `pymodbus_1738`: rótulo `struct.unpack(">BB", ...)`, `struct.error`; o pipeline apontou `int(buffer[7])` e
      levantou `IndexError`. Outra expressão.
    - `pymodbus_2980`: rótulo `byte_count = int(data[0])`, `struct.error`; o pipeline apontou **a mesma
      expressão** e levantou `IndexError`. É o único com a mesma expressão.
  - **Leitura honesta (assistente):** em 4 dos 5 a expressão é outra, então a regra não foi estrita demais só
    pelo nome da exceção: o pipeline achou outra falha na mesma função. Só no `pymodbus_2980` o critério por
    nome de exceção pode ter recusado a mesma falha. **Não se sabe** se as outras são defeitos reais
    diferentes (a conferir no código e no PR).
  - **Também a conferir:** dos 8 confirmados pelo ESBMC, o artigo cita 4 sólidos (`gpiozero_716`, `gps_60`,
    `paho_118`, `simpleio_43`) e 2 frágeis (`pymodbus_2921`, `blinka_434`). Faltam `dronekit_890` e `gps_126`:
    não achei em qual critério da Tabela IV (escondida com `\iffalse`) eles falham.
  - **Fernanda disse (07/12):** "tem que falar no artigo que o método de contagem tem que ser ajustado por
    causa dessas coisas". Vai como frase de limitação no artigo (ameaças à validade); o ajuste em si é da quali.
  - **A fazer (fase 1, sem LLM):** para cada um dos 5 (e os 3 `OTHER_FAILURE`), ler o código e o PR do gabarito e
    anotar: é o mesmo defeito do gabarito com outra exceção, é outro defeito real, ou é artefato do
    *harness*? Só depois decidir se o critério foi estrito e como dizer isso no texto.
- **Decisão de Fernanda:** como reescrever a frase no artigo; se a regra do nome entra nas ameaças.

#### Para o texto (fase 6)

- O artigo usa o ESBMC 8.3.0 como verificador de C. Na comparação com o FM-Agent, o critério de
  bug real é a revisão manual dos próprios autores (§IV-C), e eles escrevem que falta gabarito
  (§IV-F). O artigo não mede alarme falso em versões corrigidas. Fica para Fernanda decidir se e
  como isso entra no posicionamento.
- Lucas Cordeiro é coautor. Dúvidas sobre detalhes que o PDF não dá (o limite de "função pequena",
  por exemplo) podem ir direto a ele. O código deles está em
  `https://github.com/agentic-prover/aprover/tree/paper-artifacts`, link do próprio PDF. A leitura
  do código está nos itens 7 a 11.

## Uso de IA

Claude Code reorganizou em 28/11/2026 o plano de 24/11 e os itens acrescentados no mesmo dia, a
partir da leitura do artigo *Agentic Model Checking* e de partes do código dele, e da conferência no
pipeline. As frases atribuídas a Fernanda vêm da conversa. A divisão em quatro frentes, a troca da
fase 4, a ordem dos degraus, as datas e as regras novas são propostas do assistente. A aprovação é de
Fernanda.

Do plano de 24/11, juntado aqui:

Claude Code redigiu este plano a partir das medições de 24/11 e das decisões de Fernanda na
conversa. As datas e a ordem das fases são proposta do assistente. A aprovação é de Fernanda.

Em 28/11/2026, Claude Code leu o PDF do *Agentic Model Checking*, conferiu cada item no código do
pipeline e escreveu a seção "Ajustes a partir do Agentic Model Checking". A ligação entre o artigo e
este projeto, e as propostas, são interpretação do assistente. Os mesmos dados da versão 2 foram
corrigidos na citação em `docs/literatura/trabalhos_relacionados_2026-10-16.md` e na seção 8 do desenho.
No mesmo dia, leu partes do código do repositório do artigo e escreveu os itens 7 a 11, depois de
conferir no pipeline o que já existe. Não rodou nenhum dos dois códigos.

Ainda em 28/11, Claude Code escreveu os itens 17 a 23 a partir da conversa sobre a Discussão do artigo
PGENE601 e dos comentários do orientador. As frases atribuídas a Fernanda estão entre aspas; contagens,
agrupamentos e propostas são do assistente.

Em 01/12/2026, Claude Code escreveu o item 26 a partir da fala de Fernanda sobre o slide 14, e
acrescentou nele a tabela de issues e as melhorias do pipeline. Buscou issues no GitHub do ESBMC e
leu `RELATORIO_BUGS.md` da rodada de 16/11. Depois, a pedido de Fernanda, compilou o ESBMC do master,
rodou os programas de teste gravados dos 20 casos com ele e com o de `de72a905`, e apagou o build
antigo (`~/esbmc-de72a905`). O agrupamento e as propostas são do assistente e a decisão é de Fernanda.

Em 29/11/2026, Claude Code acrescentou a seção 2.1, o item 25, o ajuste na medida 6 e a decisão 9, a
partir da tabela trazida por Fernanda. A tabela e a frase entre aspas são dela; a ligação com as
medidas, os fatos listados sobre soundness e as propostas são do assistente.

Em 07/12/2026, Claude Code escreveu o item 28 e a decisão 11 a partir da fala de Fernanda sobre a AST. Leu os
relatórios das rodadas r1 a r3, o código de `verify/grounding.py` e `verify/astutil.py`, e rodou `locate` e
`expression_nodes` em 4 casos. A medição e a correção da própria explicação do assistente estão no item; a
decisão é de Fernanda.

Em 07/12/2026, Claude Code escreveu também o item 29 e a decisão 12. Rodou `struct.error` no CPython e leu os
relatórios r1 a r3. O achado é que o artigo explica os 5 casos por um nome que o relatório não registra; a
decisão é de Fernanda.
