# Resumo para conversar com o orientador (atualizado em 11/12/2026, conversa de segunda, 14/12)

Rascunho montado pelo assistente (Claude Code) a partir da revisão que Fernanda fez item por item de
`IDEIAS_EVOLUCAO.md` (08/12 e 10/12). Onde diz "Fernanda", a posição é dela. Onde diz "assistente", é
sugestão que ela aceitou ou deixou em aberto. Fernanda revisa e decide o que manda.

## 1. O trabalho em uma frase (rascunho dela, 10/12, ainda não é a frase final)

Um pipeline que **acha bugs** (com LLM) e **usa verificação para confirmar e tirar falsos positivos**. A
dificuldade: é difícil passar o código real direto para o ESBMC, então ela está lendo artigos (entre eles o
*Evident*) e quer adaptar o que serve.

## 2. Prazos (ditos por Fernanda)

- Experimentos até 31/01/2027; fevereiro só para escrever; qualificação até março (abril é o limite).
- De 08/12 a 31/01 há cerca de 5 semanas e meia de trabalho, fora a pausa de fim de ano.

## 3. O que está mapeado (22 itens marcados para a quali)

**Estudos (o que a quali mede):**

| Estudo | Posição |
|---|---|
| A1. Medir o pipeline em bugs reais conhecidos (BugsInPy + os 47 da disciplina) | **quali**. Fernanda: "quero tudo junto" |
| A2. Defeitos de resultado errado, sem exceção (a LLM escreve a propriedade esperada; começa pelos 7 `assert` que ela escreveu) | **quali**. Decisão dela desde 28/11 |
| A3. Poucos modelos de LLM (2 ou 3), só para mostrar que o método não depende do Claude | **quali**. Fernanda: "gostei" |
| A5. Repositórios reais sem gabarito (scans) | **quali** (porque a B14 entra) |
| A6. Issues e PRs no ESBMC-Python | **quali**, como contribuição para a ferramenta |
| A4. Verificar código gerado por LLM | **sem marca**; ideia do orientador; depende da A2 |

**Melhorias do pipeline:**

| Melhoria | Posição |
|---|---|
| B1. Consertar as 20 recusas dos 47 | **quali** (Fernanda) |
| B2. Conferência na AST que rejeitava hipóteses certas | **quali** (Fernanda). Causa achada e corrigida em 09/12 |
| B3. Escada de simplificação quando o ESBMC recusa | **quali**: assistente, ela aceitou. Medo dela: simplificar e esconder o bug |
| B4. Reexecutar o contraexemplo com as funções reais, não com stubs | **quali**: pré-requisito da B5; ela confirmou |
| B5. Automatizar a conferência manual do contraexemplo | **quali** (Fernanda: "quero automatizar a conferência manual tb") |
| B6. Função pública não recebe suposição dos chamadores | **quali, versão mínima**: assistente, ela aceitou. A parte "a LLM só marca" fica para o orientador opinar |
| B7. Testar a revisão de contrato em casos novos | **quali** (Fernanda; responde ao comentário de 27/11) |
| B9. LLM escolhe a configuração do ESBMC | **quali**, depois da regra fixa (Fernanda) |
| B11. Documentação do projeto como especificação | **quali**, junto com a A2 (Fernanda) |
| B12. Tempo esgotado nos scans | **quali** (Fernanda) |
| B13. Regra de contagem do que é acerto (por função, por linha, por linha e exceção) | **quali** (Fernanda) |
| B14. Scans com mais de 20 funções por projeto | **quali** (Fernanda; a sugestão do assistente era dissertação) |
| B16. Interface com o relatório final | **quali só se for rápida** (Fernanda); senão, dissertação |
| B18. Menos nomes de veredito | **quali**: assistente, a pedido dela |
| B19. Exemplos no prompt escolhidos por semelhança | **quali**: assistente; é a primeira a cortar |
| B20. Uma mudança por vez, repetir para medir o ruído, relatar o custo | **quali**, regra de todos os experimentos (Fernanda) |
| B22. Comparar os jeitos de passar o código ao ESBMC | **quali** (Fernanda). É o centro da dificuldade acima |
| B24. Usar outros solvers do ESBMC | **quali** (Fernanda, 11/12). A build antiga só tinha o Z3; a release oficial v8.8 traz Bitwuzla, Z3, Boolector e cvc5 |
| B26. Opções que o SV-COMP usa em Python e o pipeline não usa (`--python-check-exceptions`, reexecução com `--ir --z3`) | **quali, só medir** (Fernanda, 11/12) |
| B23. Validar o programa de teste antes de aceitar o veredito (a partir do *Evident*) | **quali**, só medir e marcar o veredito; reparo com a LLM fica depois (Fernanda: "isso vamo") |

**Fora da quali:** B15 (prompts para code smells) e B21 (menos suspeitas por função) vão para a
**dissertação**; B17 (usar mypy e Pylint como pista) fica **fora** (Fernanda).
**Ainda sem marca:** A4, B8 (Fernanda: "deixa como recurso") e B10 (ajustar contraexemplo falso; sugestão do
assistente: dissertação).

