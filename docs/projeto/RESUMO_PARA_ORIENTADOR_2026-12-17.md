# Resumo para o orientador: o que vai para a quali e o que pode evoluir (17/12/2026)

Rascunho montado pelo assistente (Claude Code), a pedido de Fernanda, a partir das posições que ela marcou na lista
de ideias (08, 10 e 13/12), do plano da quali e das rodadas registradas. Onde diz "Fernanda", a posição é dela.
Onde diz "assistente", é sugestão que ela ainda pode mudar. **Fernanda revisa e decide o que manda.**
A versão anterior (11/12) continua guardada; esta a substitui para a conversa.

## 1. O trabalho em poucas linhas

- **Rascunho de Fernanda (10/12), ainda não é a frase final:** um pipeline que **acha bugs com LLM** e **usa
  verificação formal (ESBMC) para confirmar e tirar falsos positivos**. A dificuldade é passar o código real
  direto para o ESBMC.
- **Pergunta central (estrutura escolhida por Fernanda em 10/12; redação do assistente):** a verificação com o
  ESBMC tira os falsos positivos da LLM sem perder os bugs reais?
- **Resultado descritivo:** de cada 100 bugs reais, quantos a LLM acha, quantos o ESBMC confirma, e em que
  etapa o pipeline perde os outros.
- **Sub-pergunta:** qual jeito de montar o programa para o ESBMC confirma mais bugs reais sem esconder bug?
- **Limite do método, com o qual Fernanda concordou (10/12):** a certeza vale para o que o ESBMC confirmou com
  uma entrada concreta; "seguro" vale só até o limite de laços e de tempo, não é prova.

## 2. Prazos (ditos por Fernanda)

Experimentos até 31/01/2027; fevereiro só para escrever; qualificação até março (abril é o limite).

## 3. O que foi feito desde 11/12

Tudo abaixo está no código e testado com dados de teste (a suíte automática passa inteira). Salvo os scans da
seção 4, **nada foi medido ainda com LLM de verdade**. As opções novas ficam **desligadas por padrão**, para não
mudar a base de comparação da quali.

| Item | O que faz agora | Estado |
|---|---|---|
| Escada de simplificação (B3, B12) | quando o ESBMC recusa o programa, troca as funções chamadas por versões simplificadas e, se não bastar, recorta a função até a suspeita; "seguro" depois de simplificar vale só como inconclusivo (regra de Fernanda) | pronto, desligado; não medido |
| Marca de valor inventado (B4) | um bug confirmado que depende de um valor inventado pelo programa de teste (stub) vira pista | pronto, desligado; decisão de Fernanda (13/12): só marcar |
| Conferência pela entrada pública (B5) | para cada bug confirmado, procura uma função pública que chama a função com bug e reexecuta essa chamada no Python real | pronto, desligado; primeira medida na seção 4 |
| Relatório final (B16, B18) | relatório em Markdown e em página HTML: resumo no topo, um cartão por bug confirmado (erro, entrada que quebra, chamada pública, teste), pistas separadas, os vereditos agrupados em 5 grupos | pronto; usado nos scans |
| Custo de cada rodada (B20) | tokens de detecção e de montagem, custo informado pela ferramenta, e mínimo, máximo e média entre repetições | pronto |
| Extensão para o Claude Code | qualquer pessoa instala com um script e verifica uma pasta, um arquivo ou uma função; simula o custo antes de gastar | pronto; ainda não usada por outra pessoa |
| Economia de tokens | limite de suspeitas por função; com o Codex, chamada sem o contexto de agente da própria ferramenta (o contexto fixo de cada chamada caiu de cerca de 15 mil para 6,3 mil tokens, medido em 15/12) | pronto; usado nos scans |

## 4. Primeiros scans em repositórios da AWS (15 a 17/12, em andamento)

Pedido de Fernanda (15/12): scans em repositórios Python da Amazon com o Codex, gastando pouco; meta dela, achar
algo que vire issue. São scans sem gabarito: não medem bug perdido. **Números do relatório, ainda não auditados.**

- **boto3 (20 funções, terminou):** a LLM levantou 61 suspeitas; 25 foram ao ESBMC (limite de 2 por função). O
  ESBMC confirmou 5 no programa de teste, mas **a conferência pela entrada pública não reproduziu nenhuma** pelo
  boto3 real. Gasto: cerca de 1,3 milhão de tokens (390 mil na detecção, 900 mil na montagem), 54 minutos.
- **Observação (do assistente, a conferir caso a caso):** das 7 pistas, 6 dependem de algum valor ser `None`, que
  o programa de teste permitiu sem evidência no código. No primeiro, Fernanda classificou como falso positivo
  (15/12), a partir da leitura do código feita pelo assistente. Virou a ideia B28 (seção 6).
