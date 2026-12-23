# Plano: comparar prompts, contexto e modelos na detecção pela LLM (22/12/2026)

**Estado: ensaio feito e triagem na fila (22/12, 17h13), depois do "pode ir fazendo" de Fernanda.** O desenho é proposta do assistente. Fernanda aceitou "causa certa" como medida e pediu (22/12) que os
testes no BugsInPy também sirvam para ajustar o código do pipeline e abrir PRs no ESBMC-Python (seção 6.1).
O limite de alarme falso (5 pontos) e a escolha das versões finais ainda precisam da decisão dela.

## 1. O que já sabemos daqui

**Ruído.** O mesmo prompt (A1,A2), o mesmo Sonnet e os mesmos 50 bugs, três vezes (piloto de 08/12): de uma rodada
para outra, 5, 8 e 9 bugs mudam de resultado (média de 15%).

**A régua muda a conclusão.** Recontagem de 22/12 com `scripts/achados_llm.py`, que também conta os achados que
não foram ao ESBMC:

| Rodada do piloto (uma cada) | Função certa (50) | Linha certa (50) | Linha, régua antiga (48) |
|---|---|---|---|
| base, três vezes | 44, 44, 46 | 28, 29, 25 | 20, 23, 19 |
| nomes reais e docstring (A10,A17) | 40 | 25 | 21 |
| intenção primeiro (A10,A17,A15,A24) | 45 | 28 | 25 |
| resultado errado (A15) | 46 | 29 | 27 |

- Na régua antiga, A15 passava do ruído. Na nova, empata com a melhor rodada da base. **Não dá para dizer que A15
  ganhou.** As duas réguas também usam conjuntos um pouco diferentes (48 e 50 bugs).
- "Função certa" já está perto do teto (44 a 46 de 50) e qualquer achado na função conta. Sozinha, não separa prompts.

## 2. O que os estudos fizeram e o que tiramos deles

Baixei o texto completo no arXiv e li os trechos de método e resultado, não os artigos de ponta a ponta. **Fernanda
precisa ler antes de citar.** Vários são preprints. A coluna da direita é interpretação do assistente.

