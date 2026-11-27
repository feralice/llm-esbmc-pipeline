# Plano até a qualificação (escrito em 24/11/2026)

Estado: **proposta, aguardando revisão de Fernanda**. Datas são sugestão do assistente e podem mudar.
Desenho que este plano segue: `docs/superpowers/specs/2026-11-24-comparacao-arquiteturas-llm-esbmc-design.md`.

## Aonde se quer chegar

Na qualificação, poder mostrar três coisas, cada uma com número medido:

1. **O que o método faz:** a LLM aponta um defeito em código Python real, o ESBMC acha a falha e o
   CPython reproduz na função real.
2. **Quanto ele rende e onde perde:** o funil por etapa em bugs reais conhecidos, com a taxa de
   alarme falso medida nas versões corrigidas.
3. **O que foi feito para render mais:** os níveis de verificação (A, D, B), cada um com o ganho e
   o custo medidos, e a literatura que sustenta cada escolha.

## Regras que valem em todas as fases

- Uma frente por vez. Ideia nova entra na seção "Depois".
- Toda escolha de técnica vem com a fonte conferida ao lado. Sem fonte conferida, a escolha é
  marcada como proposta do assistente.
- Barato antes de caro: mede-se sem LLM tudo o que der; rodada paga só com estimativa e autorização.
- `CONFIRMED` continua exigindo a mesma exceção, na linha da hipótese, na função real no CPython.
- Toda rodada entra em `docs/experimentos/README.md` antes de ser discutida.
- O ESBMC é atualizado antes de cada rodada, e a versão é anotada.
- Números do dataset atual são **de desenvolvimento**. O número de desempenho sai dos bugs novos.
- Nada de commit sem pedido. Tags congeladas não são tocadas.

## Fases

| Fase | Período sugerido | O que entrega | Custo de LLM | Porta de saída |
|---|---|---|---|---|
| 1. Medir sem LLM | 25/11 a 01/12 | Medição de 24/11 guardada como script com teste. Protótipos de A e de B medidos nas rejeições dos scans Amazon | nenhum | Fernanda decide, com a tabela, quais níveis seguem |
| 2. Construir os níveis | 02/12 a 15/12 | Níveis aprovados dentro do pipeline, atrás de opção desligada por padrão, com testes. Protótipo de D em amostra pequena | baixo (só D) | suíte passando; D mostra ganho ou é descartado |
| 3. Rodada de desenvolvimento | 16/12 a 22/12 | Braços comparados nos bugs de exceção do dataset (com bug e corrigidos), funil por braço | **pago, com autorização** | braço escolhido pela regra da seção 5.4 do desenho |
| 4. Detecção e code smells | 05/01 a 16/01 | Busca de literatura sobre prompts de detecção e sobre smells, e um desenho curto para cada frente. Só depois, mudança de prompt medida | baixo, depois pago | desenho aprovado por Fernanda antes de mexer em prompt |
| 5. Teste em bugs novos | 12/01 a 23/01 | Regra de inclusão escrita antes, bugs novos coletados, pipeline rodado **uma vez** | **pago, com autorização** | número de desempenho da qualificação |
| 6. Texto e slides | 19/01 a 05/02 | Capítulos de método e de resultados, apresentação | nenhum | versão para o orientador |
| Folga | 06/02 em diante | Ajustes pedidos pelo orientador | | |

As fases 4 e 5 se sobrepõem de propósito: a coleta dos bugs novos não depende dos prompts.

## O que cada fase responde

- **Fase 1:** quanto da perda vem do harness e quanto do código real? Trocar chamadas por stub (A)
  ou recortar a função (B) faz o ESBMC aceitar mais programas, sem estragar os que já funcionam?
- **Fase 2:** as anotações de tipo propostas pela LLM (D) destravam os casos em que o ESBMC não
  sabe o tipo?
- **Fase 3:** aceitar mais programas vira mais bug confirmado? E o alarme falso, sobe?
- **Fase 4:** que técnicas de prompt a literatura sustenta para detecção de defeito e de smell, e
  quais valem medir aqui?
- **Fase 5:** o resultado se mantém em bugs que o pipeline nunca viu?

## Se der errado

| Resultado | O que fazer |
|---|---|
| Fase 1 mostra ganho pequeno de A e de B | Seguir só com D na fase 2. O funil e os limites do ESBMC entram no texto como achado |
| Fase 3 mostra mais aceitação sem mais confirmação | Relatar assim. Não trocar a regra de `CONFIRMED` para melhorar o número |
| Alarme falso sobe com um nível | O nível não é adotado, mesmo confirmando mais |
| Cota de LLM acaba no meio de uma rodada | Retomar pelo checkpoint; não misturar repetições |
| Atraso | Cortar primeiro a fase 4 (prompts e smells), nunca a fase 5 |

## Pendências de Fernanda

1. Aprovar o desenho e este plano.
2. Antes da fase 2: trabalhar em branch nova ou na atual.
3. Link do trabalho do grupo de HumanEval/MBPP (268 falhas em 383), para o controle.
4. Confirmar com o orientador a data da qualificação, para acertar a folga.

## Depois (não entra agora)

- Casos de tempo esgotado e limite de laço (45 das 234 hipóteses Amazon).
- Controle em HumanEval/MBPP, depois que o link do trabalho de referência chegar.
- Os 176 bugs de resultado errado do V2, que pedem propriedade escrita.
- Issue no ESBMC para as mensagens sem contorno que preserve o comportamento.

## Uso de IA

Claude Code redigiu este plano a partir das medições de 24/11 e das decisões de Fernanda na
conversa. As datas e a ordem das fases são proposta do assistente. A aprovação é de Fernanda.