- **Em andamento:** botocore, aws-lambda-builders, aws-sdk-pandas, powertools; depois aws-cli, sagemaker-python-sdk,
  chalice e aws-sam-cli, estes quatro com **foco em segurança** no prompt (pedido de Fernanda, 17/12).
- **Cuidado:** as rodadas mudaram várias coisas juntas (outra LLM, economia, escada); não se comparam com os scans
  de novembro. Achado de segurança na AWS vai pelo canal privado de vulnerabilidades, não por issue pública.

## 5. O que vai para a quali (posições de Fernanda; desenho do assistente)

**Estudo principal (Fernanda, 10/12: "quero tudo junto"):** nos bugs reais do BugsInPy e nos 47 da disciplina,
onde o pipeline perde bugs e qual jeito de detectar e de montar o programa para o ESBMC perde menos.
Comparação com a "LLM sozinha", na mesma rodada (controle escolhido pelo assistente a pedido dela).

**Estudo secundário:** defeitos de resultado errado, sem exceção (decisão de Fernanda desde 28/11), começando pelos
7 `assert` que ela escreveu.

**Contribuição para a ferramenta:** issues no ESBMC-Python com os limites encontrados (não gasta LLM).

**Melhorias marcadas "quali" por Fernanda ou aceitas por ela:**

| Grupo | Itens |
|---|---|
| Montagem do programa para o ESBMC | B1 (as 20 recusas), B2, B3, B4, B5, B6, B22, B23, B24, B26 |
| Medição | B13 (regra de contagem), B18 (menos vereditos), B20 (uma mudança por vez, ruído e custo) |
| Detecção e especificação | B7, B9, B11, B19 (primeira a cortar) |
| Escala e uso | A5 e B14 (scans maiores), B12, B16 (relatório; pronto) |
| Outros estudos | A3 (2 ou 3 modelos de LLM) |

**Se atrasar, ordem de corte sugerida pelo assistente:** B19, A3, depois A5 e B14. Fevereiro não recebe
experimento novo.

## 6. Possíveis evoluções (dissertação ou trabalho futuro)

| Ideia | Posição |
|---|---|
| B15. Prompts para code smells | dissertação (Fernanda, 10/12) |
| B21. Menos suspeitas por função, para gastar menos | dissertação (assistente, a pedido dela); a opção de limite já existe e foi usada nos scans, sem medir quantos bugs perde |
| B10. Ajustar o contraexemplo falso | sem marca; sugestão do assistente: dissertação |
| Reparo do programa de teste com a LLM (segunda parte do *Evident*) | depois da quali (Fernanda: primeiro só medir) |
| A4. Verificar código gerado por LLM | sem marca; ideia do orientador |
| B27. RAG para a montagem do programa (buscar limitações conhecidas do ESBMC e reparos que já deram certo) | sem marca; pergunta de Fernanda (15/12). Leitura do assistente: LangChain e LangGraph não mudariam resultado; um RAG medido como variante poderia reduzir o gasto da montagem |
| B28. Não deixar o programa de teste inventar `None` sem evidência no código | sem marca; veio do boto3 (15/12); maior fonte de falso positivo vista até agora nos scans da AWS |
| Foco em segurança na detecção | em teste nos scans (Fernanda, 17/12); o ESBMC confirma quebras (exceções provocadas por entrada externa), não injeção |
| B17. Usar mypy e Pylint como pista | fora (Fernanda, 08/12) |

## 7. Perguntas para o orientador

1. O estudo principal acima (bugs reais com os jeitos de montar o programa) faz sentido como centro da quali?
2. Cabem o estudo de resultado errado e os scans maiores, ou algum vira dissertação?
3. Qual conjunto fica guardado como teste final, que o pipeline nunca viu?
4. A release oficial do ESBMC v8.8 como padrão: concorda? Refazer a base de referência com ela custa cerca de
   US$ 125 equivalentes.
5. "Seguro" depois de simplificar contar só como inconclusivo, e bug confirmado sem chamada pública contar como
   pista: concorda com essas regras?
6. A B28 (`None` inventado) entra na quali como correção do método ou fica como trabalho futuro?
7. Vale mandar um achado de segurança para a AWS pelo canal privado, se aparecer, e isso conta como resultado?
8. Data e formato da qualificação.

## Uso de IA

Claude Code (modelo Claude Opus 5.5) montou este resumo em 17/12/2026, a pedido de Fernanda, a partir da lista de
ideias, do plano da quali, do registro de rodadas e dos relatórios dos scans. Também escreveu o código da seção 3
e rodou os scans da seção 4 com autorização dela. As posições marcadas "Fernanda" são dela; as marcadas
"assistente" (incluindo a ordem de corte e as leituras da seção 6) são sugestões ainda não decididas por ela. Os
números da seção 4 saem dos relatórios dos scans e não foram auditados.
