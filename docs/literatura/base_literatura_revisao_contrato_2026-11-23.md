# Base na literatura: revisão de contrato dos achados e prompt de detecção

Nota de trabalho (23/11/2026). Dois artigos de 2025 e dois de 2024 foram conferidos na fonte (existência, autores,
ano e resumo). **Só os resumos foram lidos**, não os textos completos. As referências estão em
`docs/literatura/referencias_candidatas_2026-11-23.bib`.

## O que a literatura sustenta

Todos os quatro trabalhos combinam uma análise que levanta alarmes com um modelo de linguagem que decide se o alarme
é real, usando contexto do programa:

- Li et al. (OOPSLA 2024, LLift) usam análise estática mais LLM para achar uso de variável não inicializada no kernel
  do Linux.
- Li, Dutta e Naik (ICLR 2025, IRIS) usam LLM para inferir especificações e para a "análise contextual" dos
  achados, reduzindo alarmes falsos em relação ao CodeQL (diferença de 5 pontos percentuais na taxa de descoberta falsa).
- Du et al. (2025, LLM4PFA) usam agentes LLM e um solver SMT para decidir se o caminho de um alarme é viável.
  Reportam filtrar de 72% a 96% dos falsos positivos e perder 3 de 45 defeitos reais.
- Iranmanesh et al. (2025, ZeroFalse) levam a saída do analisador, com trilha de fluxo e conhecimento da classe do
  defeito, para um LLM julgar. Reportam F1 de 0,912 no OWASP Java Benchmark.

**Uso no nosso pipeline.** A revisão de contrato dos `CONFIRMED` segue a mesma ideia geral (o verificador levanta o
alarme, o LLM julga se um programa real chega ali). O resultado do LLM4PFA mostra que esse filtro tem custo em
recall, o que é o que medimos na revisão: a primeira versão perdia 4 de 8 defeitos reais conhecidos.

## O que não está sustentado

- Os quatro trabalhos tratam de vulnerabilidades de segurança em Java e C (kernel), com alarmes de analisadores
  estáticos. O nosso caso é Python, defeitos de robustez, e alarmes de um verificador de modelos. Os números deles
  não se transferem.
- **Nenhum resumo lido trata de deixar o LLM de detecção responder "sem problema" como saída normal** (a variante A23).
  A A23 é decisão nossa. Há dois alertas na literatura:
  - Alexopoulos et al. (2026) estudam o efeito de enquadramento: a forma como a tarefa é apresentada pode
    sobrepor o conteúdo do código no julgamento de LLMs sobre vulnerabilidades. O resumo diz que o efeito é
    sistemático e amplo (6 LLMs, 5 condições). A busca na web trouxe um número ("enquadrar como sem bug derruba a
    detecção de 16% a 93%"), que **não está no resumo e não foi conferido**; só vale se for lido no texto completo.
    Isso pede cuidado: um prompt que diz "nenhum achado é válido; na dúvida, não reporte" pode reduzir o recall.
  - Ullah et al. (S&P 2024) mostram que os LLMs dão respostas não determinísticas e erram em 26% e 17% dos casos ao
    mudar só nomes de função ou variável ou ao acrescentar funções de biblioteca (resumo conferido). Uma única rodada
    por função, como a nossa, é sensível a isso.
  Por isso a A23 só seria adotada se o recall nos 47 bugs conhecidos não caísse. A medição de 23/11/2026 mostrou queda de 47 para 33 das 49 funções com hipótese (e de 22 para 3 das 40 funções do PyAthena), coerente com o alerta; a A23 não foi adotada (ver o registro da rodada).
- Não verifiquei se há trabalho sobre o critério "caso de borda de dado externo conta como alcançável", que foi
  ajustado a partir de 8 casos nossos.

## Declaração de uso de IA

Claude Code fez a busca, rodou a verificação de citações e conferiu os resumos na API do arXiv. A escolha dos
trabalhos a citar e a interpretação são de Fernanda e precisam de leitura dos textos completos.

## Artigo adicional: Model-Bench (23/11/2026)

Chen, Cao, Wu, Xu e Cheung (2026), *Can Large Language Models Model Programs Formally?*, arXiv 2604.01851. A referência
existe no arXiv (conferida com a ferramenta de citações) e o texto completo foi lido (21 páginas).

**O que o artigo faz.** Pede a um modelo de linguagem que escreva um modelo TLA+ de cada programa Python (400 programas de
HumanEval, MBPP e LiveCodeBench) e verifica com o TLC. Mede se o modelo roda (Runnable@k) e quanto dos estados se parece
com um modelo de referência escrito à mão. Melhor resultado: 66,25% rodam e 49,55% de similaridade de estados. Sobre os
fatores: o prompt com exemplos melhora muito (17,6 pontos de Runnable@1 em média); reescrever o programa como máquina de
estados (grafo de fluxo de controle) aumenta a similaridade, mas reduz um pouco os modelos que rodam; programas com mais
complexidade ciclomática, laços aninhados e variáveis falham mais.

**O que serve para o nosso pipeline.**
- *Para o texto (revisão da literatura).* Dá respaldo à nossa escolha de não pedir à LLM que escreva o modelo formal: só
  pedimos tipos em JSON, e o harness é montado por código e verificado pelo ESBMC, que lê o Python direto. Com o modelo
  escrito pela LLM, o melhor caso do artigo roda em dois terços e parece com a referência em metade dos estados. É outro
  formalismo (TLA+), outros modelos e programas curtos de benchmark, então não é comparação direta.
- *Dado nosso, medido.* O artigo diz que a complexidade do código prevê a dificuldade da modelagem. Nos nossos 6 scans
  (234 hipóteses cuja função foi localizada, 25 decididas pelo ESBMC), a taxa de hipóteses decididas cai com a
  complexidade: ciclomática 1 a 3: 19%; 4 a 7: 11%; 8 a 12: 3%; 13 ou mais: 0 de 25. Por linhas: até 10 linhas, 22%; mais de
  50, 0 de 20. Por variáveis locais: até 3, 16%; 13 ou mais, 0 de 13. É um padrão monótono, mas com poucos casos decididos,
  hipóteses não independentes e repositórios misturados; não é teste estatístico.
- *Não aplicável.* A transformação para máquina de estados, as métricas de similaridade de estados e a conversão de
  strings em arrays de números são específicas do TLA+/TLC.

**Uso possível, não implementado (decisão científica da autora):** incluir a complexidade da função na ordenação do scan,
para gastar mais chamadas em funções que o ESBMC consegue decidir. O custo é deslocar a seleção para funções mais simples.

**Uso de IA:** Claude Code baixou e leu o artigo e fez a contagem acima; a interpretação é da autora.