## 4. O que já foi testado (e o que isso permite dizer)

- **Detecção, 48 bugs do BugsInPy, uma variante de prompt por vez.** A base rodou 3 vezes: 19, 20 e 23 bugs
  achados na linha. A regra escrita antes dizia que só passar de 26 conta como ganho. Só `resultado_errado`
  chegou a 27, **em uma rodada só**; falta repetir. Quatro outras variantes ficaram dentro do ruído
  (`intencao` 25, `nomes` 21, `chamadores` 22) ou abaixo (`sem_achado` 13). A variante `chamadas` não terminou
  (limite da cota) e não entra na comparação.
- **Evident (B23).** O `input_range.py` aponta onde o programa montado estreitou a entrada (constante,
  `assume` ou saída antecipada). Nos programas do motor do piloto: 17 programas com estreitamento, em 5
  hipóteses. **Nenhum veio dos chamadores**; vieram do que a LLM devolve. Nenhum desses programas tinha
  veredito "seguro", então ainda **não se sabe se algum escondeu um bug**. Não achei código público do artigo.
- **Falta no piloto:** rodar o braço "agente" da passagem do código ao ESBMC (motor × agente).
- **Limite do Evident para nós:** ele filtra alarmes com interpretação abstrata em C; aqui é BMC em Python.
  Dá para adaptar a ideia (validar o programa de teste), não copiar o resultado.

## 4b. O que foi feito e medido em 11/12 (sem LLM, sem custo)

- **ESBMC:** a release oficial v8.8 virou o padrão do projeto, por pedido de Fernanda; a build antiga da master não foi
  apagada. A build antiga só tinha o solver Z3; por isso o "plano B" de solver do pipeline (Boolector, depois Z3) não
  funcionava nessa máquina.
- **SV-COMP 2027 tem categoria de Python** (4 propriedades de exceção; programas de QuixBugs, vLLM, boto3 e outros). O
  ESBMC sozinho, com as opções do SV-COMP, decidiu 9 de 42 programas do QuixBugs em 30 s, e os 9 estão certos (uma
  execução, com outra compilação rodando na mesma máquina; não é número para texto).
- **Solvers (42 programas, `--unwind 10`, 30 s):** Bitwuzla 6, Boolector 6, Z3 3, cvc5 2 decididos; decidem programas
  diferentes (a união cobre 8).
- **Código novo:** contagem do acerto em três níveis (B13); seção "seguros com entrada estreitada" no relatório (B23);
  regra de função pública (B6, desligada por padrão); procedência do ESBMC aceita a release oficial. Testes: a suíte
  inteira passa (2151), menos 28 testes de integração com o ESBMC real, dos quais 3 já falhavam antes.
- **Conferido no código:** a checagem de stub permissivo (B4) existe só no braço do agente, não no motor de regras.

## 5. Para conversar: o que faz sentido, o que melhorar, o que fica para depois

Sugestão do assistente, só para abrir a conversa (não é decisão de Fernanda):

- **Centro da quali:** A1 com B22 (jeito de passar o código ao ESBMC), B3, B4, B5, B23 e B6; mais B13 e B20, que
  são regras de medição.
- **Segundo estudo:** A2 (resultado errado), com B7 e B11.
- **Contribuição:** A6 (issues no ESBMC-Python), que não gasta LLM.
- **Pesado e arriscado:** A5 com B14 e B12 (scans de projeto inteiro). Com tudo isso, 19 itens não cabem em 5
  semanas e meia. Se atrasar, cortar nesta ordem: B19, B16, A3, depois A5 e B14.
- **Depois (dissertação):** B15, B21, B10, o reparo com a LLM do Evident, A4.

## 6. Perguntas para o orientador

1. Qual é o estudo principal da quali? O desenho acima (A1 com os jeitos de passar o código) faz sentido?
2. Cabem A2, A5 e B14 junto, ou algum vira dissertação?
3. Qual conjunto fica guardado como teste final, que o pipeline nunca viu?
4. Qual ESBMC usar daqui em diante? Refazer as 3 rodadas de referência com o 8.8.0 custa cerca de US$ 125.
5. A regra de função pública (B6) faz sentido? E "seguro" em degrau com stub contar só como inconclusivo (B3)?
6. A4 (código gerado por LLM) fica para a quali ou para depois?
7. Data e formato da qualificação.
8. A release oficial v8.8 como ESBMC padrão: ele concorda? (refazer a base de referência com ela custa cerca de US$ 125 equivalentes.)
9. Usar o QuixBugs do SV-COMP (21 pares com bug e corrigido, especificação feita por pessoa) como conjunto secundário da A2?

## Uso de IA

Claude Code montou e atualizou este resumo em 08/12 e 10/12/2026 a partir de `IDEIAS_EVOLUCAO.md`, dos
relatórios do piloto e da conferência de hoje. As posições marcadas "Fernanda" são dela; as marcadas "assistente"
(incluindo a seção 5) são sugestões, ainda não decididas por ela. Os números do piloto saem de
`docs/experimentos/piloto_2026-12-08.md`; o da B23, de uma conferência rápida em 10/12 que não rastreou a origem de
cada suposição.
