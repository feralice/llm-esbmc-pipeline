# Desenho: medir qual arquitetura faz LLM + ESBMC render mais (24/11/2026)

Documento de trabalho. Estado: **aguardando aprovação de Fernanda**. Nada foi implementado.

## 1. Por que este documento existe

Nos 7 scans em repositórios da Amazon/AWS (rodada de 22/11), de 234 hipóteses da LLM só 43 (18%)
receberam um veredito do ESBMC. Fernanda desconfiou da forma como o harness é montado. A medição
de 24/11, sem LLM, mostrou onde cada hipótese para:

| Destino das 234 hipóteses | Qtd |
|---|---|
| ESBMC deu veredito | 43 |
| ESBMC aceitou o programa mas não terminou (28 por tempo, 10 por limite de laço, 7 por falha interna) | 45 |
| Pipeline recusou antes de chamar o ESBMC | 29 |
| ESBMC rejeitou o programa na conversão | 117 |

Nas 117 rejeições, a origem do erro foi localizada trocando partes do programa por `pass`:

| Origem do erro | Qtd |
|---|---|
| Corpo da função alvo (código real) | 54 |
| Outra função real, copiada como dependência | 27 |
| Stubs gerados ou declarações de classe e módulo | 25 |
| Driver gerado (`_esbmc_main`) | 2 |
| Converte com o ESBMC atual, ou não testável | 9 |

Leitura: 81 de 117 são código real que o ESBMC não aceita, quase sempre porque ele não consegue
saber o tipo de um valor. O harness gerado responde por no máximo 27.

Limite desta medição: ela conta aceitação do programa, que é uma etapa do meio. Não diz quantos
bugs a mais seriam confirmados.

## 2. Objetivo

Aumentar o número de **bugs reais conhecidos confirmados** (LLM aponta, ESBMC acha a falha, CPython
reproduz na função real), sem aumentar confirmações falsas, e escolher a arquitetura por medição.

Fora do objetivo agora:
- mudar prompts de detecção (a medição não aponta gargalo neles);
- atacar os 45 casos de tempo e limite de laço (ficam em "Depois");
- mexer nas tags congeladas ou refazer números já usados na disciplina.

O que seria fracasso mesmo "funcionando": subir a aceitação do ESBMC às custas de confirmar falha
que não existe na função real.

## 3. As opções consideradas

**A. Verificação modular.** A função alvo vai intacta. As funções que ela chama, inclusive as do
próprio repositório, viram stub com tipo de retorno e valor qualquer. Hoje a dependência real é
copiada e basta uma linha não suportada nela para o ESBMC recusar tudo. Teto medido: 27 casos, mais
parte dos 25. Risco: perde defeito que depende da interação entre funções e gera valor de stub
impossível.

**B. Recorte até a expressão suspeita.** Do corpo da função alvo fica só o que a expressão suspeita
usa (as atribuições de que ela depende e os `if`/`for` em volta), mais reescritas que só acrescentam
anotação de tipo. Ataca os 54 casos do corpo real. Teto não medido; as 3 mensagens de erro mais
comuns somam 22. Risco: o que se verifica deixa de ser a função inteira.

**C. Avaliação.** Não é uma terceira arquitetura: é a régua que mede A e B. Inclui o funil por
etapa, a taxa sobre o subconjunto que o ESBMC aceita e um controle em programas pequenos
(HumanEval/MBPP), para mostrar se o pipeline funciona quando o ESBMC aceita o código.

**D. Anotações de tipo propostas pela LLM, conferidas pelo ESBMC** (opção acrescentada depois da
busca de literatura, seção 8). A causa mais comum de rejeição é o ESBMC não saber o tipo de um
valor. A LLM propõe anotações para variáveis locais da função alvo; o programa anotado volta ao
ESBMC; se ele recusar, a mensagem de erro volta à LLM (propor, conferir, consertar). Só entram
anotações: nenhuma instrução é alterada. Ataca os mesmos 54 casos de B sem cortar código. Risco:
anotação errada muda o que o ESBMC verifica; a reexecução da função real no CPython continua
sendo a guarda. Custa chamadas de LLM.

