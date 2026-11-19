# Desenho completo para a qualificação (versão 3, 17/11/2026)

Documento de trabalho da Fernanda. Reúne o desenho da pesquisa, o pipeline, o estudo final, as decisões pendentes e as dúvidas para o Lucas e a Rosie. Não é texto para a banca.

Como ler: os diagramas são Mermaid. Abra o arquivo no VS Code com a extensão de Mermaid, ou cole em https://mermaid.live. Itens marcados **[decidido]** foram ditos por você. Itens **[a decidir]** ainda são seus. Itens **[proposta da IA]** podem ser trocados.

Status das referências: as da seção 2 estão na tabela de trabalhos relacionados conferidos em 16/10/2026. As demais estão marcadas como "a conferir" e não entram no texto da qualificação antes da conferência com o `citation-verifier`.

---

## 0. Mapa de decisões

```mermaid
flowchart LR
    A[Foco: LLM acha bug] -->|decidido| B[Núcleo]
    C[ESBMC] -->|decidido: adicional| D[Etapa opcional]
    E[Modo scan] -->|decidido: exploração| D
    F[Code smell] -->|decidido: fora| G[Trabalho futuro]
    H[Self-healing] -->|decidido: fora| G
    I[Regra de negócio] -->|decidido: fora| G
    J[Oráculo: especificação pública] -->|a decidir| K[Define se GSA entra]
    L[Perguntas PP1 e PQ2] -->|a decidir| B
    M[Regra de seleção independente] -->|a decidir| N[Trava a qualificação]
    O[Controle negativo US$ 4,4] -->|a decidir, depois de 30/11| B
```

| Decisão | Estado | Quem decide |
|---|---|---|
| Núcleo é a detecção por LLM (prompt e harness) | decidido | você |
| ESBMC como etapa adicional, só quando cabe | decidido | você |
| Modo scan como exploração | decidido | você |
| Code smell fora, trabalho futuro | decidido | você |
| Self-healing fora | decidido | você |
| Regra de negócio fora, como limite declarado | decidido | você |
| Especificação pública como oráculo | a decidir | Lucas |
| Perguntas de avaliação (PQ1, PQ2) | a decidir | você e Lucas |
| Regra de seleção do conjunto independente | a decidir | você, com o Lucas |
| Controle negativo (US$ 4,4) | a decidir, só depois de 30/11 | você |
| Variantes de prompt a comparar | a decidir | você e Lucas |

---

## 1. Resumo

1. **Núcleo:** modelos de linguagem apontam erros de execução em Python real. O que se estuda é o prompt e o harness (o teste que a LLM escreve para checar a hipótese).
2. **Juiz:** o harness precisa reproduzir o erro na versão com bug e não reproduzir na versão corrigida. Se não faz isso, não serve de juiz, e isso também é medido.
3. **Adicional:** prova pelo ESBMC, só quando o caso cabe no verificador. Modo scan em repositórios novos, como exploração.
4. **Contribuição:** medida honesta do alarme falso em código real, com o efeito das escolhas de prompt e harness, e o catálogo do que o verificador não consegue ver.

---

## 2. Problema e lacuna

**Problema.** Modelos de linguagem geram muitos apontamentos de bug em código real, e a maioria não é checada. Não há medida publicada do alarme falso nesse cenário, e a resposta muda de uma execução para outra. O efeito de prompt e harness sobre essa medida também não é conhecido de forma controlada.

**Trabalhos próximos (conferidos em 16/10/2026):**

| Trabalho | O que faz | O que deixa em aberto |
|---|---|---|
| ESBMC-Python (Farias et al., ISSTA 2024, demonstração de ferramenta) | verificador de Python por BMC | não avalia bugs reais em escala |
| LLM-Assisted Translation and BMC of Python Code (Shivaji et al., AISoLA 2025, aceito) | LLM traduz Python para C; ESBMC verifica | programas de 15 a 50 linhas com bug plantado; a tradução pode mascarar o bug |
| PyVeritas (Orvalho e Kwiatkowska, arXiv 2508.08171) | LLM traduz Python para C; CBMC; localização de falha | mesma limitação de tradução; programas pequenos |
| Nagini (Eilers e Müller, CAV 2018) | verificador estático de Python com contratos | sem LLM; exige anotação manual |
| Verified Code Transpilation with LLMs (Bhatia et al., NeurIPS 2024) | LLM traduz para DSL e prova equivalência | domínio diferente (transpilação, não bug) |
| Agentic Model Checking (Sun et al., arXiv 2605.21434) | agentes propõem especificações; BMC decide | C e Rust, não Python |
| Hitchhiker's Guide III (Li et al., arXiv 2606.15122) | LLM monta harness; backend formal decide | drivers Android |

