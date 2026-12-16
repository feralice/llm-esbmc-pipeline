# Plano até a qualificação, versão 3 (08/12/2026)

Estado: **proposta do assistente, aguardando Fernanda e o orientador.** É o único plano da quali.

Os outros dois arquivos:

- `IDEIAS_EVOLUCAO.md`: a lista do que dá para fazer com o pipeline, para escolher com o orientador o que
  entra na quali.
- `PLANO_QUALI_anexo_ate_2026-12-08.md`: a versão longa deste plano até 08/12, com os itens 1 a 29, as
  medições e o roteiro de leitura. Nada foi apagado; quando este plano ou a lista citam "item N", o detalhe
  está lá.

## 1. Prazos (ditos por Fernanda)

- Experimentos até **31/01/2027**; fevereiro só para a escrita (28/11).
- Qualificar **até março, no máximo**; abril é o limite do programa (08/12).

## 2. A pergunta central

_Fernanda escreve aqui, com as palavras dela, a frase que quer que a banca lembre._

> **Estrutura escolhida por Fernanda em 10/12 ("gostei da A e B; a C vira sub-pergunta").** A redação das três é
> sugestão do assistente, a partir das frases dela; ela pode reescrever.
> - **Pergunta central (A):** a verificação com o ESBMC tira os falsos positivos da LLM sem perder os bugs reais?
> - **Resultado descritivo (B):** de cada 100 bugs reais, quantos a LLM acha, quantos o ESBMC aceita e confirma, e
>   em que etapa o pipeline perde os outros?
> - **Sub-pergunta (C):** qual jeito de passar o código ao ESBMC confirma mais bugs reais sem esconder bug?
>
> - **Falso positivo, nas palavras dela (10/12):** "que a LLM diz que é bug mas na real não é". Para medir, a
>   sugestão do assistente é usar a versão corrigida do bug: o que o pipeline confirma ali, na mesma função e na
>   mesma linha que o conserto mudou, é falso positivo. A versão com bug só serve de apoio (uma hipótese em outra
>   linha pode ser um bug real sem rótulo).
>
> - **Segundo ganho da verificação, nas palavras dela (10/12):** "também ajuda a verificar formalmente algo pra ter
>   mais certeza". Proposta do assistente para medir: a **precisão do que o pipeline confirma** (confirmado e
>   reproduzido no CPython com uma entrada concreta) contra a **precisão da LLM sozinha** (no piloto, 24% a 33%
>   das hipóteses na linha do bug). Cuidado ao escrever: o ESBMC confirma com uma entrada que quebra o código, o
>   que é forte; mas "seguro" vale só até o limite de laços e de tempo, não é prova.
>   **Fernanda concordou (10/12: "isso isso"):** a certeza vale para o que foi confirmado; "seguro" não é prova, e a
>   quali precisa dizer isso como limite do método.
>
> - **Literatura que sustenta a pergunta A, dita por Fernanda (10/12):** "temos o EVA e estudos de LLM + verificação
>   formal". Conferido em `leituras_recomendadas.md` §7: o EVA traduz Python para C e roda o ESBMC (23 programas
>   curtos com bug plantado, todos detectados); FalseCrashReducer reduz falso positivo de harness. Cuidado do
>   assistente: serve de contexto, não de controle numérico (conjunto e caminho diferentes). O controle da
>   pergunta A é "LLM sozinha, sem o ESBMC", no conjunto dela (a confirmar com ela).
>
> - **Controle da pergunta A (10/12): decisão do assistente, a pedido de Fernanda ("não sei, me ajude, use as skills
>   científicas"); ela pode mudar.** (1) "LLM sozinha": todas as hipóteses da LLM valendo, sem o ESBMC; (2) as duas
>   colunas saem da mesma rodada da LLM, então a comparação é pareada bug a bug e a única diferença é o ESBMC;
>   (3) a versão corrigida é o controle negativo; (4) a base repetida 3 vezes é o controle do ruído. Risco a
>   dizer no texto: "LLM entrega tudo" é um controle fraco; um segundo controle (a LLM escolhe só a suspeita
>   principal por função, ligado à B21) fica como extensão.
>
> Rascunho dela, dito em 10/12 (ainda não é a frase final): "um pipeline que acha bugs e usa verificação
> para confirmar e tirar falsos positivos; mas está difícil jogar o código direto para o ESBMC, por isso ela está
> lendo os artigos (Evident e outros) e quer ajuda para adaptar".

## 3. O que vai para a quali

_A decidir com o orientador, a partir da parte A de `IDEIAS_EVOLUCAO.md`._

- Estudo principal (**Fernanda, 10/12: "quero tudo junto"**; desenho do assistente, a confirmar): no BugsInPy com os
  47, onde o pipeline perde bugs, e qual jeito de detectar e de montar o programa para o ESBMC perde menos
  (A1 + B22 + B23).
- Estudo secundário: resultado errado (A2), começando pelos 7 `assert` dela.
- Melhorias do pipeline necessárias para eles (parte B):
- Já decidido por Fernanda: o trabalho não fica só em bug de exceção (28/11; ideia A2).

### Experimento 1 (rascunho, 11/12): custo e tempo por conjunto de 100 bugs

Estimativa do assistente, não é decisão. Base: rodada dos 47 de 16/11 (560 chamadas; 11,4 milhões de tokens, sendo 2,0
de detecção e 9,4 de síntese; "equivalente a US$ 42 pela assinatura", não dinheiro pago por token) e o piloto de 08 e
09/12 (uma variante de detecção nos 48 bugs: 54 chamadas, 1,9 milhão de tokens, 17 minutos). Regra de três por bug, então
o erro é grande: o pipeline mudou desde 16/11 e o braço do agente ainda não tem custo medido.

| Uma execução em 100 bugs | Tokens | "US$ equivalente" | Tempo |
|---|---|---|---|
| Só detecção (uma variante de prompt) | cerca de 4 milhões | cerca de 16 | cerca de 35 min |
| Pipeline inteiro (detecção, síntese e ESBMC) | cerca de 24 milhões | cerca de 89 | não medido nas rodadas de 16/11 que li |

Exemplo de desenho (a pergunta A com controle e ruído): base inteira repetida 3 vezes (cerca de 270), 4 variantes só de
detecção (cerca de 64) e 2 jeitos de montar o programa em rodada inteira (cerca de 178): **cerca de US$ 510
equivalentes, uns 130 milhões de tokens**, em um conjunto de 100 bugs. O limite real é a cota da assinatura (5 horas e
semanal), que eu não sei converter em dólares: em 09/12 ela esgotou duas vezes durante as rodadas do piloto.

### Experimentos 2 a 4 (rascunho do assistente, 11/12; a pergunta de cada um é de Fernanda e está em branco)

| Campo | Exp. 2: montagem (sub-pergunta C) | Exp. 3: resultado errado (A2) | Exp. 4: scans (A5, B14, B5) |
|---|---|---|---|
| Pergunta | ______ (sua) | ______ (sua) | ______ (sua) |
| Conjunto | o mesmo do exp. 1 (BugsInPy + os 47; teste final a decidir com o orientador) | 7 `assert` seus; 21 pares do QuixBugs do SV-COMP; bugs de resultado errado do BugsInPy | repositórios reais sem gabarito (CPS, Amazon e novos) |
| Comparação | motor de regras, agente e escada (B3), com as mesmas hipóteses de detecção | propriedade escrita pela LLM contra a escrita por pessoa | conferência manual contra conferência automática (B5) |
| Medida | confirmados; aceitos pelo ESBMC; "seguros com entrada estreitada" (B23); falsos positivos na versão corrigida | a propriedade acusa a versão com bug e passa a corrigida | achados aceitos sobre enviados; tempo da conferência; custo por mil linhas |
| Controle | mesma detecção para todos os braços; base repetida 3 vezes (ruído) | versão corrigida; "ESBMC sozinho" (hoje 9 de 42 decididos, 9 certos, 30 s) | sem gabarito: não mede bug perdido |
| Custo e tempo | braço do agente sem custo medido; motor: ver exp. 1 | baixo nos 7; a estimar nos 21 pares | scans novos são pagos; o que já rodou é de graça de reler |
| Risco principal | agente esconde bug ao estreitar a entrada | propriedade copia o próprio bug; QuixBugs pode estar memorizado | só uma pessoa confere, sem segundo avaliador |

## 4. Calendário de 08/12 a 31/03

Proposta do assistente. As semanas de dezembro valem para qualquer estudo escolhido; de janeiro em diante,
o conteúdo depende da seção 3.

| Semana | O que fazer | Entrega |
|---|---|---|
| 08 a 14/12 | ler `IDEIAS_EVOLUCAO.md` e marcar a primeira opinião; conversar com o orientador; sem LLM: decidir a regra de contagem (itens 27 e 29) | seções 2 e 3 preenchidas |
| 15 a 21/12 | melhorias da parte B que o estudo escolhido pede; escrever a regra de escolha do conjunto de teste **antes** de juntar os casos | regra do conjunto escrita |
| 22/12 a 04/01 | pausa (Natal e Ano Novo); se der vontade, só juntar casos do conjunto de teste | — |
| 05 a 11/01 | rodada de desenvolvimento (paga, com estimativa e autorização) | primeiro resultado |
| 12 a 18/01 | estudo secundário, ou ajuste do principal | segundo resultado |
| 19 a 25/01 | rodada final no conjunto que o pipeline nunca viu, uma vez (paga) | número da quali |
| 26 a 31/01 | folga: repetir o que falhou; auditar todos os números com o script | **fim dos experimentos** |
| 01 a 07/02 | escrever o método | rascunho |
| 08 a 14/02 | escrever os trabalhos relacionados | rascunho |
| 15 a 21/02 | escrever os resultados e as ameaças à validade; versão para o orientador perto de 20/02 | versão completa |
| 22 a 28/02 | ajustes do orientador, cronograma até a defesa, slides | **tudo pronto** |
| março | ensaio e qualificação | **qualificação** |
| abril | reserva | — |

**Estado em 11/12 (conferido nos arquivos):** a seção 2 tem a pergunta A/B/C em rascunho dela; a seção 3 tem estudo
principal e secundário (desenho do assistente, "tudo junto" dela); a regra de contagem (B13) já tem script com três
níveis, falta decidir qual é a oficial; o conjunto de teste, a versão do ESBMC (a release oficial v8.8 virou o padrão
em 11/12) e a data da quali dependem do orientador (reunião de 14/12).

**Proposta v4 para janeiro, só vale se o orientador concordar (sugestão do assistente):**

| Semana | Conteúdo proposto |
|---|---|
| 05 a 11/01 | experimento 1, rodada de desenvolvimento: base 3 vezes e as variantes de detecção (uma mudança por vez, B20) |
| 12 a 18/01 | experimento da montagem (sub-pergunta C: motor, agente, escada, B4 e B23) e a A2 pequena (7 `assert` e QuixBugs do SV-COMP) |
| 19 a 25/01 | rodada final no conjunto que o pipeline nunca viu, uma vez; scans (A5, B14) só se sobrar cota |
| 26 a 31/01 | folga, repetição do que falhou e auditoria dos números com `scripts/auditar_rodada.py` |

Se atrasar: corta o estudo secundário primeiro. Fevereiro não recebe experimento novo; o que não fechar até
31/01 entra no texto como trabalho em andamento.

## 5. Regras que valem sempre

- Número só entra em slide ou texto depois de auditado (Fernanda, 01/12).
- Rodada paga só com estimativa de custo e autorização de Fernanda.
- Toda rodada registrada em `docs/experimentos/README.md`.
- Toda melhoria nova vai para `IDEIAS_EVOLUCAO.md`; só passa para este plano quando for escolhida.
- Nada de commit sem pedido.

## 6. Decisões que travam o calendário

1. **Estudo principal e secundário** (com o orientador; até 14/12).
2. **Qual ESBMC usar daqui em diante** (decisão A no anexo): o 8.8.0 exige refazer a faixa de ruído (cerca de
   US$ 125).
3. **Regra de contagem dos confirmados** (itens 27 e 29).
4. **Conjunto de teste final**, que o pipeline nunca viu.
5. **Data da qualificação** (com o orientador).

## Uso de IA

Claude Code reduziu o plano em 08/12/2026, a pedido de Fernanda ("um doc de várias coisas que dá pra
evoluir e um pra quali"). A versão longa foi copiada sem mudança para `PLANO_QUALI_anexo_ate_2026-12-08.md`.
Os prazos da seção 1 e as frases marcadas são de Fernanda; o calendário, a ordem das decisões e as regras
reescritas são propostas do assistente.