**Escolha proposta (do assistente, a confirmar):** não escolher entre A e B no escuro. Montar as
duas como degraus de uma escada e medir quanto cada degrau acrescenta.

## 4. Desenho: escada de níveis

Cada hipótese tenta os níveis em ordem e para no primeiro em que o ESBMC aceita o programa:

| Nível | O que vai para o ESBMC | Afirmação que sustenta |
|---|---|---|
| 0 (atual) | função alvo e dependências reais, sem mudança | mais forte |
| 1 (A) | função alvo sem mudança, chamadas viram stub | função alvo verificada isolada |
| 2 (D) | função alvo com anotações de tipo acrescentadas | função alvo verificada isolada, com tipos supostos |
| 3 (B) | recorte da função alvo até a expressão suspeita | trecho verificado |

Regras que não mudam em nenhum nível:
- `CONFIRMED` continua exigindo a mesma exceção, na linha da hipótese, na reexecução da **função
  real inteira** no CPython. É isso que protege contra confirmação falsa nos níveis 1 e 2.
- Cada resultado grava em que nível foi obtido. O relatório separa os confirmados por nível.
- Os níveis 1 e 2 ficam atrás de opção de linha de comando, desligados por padrão. O comportamento
  congelado não muda.

## 5. Como medir (a parte que decide)

### 5.1 Braços

Mesmas hipóteses em todos (detecção reaproveitada do checkpoint, sem chamar a LLM de novo para
detectar): `base` (nível 0), `base+A`, `base+A+D`, `base+A+B`, `base+A+D+B`. Cada braço acrescenta
um degrau, para ver quanto cada um soma e quanto custa.

Fixos em todos os braços: binário do ESBMC (master atualizado e anotado em `ESBMC_VERSOES.md`),
modelo, perfil `congelado`, lições automáticas desligadas, limite de tempo e de laço.

### 5.2 Conjuntos

| Papel | Conjunto | Para quê |
|---|---|---|
| Desenvolvimento | as 234 hipóteses dos scans Amazon | construir A e B; mede só aceitação, sem custo de LLM onde der |
| Teste | os três conjuntos rotulados abaixo, versão com bug | bugs confirmados na função certa |
| Teste de alarme falso | os mesmos bugs, versão corrigida | toda confirmação aqui é falsa |
| Controle | amostra de HumanEval/MBPP com defeito | o pipeline rende onde o ESBMC aceita o código? |

Conjuntos rotulados do repositório (conferido em 24/11: nenhum bug se repete entre eles, e todos
têm a versão corrigida):

| Conjunto | Pasta | Bugs | Tipo de falha |
|---|---|---|---|
| V2 (BugsInPy e PRs) | `dataset/bugs_reais` | 289, de 41 projetos | 176 resultado errado, 60 exceção local, 25 exceção modelável, 24 exceção não modelável, 4 incertos |
| Disciplina | `dataset/disciplina_pgene601` | 47, de 21 projetos | 39 exceção local, 8 exceção modelável |
| Bugs novos de 17/11 | `dataset/bugs_novos_2026-11-17` | 14, de 11 projetos | ainda sem rótulo de tipo de falha; 3 pendentes |

Proposta de uso (a confirmar):
- **Teste principal: 146 bugs** = os 85 do V2 com exceção local ou modelável, os 47 e os 14. São os
  bugs que terminam em exceção, o tipo de falha que o ESBMC consegue apontar.
- **Os 14 de 17/11 relatados também em separado**: são os mais novos e os menos usados para ajustar
  o pipeline, então valem como o teste mais limpo, apesar de poucos.
- **Os 176 de resultado errado ficam de fora desta comparação**: não levantam exceção, e sem uma
  propriedade escrita o ESBMC não tem o que violar. Entram no texto como limite declarado.

**Ajuste e teste (decisão de Fernanda em 24/11).** O dataset inteiro que está no repositório serve
para ajustar o pipeline; não se reserva parte lacrada. O teste final será feito depois, em bugs
novos que ainda serão coletados e que não terão sido vistos durante o ajuste.