**Lacuna (proposta da IA, a validar com o Lucas).** Até agora não encontrei avaliação que meça, em código Python real: o alarme falso de um detector com LLM, o efeito de prompt e harness sobre ele, e a validade do harness como juiz. A busca foi por resumo e precisa de registro formal.

**Resultados de busca de 17/11 (só resumo, a conferir):**
- AnyPoC (arXiv 2604.11950): transforma o relato de bug de agentes LLM em teste executável. Precedente mais próximo do harness.
- Cerberus (arXiv 2512.21431): detecção de erros de execução em Python sem executar código. Contraponto.
- Gordian, SymTEE, AutoStub: síntese de modelos de ambiente por LLM. Precedente para simplificar o que o verificador não entende.
- "Do Unit Proofs Work?" (arXiv 2503.13762): dificuldade empírica de provas com ESBMC.

---

## 3. Perguntas de pesquisa **[proposta da IA, a decidir]**

```mermaid
flowchart TB
    subgraph Núcleo
        PQ1[PQ1: Quanto da saída da LLM é erro real e quanto é alarme falso?]
        PQ1b[PQ1b: Como isso muda com a variante de prompt e o contexto dos chamadores?]
        PQ2[PQ2: O harness separa a versão com bug da corrigida?]
    end
    subgraph Adicional
        PQ3[PQ3: Quando o caso cabe no verificador, o que ele prova e o que recusa, e por quê?]
        EXP[Exploração: o pipeline se comporta de forma razoável em repositórios novos?]
    end
    PQ1 --> PQ1b
    PQ2 -->|sustenta| PQ1
    PQ3 -->|só para casos reproduzidos| PQ1
```

- **PQ1 (principal).** Quanto da saída da LLM, sobre erros de execução em funções Python reais, é erro real, e quanto é alarme falso?
- **PQ1b.** Como essa taxa muda com a variante de prompt e com o contexto dos chamadores?
- **PQ2.** O harness escrito pela LLM separa a versão com bug da corrigida? Quanto da taxa depende dessa separação?
- **PQ3 (adicional).** Para casos reproduzidos que cabem no verificador, o que ele prova, o que recusa, e por quê?
- **Exploração (sem métrica de precisão).** O pipeline se comporta de forma razoável em repositórios novos? Que sinais internos acompanham o alarme falso?

---

## 4. Escopo

```mermaid
flowchart TB
    T[Todas as hipóteses de bug] --> O{Tem oráculo objetivo?}
    O -->|exceção reproduzida| D[Dentro]
    O -->|violação de especificação pública| D
    O -->|teste do próprio projeto| D
    O -->|não| F1[Fora: regra de negócio interna, limite declarado]
    T --> S[Code smell]
    S --> F2[Fora: trabalho futuro, precisa de dois anotadores e kappa]
```

**Dentro:** erros com oráculo objetivo. Oráculo é algo fora da resposta da LLM: exceção reproduzida, violação de especificação pública (formato, protocolo, documentação da API), ou teste do próprio projeto.

**Fora, com justificativa:**
- Regra de negócio interna ao projeto: sem oráculo externo. Limite declarado.
- Code smells: sem exceção nem oráculo objetivo. Trabalho futuro.
- Self-healing: custo alto em tokens e efeito não medido. Ablação vira trabalho futuro.