| Estudo | O que testaram e acharam | O que muda no nosso plano |
|---|---|---|
| [LLMs locais no BugsInPy](https://arxiv.org/abs/2604.23361), 2026, o mais parecido | 349 bugs, uma função por vez, 2 modelos pequenos, um prompt, uma rodada: 43% a 45%. O prompt **avisa que há um bug**; o acerto é por palavra-chave. Os autores pedem avaliação melhor, mais contexto e união de modelos | nós não avisamos que há bug, medimos a causa, repetimos e comparamos prompts. É a lacuna que o trabalho pode ocupar |
| [PROBE](https://arxiv.org/abs/2610.35987), 2026 | 2.457 bugs de 20 repositórios. Mais raciocínio subiu os bugs achados de 5,3% para 17,3% (GPT-5.6 Luna), com precisão igual: acha mais porque relata mais. Só 57% a 63% dos achados de uma rodada voltam em outra. O prompt de auditoria está publicado e supõe uma etapa seguinte que confirma | testar raciocínio; testar o prompt deles; relatar sempre bugs achados junto com número de achados; repetir |
| [SWR-Bench](https://arxiv.org/abs/2509.01494), 2025 | juntar várias revisões do mesmo modelo subiu o F1 em 43,67% no Gemini 2.5 Flash; acima de 5 rodadas o ganho diminui | testar a união de rodadas, até 5 |
| [Esforço e temperatura](https://arxiv.org/abs/2612.25263), 2026 | 107 bugs do BugsInPy, gerando testes: temperatura quase não importa, raciocínio importa. Comparam **com o mesmo gasto de tokens** e reamostram por bug | não testar temperatura; comparar raciocínio e repetição pelo mesmo gasto; usar a mesma estatística |
| [Differential Prompting](https://arxiv.org/abs/2304.11686), 2023 | o ChatGPT acertou a intenção de 91% dos programas com bug do QuixBugs; funciona melhor em programas com menos de 100 linhas | testar "intenção primeiro"; olhar o resultado por tamanho da função |
| [IntentMiner](https://arxiv.org/abs/2612.25449), 2026 | tirar a regra comparando funções parecidas achou mais bugs que pedir "ache todos os bugs"; o ganho continuou nos bugs posteriores ao corte do modelo | usar o prompt simples como base; separar o teste final pela data |
| [SWE-PRBench](https://arxiv.org/abs/2603.26130), 2026 | os 8 modelos pioraram ao receber mais contexto, mesmo com só 500 tokens a mais | contexto entra sozinho em um braço, para ver se ajuda ou atrapalha |
| [SecPRBench](https://arxiv.org/abs/2610.33509), 2026 | em 68% dos bugs perdidos, a LLM apontou o arquivo certo com outra explicação. O juiz primeiro escreve os critérios e depois avalia | "causa certa" como medida principal; juiz com critérios antes |
| [Juiz com rubrica](https://arxiv.org/abs/2511.10865), 2025 | pessoas com rubricas próprias quase não concordam (kappa de 0,19 a 0,39); com a mesma rubrica, 0,53 a 0,84 | uma rubrica por bug, revista por Fernanda antes de julgar |
| [Explicar e consertar](https://arxiv.org/abs/2611.39209), 2026 | pedir explicação e conserto aumentou em 5,4 pontos a rejeição de código correto | rodar também a versão corrigida |
| [Memorização](https://arxiv.org/abs/2411.13323), 2024 | BugsInPy mostrou menos sinal de vazamento que Defects4J, em modelos abertos | o risco é menor, mas não foi medido nos nossos modelos |
| [Diretrizes para estudos com LLM](https://arxiv.org/abs/2508.15503), 2025 | base de comparação, versão exata, validação humana, modelo aberto | lista de conferência |

Nas buscas feitas, não apareceu um estudo que compare prompts, contexto e raciocínio na **detecção** com o BugsInPy.
Falta uma busca sistemática para poder afirmar isso.

## 3. Perguntas propostas

1. O nosso prompt acha mais que um prompt simples e que o prompt publicado do PROBE?
2. Pedir a intenção da função primeiro ajuda?
3. Mostrar quem chama a função ajuda ou atrapalha?
4. Com o mesmo gasto, o que rende mais: raciocinar mais, repetir ou juntar Sonnet e Opus?

## 4. O que comparar

Cada versão muda uma coisa em relação à da coluna "contra". Todas no Sonnet 5.5 e no Opus 5.5.

| Versão | O que é | Contra | De onde vem |
|---|---|---|---|
| V0 | nosso prompt (A1,A2,A15), raciocínio `medium` | — | é o de hoje |
| V1 simples | "ache os bugs desta função", mesmo formato de resposta | V0 | base usada no IntentMiner e no PROBE |
| V2 publicado | instruções de auditoria do PROBE, adaptadas para uma função | V0 | PROBE, apêndice F.5.2 |
| V3 informação | V0 com nomes reais, docstring e comentários (A10,A17) | V0 | controle da V4 |
| V4 intenção | V3 escrevendo primeiro o que a função deveria fazer (A24) | V3 | Differential Prompting |
| V5 chamadores | V0 mais quem chama a função no arquivo (A12) | V0 | PROBE a favor, SWE-PRBench contra |
| V6 raciocínio | V0 com `xhigh` | V0 | PROBE; Esforço e temperatura |

- **União** (repetir o mesmo modelo, ou Sonnet + Opus): sai das rodadas repetidas da etapa 2.
- **"Requisito"** é só o que já estava no código. Mensagem do commit, issue e teste do conserto não entram: contam a
  resposta. Cerca de metade das funções tem docstring (141 de 288 antigas, 366 de 784 novas); V3 e V4 terão também o
  resultado só dessas.
- **Fora:** temperatura (estudo acima) e o que já medimos sem ganho aqui: exemplos (A8, A13), citar a linha (A14),
  raciocinar por escrito (A7). Agente solto no repositório: o PROBE achou menos de 1% com ele; fica para depois.

## 5. Como medir

- **Principal: causa certa.** O achado explica o defeito que o conserto corrigiu? Para cada bug, a LLM escreve os
  critérios a partir do conserto; Fernanda revê os critérios de uma amostra; o juiz avalia sem saber a versão do
  prompt nem o modelo. Fernanda avalia às cegas 50 respostas sorteadas, e o kappa é relatado. Abaixo de 0,6, a
  rubrica é revista antes de usar os números.
- **Alarme falso.** O mesmo prompt lê a função já consertada. Relatar o mesmo defeito ali é alarme falso. Os outros
  achados ficam como "fora do gabarito": no PROBE, 85% dos achados foram julgados válidos.
- **Sempre juntos:** bugs achados, número de achados por função e tokens. Função e linha ficam como secundárias.

## 6. Etapas

| Etapa | Bugs | O que roda | Para quê |
|---|---|---|---|
| 0. Preparo | 5, fora das amostras | as 7 versões | achar defeitos antes de gastar |
| 1. Triagem | 100, sorteados por projeto e tipo | V0 a V6, uma vez | escolher até 2 versões |
| 1b. Melhoria | os mesmos 100, em blocos de 20 | ESBMC nos achados; ciclo da seção 6.1 | ajustar pipeline e ESBMC |
| 2. Confirmação | outros 200, nunca lidos | V0 e as escolhidas, 2 vezes; versão corrigida 1 vez; pipeline antes e depois | a comparação que vale |
| 3. Teste final | consertados depois do corte dos modelos, fora do BugsInPy | só o prompt congelado | número da quali |
| 4. ESBMC | os achados das etapas 2 e 3 | verificação, sem nova detecção | quanto a prova formal confirma |

**Quantos bugs bastam** (simulação com McNemar exato, 5%, uma rodada por versão; de 15% a 25% dos bugs mudando):

| Bugs | chance de ver +8 pontos | +10 pontos | +15 pontos |
|---|---|---|---|
| 100 | 28% a 45% | 44% a 69% | 83% a 100% |
| 200 | 57% a 81% | 79% a 96% | 99% a 100% |

A triagem só enxerga diferença grande; por isso não declara vencedor.

**Análise da etapa 2.** O bug é a unidade; repetições não contam como bugs novos. Diferença com intervalo de 95% por
reamostragem de bugs, com correção para várias comparações. Regra escrita antes: uma versão ganha se o intervalo da
causa certa ficar acima de zero e o alarme falso não subir mais de 5 pontos (limite a decidir por Fernanda).

**Ordem.** As versões se alternam dentro de cada bloco, para uma mudança do serviço não cair em uma só.

### 6.1 Ciclo de melhoria do pipeline e do ESBMC

Acontece só nos 100 bugs da triagem, em blocos de 20. Para cada bloco:

1. Rodar a detecção e depois o ESBMC sobre os mesmos achados.
2. Ler cada bug perdido ou não confirmado e marcar **uma** causa principal:

| Onde falhou | Exemplo de 22/12 | O que se faz |
|---|---|---|
| prompt | a LLM viu a função e explicou outra coisa | nova variante do prompt |
| contexto | o defeito depende de outra função ou do requisito | mudar o que a LLM recebe |
| código do pipeline | `_esbmc_end_path` usada antes de existir | consertar, com teste |
| ESBMC-Python | texto dentro de tupla de atributo (PR #12938) | programa mínimo, busca de duplicata, PR direto com teste |
| dado | o conserto não dá para ver na função | registrar e contar à parte |

3. Fazer uma mudança por vez e rodar de novo o bloco e os anteriores.
4. Manter se resolver o caso e não piorar os outros; senão, desfazer. Registrar as duas situações em `melhorias_scan.csv`.

**Para continuar científico:**
- Os 200 bugs da confirmação não são lidos nem usados para ajuste. Antes deles, o pipeline é congelado em um commit.
- O ganho do ciclo é medido nos 200: pipeline de antes contra pipeline de depois, com o mesmo ESBMC.
- O ESBMC fica fixo dentro de cada bloco. O efeito dos PRs é medido à parte: mesmos programas, ESBMC antes e depois.
- Os cerca de 170 bugs que sobram servem para novos ciclos depois da confirmação.

## 7. Custo estimado

Base: 30 bugs de hoje gastaram 584 mil tokens no Sonnet (US$ 1,14) e 350 mil no Opus (US$ 1,80). Valores equivalentes;
a conta é por assinatura. A V6 gasta mais, e o juiz e o ESBMC não estão incluídos: a etapa 0 mede os dois. As repetições do ciclo de melhoria também são um gasto a mais.

| Etapa | Tokens | Equivalente |
|---|---|---|
| 1 (7 versões, 2 modelos) | cerca de 22 milhões | cerca de US$ 69 |
| 2 (3 versões, 2 modelos) | cerca de 56 milhões | cerca de US$ 176 |

### 7.1 Quanto isso é da cota de cada assinatura (medido em 22/12, 16h45)

| Assinatura | Situação | Como ler |
|---|---|---|
| Claude | 38% da semana usada, renova 28/12 0h; 66% da janela de 5 h | `claude -p "/usage"` |
| Codex (plus) | semana esgotada em 19/12, volta 24/12 15h21 (registro de 19/12) | `rate_limits` em `~/.codex/sessions` |
| Antigravity, Gemini | 32% da semana usada, renova 26/12 17h09 | `agy usage` |
| Antigravity, Claude e GPT | 0% usada | `agy usage` |

**Conversão, aproximada:**
- **Claude:** desde 21/12 foram uns US$ 87 equivalentes (conversas, fila e `/verify`) para 38% da semana: 1% vale cerca
  de US$ 2,30. Supõe para o Opus 5.6 o preço do 5.5, que a cota siga o preço de tabela e nenhum uso fora deste computador.
- **Codex:** em 16/12, 128 chamadas do pipeline (GPT-6.2 Sol) gastaram 6% da semana: cerca de 21 chamadas por 1%. Com
  `--codex-lean` deve render mais; não medido.
- **Antigravity:** sem medida por chamada. O pipeline ainda não tem backend para ele.

| O que | Assinatura | Parte de uma semana |
|---|---|---|
| Etapa 1, 7 versões | Claude | cerca de 30% (Sonnet 12%, Opus 18%), mais o extra da V6 |
| Etapa 2, 3 versões | Claude | cerca de 77% |
| Ciclo de melhoria, juiz e ESBMC | Claude | não medido |
| V0 e a melhor versão nos 200 bugs, uma vez | Codex | cerca de 30% (1,5 chamada por bug) |
| V0 e a melhor versão nos 200 bugs, uma vez | Antigravity | a medir na etapa 0 |

**Proposta de divisão:** Claude faz a comparação de prompts. Codex (GPT) e Antigravity (Gemini) rodam só a base e a
melhor versão, para ver se o resultado vale em outras empresas. O Claude oferecido pelo Antigravity não se mistura com o
da assinatura Claude: a ferramenta em volta é outra.

## 8. Andamento

**Preparo.** Prompts V1 e V2 (`A25`, `A26`); `--claude-effort`; juiz (`scripts/julgar_causa.py`); sorteio
(`scripts/sortear_comparacao.py`, semente 20261223); fila (`scripts/comparar_prompts.sh`); funções corrigidas
(`scripts/recortar_corrigidas.py`; 5 dos 200 bugs têm alguma função sem versão corrigida). Código sem commit: cada
etapa roda de uma cópia, com o commit e a diferença gravados em `artifacts/comparacao_prompts_2026-12-22/<etapa>/pipeline`.

**Ensaio (22/12, 16h55 a 17h09).** 5 bugs, 7 versões, 2 modelos, 84 chamadas sem erro. Detecção: US$ 3,62 equivalentes;
juiz (Opus 5.5, `medium`): US$ 1,14 em 20 chamadas. **Cinco bugs não comparam versões**; serviram para achar defeitos.

| Achado no ensaio | O que foi feito |
|---|---|
| o plugin `superpowers` entrava nas chamadas isoladas | as chamadas não leem mais a configuração do usuário |
| a explicação da LLM era descartada quando o achado não ia ao ESBMC | agora fica no relatório |
| duas funções com o mesmo nome no arquivo: a segunda não era analisada (9 arquivos) | cada uma tem sua entrada; teste novo |

**Conferência do juiz.** O assistente comparou os critérios e parte das notas dos 5 bugs com os consertos e não achou
nota errada. Isso não substitui a conferência de Fernanda em 50 respostas.

**Mudança na triagem (22/12, antes de qualquer bloco):** a V6 (`xhigh`) saiu da fila desta semana para poupar cota, com o
ok de Fernanda. Roda depois, nos mesmos 100 bugs; até lá a pergunta sobre esforço fica sem resposta.

**Economia (22/12, 20h35, pedida por Fernanda; antes de ver qualquer nota da triagem).** As versões V0 a V5 rodam nos 100
bugs só com o Sonnet, que custa cerca de metade por chamada. O Opus roda a V0 e depois só as 2 versões com mais causa
certa no Sonnet. Limite: se um prompt for bom só para o Opus, isso não aparece. Gemini, Codex e modelo local rodam a V0 e
a melhor versão. O ciclo de melhoria usa o Sonnet; os outros modelos entram na confirmação.

**Objetivo confirmado por Fernanda (22/12).** O BugsInPy serve para melhorar o pipeline até ele ficar bom; depois ele roda,
congelado, num pacote de bugs novos que não foi usado em nenhum ajuste.

**Outros modelos (22/12).** Cada modelo responde os mesmos 100 bugs inteiros; não se divide uma versão entre modelos.
- Antigravity (`--backend agy_cli`, `gemini-4-neon-medium`): V0 começou às 20h42. Mesmo no modo protegido, a ferramenta lia arquivos
  fora da pasta e poderia achar o conserto; as chamadas agora proíbem leitura, comandos e internet, e uma resposta que tente
  usar ferramenta é descartada. Cada chamada leva uns 18 mil tokens de instruções da própria ferramenta.
- Gemini em outro notebook: Fernanda tem mais cota lá e ofereceu usá-lo para o que for pesado. Pasta pronta e testada com uma
  função em `experimentos/gemini_outro_notebook/`. Mesmo modelo e mesmos bugs; o commit usado fica no registro de cada bloco.
- Local: Ollama 0.40.25, `qwen2.5-coder:7b`, contexto de 16 mil tokens, placa de 6 GB. Escolhido por caber na placa e ser
  o mais citado em guias da internet, não por resultado publicado em detecção de bugs.
- Codex: a partir de 24/12, 15h21. API paga do GPT: desligada até Fernanda definir um limite em dinheiro.

**Custo revisto da triagem (antes da economia):** cerca de US$ 72 de detecção e US$ 23 de juiz. A V6 custa de 2,5 a 3,6 vezes a V0.
**Antigravity:** 10 chamadas do nosso prompt gastaram cerca de 1% da semana (Gemini Neon, `medium`); cada chamada leva
uns 18 mil tokens de instruções da própria ferramenta.

## 9. Limites

- Os bugs do BugsInPy são antigos: os modelos podem conhecê-los. Mostrar nomes reais (V3, V4) pode aumentar isso, e
  um ganho desses braços só vale depois de repetido na etapa 3.
- A amostra de 50 do piloto já guiou os prompts atuais; é dado de desenvolvimento.
- O juiz é o Opus 5.5, que também é um dos modelos avaliados: pode favorecer o próprio jeito de escrever. A conferência
  de Fernanda deve ter respostas dos dois modelos.
- V3 e V4 usam o nome real da função, e as outras usam `target_function`: o juiz pode perceber a diferença.
- Dois modelos da mesma empresa não representam "as LLMs"; GPT e Gemini entram só na base e na melhor versão.

## Uso de IA

Claude Code fez as buscas, leu trechos dos artigos, recontou o piloto, simulou as amostras e escreveu esta proposta.