Consequências, para não esquecer:
- os números medidos no dataset atual são **de desenvolvimento** e assim devem ser chamados em
  qualquer texto. Eles servem para comparar os braços entre si, não para afirmar desempenho;
- a regra da seção 5.4 escolhe o braço com os números de desenvolvimento; a afirmação de desempenho
  na qualificação sai da rodada nos bugs novos;
- os bugs novos precisam ser coletados com a regra de inclusão escrita antes, e rodados uma vez.

### 5.3 Medidas, na ordem em que serão relatadas

1. Bugs conhecidos confirmados na função certa (regra de `REGRA_DE_ACERTO_2026-11-14.md`).
2. Confirmações na versão corrigida (alarme falso).
3. Hipóteses com veredito do ESBMC.
4. Programas aceitos na conversão.
5. Custo: tokens e segundos por hipótese.

### 5.4 Regra de decisão, fixada antes de rodar

- O ruído entre duas repetições iguais (r1 e r2 do braço `base`) é a régua. Diferença menor que
  esse ruído não conta como ganho.
- Um braço é adotado se confirma mais bugs conhecidos que `base`, acima do ruído, **e** não
  aumenta as confirmações na versão corrigida.
- Empate entre braços: fica o que muda menos o código (A, depois D, depois B).
- Se nenhum braço passar: o resultado é esse, e o texto da qualificação relata o funil e os limites
  do ESBMC como achado.

Com 47 bugs a amostra é pequena. O relatório mostra, bug a bug, quais mudaram de lado entre os
braços, em vez de só a taxa.

### 5.5 Etapas, da mais barata para a mais cara

| Etapa | O que faz | Custo de LLM |
|---|---|---|
| 0 | Literatura: primeira busca feita em 24/11 (seção 8). Falta ler os artigos por inteiro, buscar fatiamento de programa e prompts de detecção, e achar o trabalho de HumanEval/MBPP | baixo |
| 1 | Guardar no repositório a medição de 24/11 como script, com teste | nenhum |
| 2 | Protótipo de A e de B medido nas 117 rejeições (só aceitação), sem LLM. Protótipo de D numa amostra pequena delas | baixo, só em D: estimar antes |
| 3 | Parar e decidir com Fernanda se vale seguir, com os números da etapa 2 | nenhum |
| 4 | Implementar com testes os níveis que passaram | nenhum |
| 5 | Rodar os braços no teste principal (com bug e corrigidos) | **pago: estimar e pedir autorização antes** |
| 6 | Controle em HumanEval/MBPP | **pago: idem** |
| 7 | Registrar em `docs/experimentos/README.md` e decidir pela regra da seção 5.4 | nenhum |

## 6. Decisões em aberto, de Fernanda

1. Onde o trabalho fica: branch nova ou a atual com as opções desligadas por padrão.
2. Se o teste principal fica nos 146 bugs de exceção propostos na seção 5.2, ou outro recorte. A
   rodada paga fica cerca de três vezes maior que só com os 47; a estimativa de custo vem antes.
3. Qual artigo do grupo de HumanEval/MBPP serve de referência para o controle (falta o link).

## 7. Depois (fora deste desenho)

- Casos de tempo esgotado e limite de laço (45 de 234).
- Revisão dos prompts.
- Abrir issue no ESBMC para as mensagens sem contorno que preserve o comportamento.

## 8. Base na literatura (busca de 24/11/2026)

Título, autores e data conferidos na fonte indicada; o que cada um sustenta vem do resumo, não da
leitura do artigo inteiro. Ler antes de citar em texto de qualificação.