**Decisão aberta (Lucas):** especificação pública conta como oráculo? Se sim, o GSA de 17 campos (issue #132 do Adafruit GPS, dado perdido sem exceção) entra.

---

## 5. Núcleo: detecção por LLM, prompt e harness

### 5.1 Variáveis e fixos

```mermaid
flowchart LR
    subgraph Variáveis do estudo
        V1[Variante de prompt: A1, A2, A5]
        V2[Contexto dos chamadores: nenhum, 1 nível, 2 níveis]
        V3[Formato de saída: estruturado ou texto livre]
        V4[Exemplos no prompt: zero ou alguns]
    end
    subgraph Fixos
        F1[Modelo e versão, com data]
        F2[Temperatura e 3 repetições por função]
        F3[Mesmo conjunto de funções]
        F4[Mesmo ambiente de execução: CPython]
    end
    V1 --> R[Taxa de alarme falso e de acerto]
    V2 --> R
    V3 --> R
    V4 --> R
    F1 -.-> R
    F2 -.-> R
```

Cada variável é comparada sobre as mesmas funções. Isso permite comparação pareada (seção 5.4).

### 5.2 O harness como juiz

O harness é o teste que a LLM escreve para checar a hipótese. É o ponto mais sensível do desenho: um teste mal escrito dá falso positivo ou falso negativo sem aviso.

**Regras de escrita (a definir):**
- Um teste por hipótese.
- A entrada cabe na assinatura da função.
- Não simula o comportamento testado (mock que engole a exceção, por exemplo).
- Falha do próprio teste (erro de import ou sintaxe) é falha de harness, não resposta.

**Validação (contribuição):** o teste reproduz a exceção na versão com bug e não reproduz na corrigida. Um teste que reproduz nas duas não discrimina e não serve de juiz.

```mermaid
flowchart LR
    H[Hipótese da LLM] --> T[Teste escrito pela LLM]
    T --> B{Roda na versão com bug}
    B -->|levanta a exceção| C{Roda na versão corrigida}
    B -->|não levanta| N1[Não reproduz]
    B -->|erro do próprio teste| FH[Falha de harness]
    C -->|não levanta| OK[Discrimina: juiz válido]
    C -->|levanta também| NO[Não discrimina: juiz inválido]
```

### 5.3 Medidas do núcleo

Por hipótese:
- **Reproduz:** levanta a exceção esperada no CPython.
- **Discrimina:** reproduz na versão com bug e não na corrigida.
- **Alcançável:** algum chamador real produz a entrada (triagem por critério escrito).

Por variante de prompt (agregado):
- Taxa de hipóteses que discriminam, com intervalo de Wilson.
- Taxa de alarme em funções sem defeito conhecido (controle negativo).
- Variação entre repetições da mesma função.

### 5.4 Desenho experimental

```mermaid
flowchart LR
    D[Desenvolvimento: 47 + 14 casos] -->|ajusta prompt e harness| C[Congelamento: variantes e regras fixadas com data]
    C --> I[Avaliação independente: regra de seleção escrita antes]
    I --> P[Comparação pareada: McNemar]
    I --> N[Controle negativo: versões corrigidas]
    P --> R[Relatório com intervalos de Wilson]
    N --> R
```

- **Desenvolvimento** é exploratório. Qualquer número dele é "de desenvolvimento", nunca desempenho.
- **Congelamento** registra data e versão antes de qualquer consulta ao conjunto independente.
- **Comparação pareada** usa as mesmas funções em todas as variantes.

---

## 6. Adicional: ESBMC (prova)

```mermaid
flowchart TB
    R[Caso reproduzido no CPython] --> E{Cabe no verificador após simplificação?}
    E -->|sim| P[Roda ESBMC]
    E -->|não| CAT[Catálogo: motivo da recusa]
    P --> V{Resultado}
    V -->|violação provada| OK[Classe 1: reproduzido e provado]
    V -->|sem violação no limite| SL[Limite declarado]
    V -->|recusou| CAT
    V -->|tempo esgotado| SL
    CAT --> TR{Triagem}
    TR --> T1[Erro do pipeline: corrige e reroda]
    TR --> T2[Limitação do ESBMC: contorno ou issue]
    TR --> T3[Falha de harness]
    TR --> T4[Indefinido]
```

- **Elegibilidade (texto a fechar):** reproduz no CPython e não contém construção que o verificador recusa após a simplificação registrada.
- **Simplificação** é registrada caso a caso. Uma prova vale só para o trecho simplificado.
- **Recusa** vira linha de catálogo: função, mensagem exata, classe, decisão.
- **Triagem:** critério escrito antes, amostra revisada por um segundo avaliador, concordância medida (kappa).
- **Issue no ESBMC** só sem contorno e sem PR ou issue equivalente aberto. Cada issue precisa da sua aprovação antes de publicar.
- **Ablação:** quantos casos de PQ1 mudam de classe quando a prova entra. Mede o valor do verificador sem torná-lo o centro.

---

## 7. Adicional: modo de varredura (scan)

```mermaid
flowchart LR
    G[Grafo de chamadas, sem LLM] --> S[Ordem: divisão e subscrito primeiro, depois mais chamadores]
    S --> L[Detecção por LLM com contexto dos chamadores]
    L --> TR[Triagem: entrada real, chamador que captura, já reportado]
    TR --> ORA{Oráculo objetivo?}
    ORA -->|sim| RE[Relatório de candidatos]
    ORA -->|não| FORA[Fora do relatório]
```

- **O que se reporta:** volume de candidatos, taxa de reprodução, taxa de recusa do ESBMC, e um conjunto de casos lidos à mão.
- **Nenhum número de precisão** sai do scan sem juiz externo.
- **Achado de referência:** o GSA de 17 campos (issue #132) veio do scan. Depende da decisão de oráculo.

---

## 8. Pipeline completo

```mermaid
flowchart TD
    E0[E0 Seleção: conjunto fixo ou ordem de risco no scan] --> E1
    E1[E1 Detecção LLM: expressão, gatilho, exceção, oráculo] --> E2
    E2[E2 Harness LLM: teste pytest] --> E3
    E3{E3 Execução nas duas versões}
    E3 -->|reproduz e discrimina| E4
    E3 -->|reproduz e não discrimina| X1[Classe 3: juiz inválido]
    E3 -->|não reproduz| X2[Classe 3: não reproduzida]
    E3 -->|falha de harness| X3[Fora do denominador, contada à parte]
    E4[E4 Alcance: chamador real produz a entrada?] --> E5
    E5{E5 Cabe no ESBMC?}
    E5 -->|sim| E6[E6 Prova ESBMC]
    E5 -->|não| E7
    E6 --> E7
    E7[E7 Catálogo e relatório]
    X1 --> RPT[Relatório]
    X2 --> RPT
    E7 --> RPT
```

**Classes do relatório:**
1. Reproduz, discrimina e é provado pelo ESBMC.
2. Reproduz, discrimina, sem prova (recusa ou fora do suporte).
3. Só hipótese da LLM, não reproduzida ou não discriminada.

**Regras em todas as etapas:**
- Hipótese só da LLM não vai ao ESBMC.
- Falha de harness não conta como resposta nem como alarme falso.
- Nenhuma etapa usa gabarito, exceto a medida de precisão no conjunto independente.

**O que sai do pipeline atual:** self-healing, ESBMC para hipótese só da LLM, e a recusa do ESBMC tratada como falha (vira catálogo). A rodada de 16/11 usou self-healing ligado, então seus números não são do desenho final: ou se refaz na configuração final, ou o texto diz de qual configuração são.

---

## 9. Estudo final para a qualificação

Dez leituras, em quatro eixos. Cada leitura termina com um parágrafo seu, sem olhar o original. Se não conseguir escrever, a dúvida vai para o Lucas.

```mermaid
flowchart LR
    subgraph Eixo1[Eixo 1: prompt e saída da LLM]
        L1[Self-consistency, Wang et al. a conferir]
        L2[Skill llm-features: avaliação de saída variável]
    end
    subgraph Eixo2[Eixo 2: teste gerado por LLM como juiz]
        L3[AnyPoC, arXiv 2604.11950]
        L4[Cerberus, arXiv 2512.21431]
        L5[EVA, Shivaji et al., AISoLA 2025 conferido]
    end
    subgraph Eixo3[Eixo 3: estatística]
        L6[Wilson e McNemar a conferir]
        L7[Skill statistical-analysis]
    end
    subgraph Eixo4[Eixo 4: verificação e ameaças]
        L8[ESBMC-Python, ISSTA 2024 conferido]
        L9[Do Unit Proofs Work, arXiv 2503.13762]
        L10[Skills scientific-critical-thinking e experimental-design]
    end
    Eixo1 --> Eixo2 --> Eixo3 --> Eixo4
```

| # | Leitura | Eixo | Saída que você escreve | Status |
|---|---|---|---|---|
| 1 | Self-consistency (Wang et al.) | 1 | por que uma saída variável precisa de repetição | a conferir |
| 2 | Skill `llm-features` | 1 | como medir uma saída que muda entre execuções | skill |
| 3 | AnyPoC | 2 | como um teste vira juiz de hipótese da LLM | resumo lido, a ler |
| 4 | Cerberus | 2 | o que é detectar sem executar, e por que isso não serve aqui | resumo lido, a ler |
| 5 | EVA (Shivaji et al.) | 2 | por que traduzir para C muda o problema | conferido em 16/10 |
| 6 | Wilson e McNemar | 3 | qual intervalo e qual teste para duas variantes sobre as mesmas funções | a conferir |
| 7 | Skill `statistical-analysis` | 3 | confirmar a escolha do teste pareado | skill |
| 8 | ESBMC-Python (ISSTA 2024) | 4 | o que o verificador prova, como recusa, o que é um limite | conferido em 16/10 |
| 9 | "Do Unit Proofs Work?" | 4 | onde o verificador para na prática | a ler inteiro |
| 10 | Skills `scientific-critical-thinking` e `experimental-design` | 4 | lista de ameaças do desenho, com mitigação | skill |

**Critério de pronto:**
- Cada leitura vira um parágrafo seu.
- Cada referência entra no texto só depois do `citation-verifier`.
- Ao final, a fundamentação tem os três blocos: prompt, juiz por teste, verificação.

---

## 10. Calendário

```mermaid
gantt
    title Calendário até a qualificação (proposta)
    dateFormat YYYY-MM-DD
    section Matéria
    Escrita do artigo CPS            :a1, 2026-11-17, 13d
    Entrega CPS                      :milestone, m1, 2026-11-30, 0d
    section Quali: decisões
    Conversa com Lucas e Rosie       :b1, 2026-11-17, 10d
    Escopo e oráculo fechados        :milestone, m2, 2026-12-01, 0d
    Regra de seleção escrita e datada:b2, 2026-12-01, 10d
    section Quali: estudo
    Leituras 1 a 6 (núcleo)          :c1, 2026-12-01, 30d
    Leituras 7 a 10 e fundamentação  :c2, 2027-01-01, 25d
    section Quali: experimentos
    Controle negativo (se aprovado)  :d1, 2026-12-08, 7d
    Triagem com segundo avaliador    :d2, 2027-01-10, 14d
    section Quali: texto
    Redação                          :e1, 2027-01-25, 20d
    Slides e revisão final           :e2, 2027-02-10, 10d
    Qualificação (data a confirmar)  :milestone, m3, 2027-02-20, 0d
```

**Observações:**
- As datas são propostas. A data da qualificação precisa ser confirmada com o PPGINF.
- O controle negativo só começa depois de 30/11, e só com a sua autorização.
- A regra de seleção é o item que mais trava. Sem ela, não há validade externa.

---

## 11. Medidas e experimentos

| Código | O que é | Usa LLM? | Custo | Quando |
|---|---|---|---|---|
| M1 | Validação do harness nos 47 e nos 14 (reproduz e discrimina) | sim, se os testes não forem salvos | a estimar | depois de 30/11 |
| M2 | Controle negativo com a detecção nas versões corrigidas | sim | cerca de US$ 4,4 | depois de 30/11, com autorização |
| M3 | Comparação de variantes de prompt em desenvolvimento | sim | a estimar | depois de M1 e M2 |
| M4 | Reanálise sem LLM: funil com os dados existentes | não | zero | pode ser feito com calma |
| M5 | Catálogo de recusas do ESBMC, com triagem | não | zero | depois de M4 |
| M6 | Conjunto independente: regra, mineração, rotulagem | só se rodar | a definir | depende da regra |
| M7 | Ablação do ESBMC (com e sem prova) | não, com dados existentes | zero | depois de M5 |
| M8 | Ablação do self-healing | sim | a estimar | trabalho futuro |

**Regra:** cada experimento novo tem a pergunta escrita antes e a sua autorização.

---

## 12. Ameaças à validade

```mermaid
mindmap
  root((Ameaças))
    Desenvolvimento
      Os 47 moldaram o prompt
      Mitigação: conjunto independente com regra escrita
    Modelo
      Variação entre execuções
      Contaminação
    Juiz
      Harness mal escrito
      Mitigação: validação pela versão corrigida
    Escopo
      Confirmação só na função
      Simplificação muda o trecho provado
    Triagem
      Critério subjetivo
      Mitigação: critério antes e segundo avaliador
    Amostra
      Poucos casos por projeto
      Escolha de caso fácil
```

---

## 13. Dúvidas para perguntar

### 13.1 Ao Lucas (ordem de prioridade)

1. **Foco.** Concorda que o núcleo é a detecção por LLM (prompt e harness), e ESBMC e scan são adicionais?
2. **Oráculo.** Especificação pública conta como oráculo objetivo? Decide se o GSA entra.
3. **Harness como juiz.** Concorda que a validação pela versão corrigida é contribuição, e que pode ser a medida de PQ2?
4. **Variáveis do prompt.** Quais variantes e contextos ele espera ver comparados? Quantas repetições são aceitáveis?
5. **Self-healing fora.** Concorda, dado o custo em token? Como tratar os números de 16/11?
6. **Triagem do catálogo.** Concorda com critério escrito e segundo avaliador? Quem seria?
7. **Regra de seleção.** Aceita exceção no título do PR, ou teste do PR que falha antes e passa depois? Com data de corte escrita antes de qualquer consulta?
8. **Controle negativo.** Autoriza o experimento de cerca de US$ 4,4, depois de 30/11?
9. **Formato.** Qual o formato da qualificação no PPGINF: tamanho, banca, prazo?

### 13.2 À Rosie

A conversa com a Rosie não está descrita no repositório. Antes, confirme com o Lucas o papel dela (coorientadora, professora da disciplina, banca). Perguntas que valem para qualquer papel:
- Qual é o formato e o tamanho esperado?
- Há exigência de referência específica (base, ano, tipo de publicação)?
- O que ela espera ver como resultado preliminar?

---

## 14. Antes da reunião: perguntas para você

- **Qual resposta seria um "não"?** Se nenhuma resposta possível pode ser "não funciona", a banca percebe.
- **Se o harness reproduzisse em todas as versões, o que o estudo concluiria?** Se a resposta for "nada", a validação do harness não agrega; revisar.
- **Qual é o menor resultado que sobrevive a qualquer crítica?** Hoje: de 47 casos de desenvolvimento, 13 reproduzidos por execução e 8 provados pelo ESBMC. Exploratório.
- **Quanto é sua decisão e quanto é da IA?** Registre cada decisão com data e autor.

---

## 15. Regras de escrita

- Sem travessão. Dois-pontos ou reestruturar a frase.
- Palavras simples, termos técnicos explicados na primeira vez.
- O texto é da autora. A IA aponta onde a frase não sustenta a afirmação, onde falta fonte e onde está confusa. Argumento, conclusão e escolha de referência são dela.
- Sem caminho de arquivo e sem código no texto da banca. Este documento é de trabalho e pode ter.

---

## Uso de IA neste documento

Escrito pelo Claude Code (Fable 5.2) em 17/11/2026, a pedido da autora, a partir da conversa e dos relatórios do repositório. Estrutura, variáveis, validação do harness, pipeline, diagramas, calendário e plano de estudo são propostas da IA. O foco no núcleo e o status de ESBMC, scan, code smell e self-healing foram ditos pela autora. As referências da seção 2 vêm da tabela conferida em 16/10/2026; as demais são só de resumo e não foram conferidas. Os números vêm dos relatórios das rodadas, e o agrupamento por família de recusa foi feito por script sem revisão humana. As datas do calendário são propostas.