| Trabalho | Conferido em | O que o resumo diz que interessa aqui |
|---|---|---|
| Sun, Liu, Alqasimi, Cordeiro, Kroening e Xue. *Agentic Model Checking*. arXiv:2605.21434, versão 2 de 25/11/2026 (o comentário do arXiv diz "Camera-ready version for ICSE 2027"; a versão 1, de 20/05/2026, tinha quatro autores). Lido por inteiro pelo Claude Code em 28/11; o que muda no plano está em `docs/projeto/PLANO_QUALI_2026-11-28.md`, anexo, seção "Ajustes a partir do Agentic Model Checking" | API do arXiv e PDF da versão 2 | LLM propõe e o verificador limitado (CBMC, ESBMC 8.3.0, Kani) decide. Cada função é verificada isolada, com as chamadas trocadas por stubs restritos por pós-condição. Contraexemplo não é tratado como bug: passa por alcance, viabilidade da chamada, reexecução dinâmica e auditoria de realismo. Especificação inferida a partir dos chamadores. Sustenta a opção A e o desenho geral já usado aqui |
| Ramos e Engler. *Under-Constrained Symbolic Execution: Correctness Checking for Real Code*. USENIX Security 2015 | página da USENIX | Analisar uma função sozinha, sem o programa inteiro, aceitando entradas além das que os chamadores passam. Sustenta a opção A e explica de onde vem o alarme falso dela |
| Bharti, Jha, Kumar e Jalote. *Automated Type Annotation in Python Using Large Language Models*. arXiv:2508.00422, 01/08/2025 | API do arXiv | LLM propõe anotações, o Mypy confere e o erro volta para conserto. Sustenta a forma da opção D, com o ESBMC no lugar do Mypy |
| Oh, Pradel e Oh. *Prompt Less, Infer More: Static Analysis-Guided LLM Type Annotation for Python*. arXiv:2610.41617, 30/10/2026 | API do arXiv | Resolver por análise estática o tipo que der e chamar a LLM só no resto, com menos custo. Indica como baratear a opção D |
| Venkatesh, Sunil, Sabu, Mir, Reis e Bodden. *An Empirical Study of Large Language Models for Type and Call Graph Analysis in Python and JavaScript*. arXiv:2410.00603, 01/10/2024 | API do arXiv | Estudo de LLMs em inferência de tipo para Python. Resumo não lido nesta busca: falta conferir o que sustenta |

| Shahandashti, Mohajer, Belle, Wang e Hemmati. *Program Slicing in the Era of Large Language Models*. arXiv:2409.12369, 19/09/2024 | API do arXiv | LLMs fazendo fatiamento de programa em Java: o melhor modelo fica perto de 60% e os autores concluem que ainda não é razoável. Indica fazer o recorte da opção B por algoritmo sobre a AST, não pela LLM |
| Maaz, DeVoe, Hatfield-Dodds e Carlini. *Agentic Property-Based Testing: Finding Bugs Across the Python Ecosystem*. arXiv:2510.09907, 10/10/2025 | API do arXiv | Agente LLM infere propriedades e escreve testes de propriedade em 100 pacotes Python; 56% dos relatórios eram bugs válidos após revisão manual. Comparação para os scans em repositórios reais, com teste no lugar de verificação formal |

As sete referências desta seção foram acrescentadas à planilha de fichamento de Fernanda em
24/11/2026 (linhas 58 a 64 da aba "Fichamento"), a pedido dela.

Não encontrado: o trabalho que relata 268 falhas em 383 casos de HumanEval/MBPP com o ESBMC-Python.
Não está nos dois PDFs da raiz do repositório nem no artigo de Shivaji, Havelund, Lobakhina,
Cordeiro e Pinto (*LLM-Assisted Translation and Bounded Model Checking of Python Code*). Falta o link.

Não encontrado também: trabalho que use anotações de tipo inferidas por LLM como entrada de um
verificador formal de Python. Foi uma busca só; ausência de resultado não prova que não existe.

## Uso de IA

Claude Code fez as medições de 24/11, redigiu este desenho e propôs a escada de níveis e a regra de
decisão. A escolha do caminho e a aprovação são de Fernanda. A busca de literatura da seção 8 foi
feita pelo Claude Code, que propôs a opção D a partir dela; os artigos não foram lidos por inteiro
por ninguém ainda.
