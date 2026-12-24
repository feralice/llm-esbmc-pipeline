# Regras do teste da qualificação (rascunho de 24/12/2026)

**Rascunho escrito pela IA (Claude Code) para Fernanda ajustar.** Nada aqui está decidido até ela aprovar. O que ela já disse
está marcado com [F]; o resto é sugestão.

## Pergunta

Depois que uma LLM aponta um bug em um programa Python, o que o ESBMC acrescenta em relação a só executar o código?

## Os três jeitos comparados

| Jeito | Como decide que é bug |
|---|---|
| Só LLM | a LLM apontou |
| LLM + execução | o programa de teste rodou em Python e a falha apareceu na expressão apontada |
| LLM + execução + ESBMC | o ESBMC achou a falha e a execução em Python repetiu |

Os três partem dos **mesmos achados** da LLM. Só muda o que vem depois.

## Quais bugs entram

1. Projeto Python público, fora dos que já usamos. [F: pacote novo; não usar os 47 da disciplina]
2. Conserto aceito no projeto a partir de 15/11/2026, com o commit identificado.
3. O bug quebra o programa com uma exceção. Resultado errado fica em um teste pequeno à parte.
4. Temos a versão com bug e a versão consertada da função.
5. A falha foi reproduzida em Python antes do teste, na versão com bug, e some na consertada.
6. No máximo 1 bug por projeto, para um projeto não pesar demais.

A escolha é feita só pelo conserto, sem olhar resposta da LLM nem do ESBMC. Se sobrarem mais bugs do que o necessário, sorteio
com semente registrada. Cada bug excluído fica na lista com o motivo.

## O que contamos

| Palavra | Quer dizer |
|---|---|
| Bug achado | a LLM apontou a expressão certa; nos jeitos 2 e 3, a exceção também é a esperada |
| Bug perdido | a LLM apontou, mas o jeito não confirmou; o motivo é guardado |
| Alarme no conserto | o mesmo achado ainda é confirmado depois do conserto |
| Outro aviso | achado confirmado em outro ponto; uma pessoa lê e diz se é bug real, alarme falso ou não dá para saber |
| Inconclusivo | o ESBMC não aceitou o programa, passou do tempo ou o programa de teste não rodou. Não conta como "seguro" |

Também registramos chamadas à LLM, tokens, tempo e custo de cada jeito.

## Ordem

1. Teste pequeno com 10 bugs, só para ver se tudo funciona. Se algo mudar no código por causa deles, eles saem do teste final.
2. Congelar o código em um commit, a versão do ESBMC e o prompt (sugestão: V8 no Opus).
3. Teste principal com outros bugs. Meta sugerida: 40; o número depende de quantos sobram depois da reprodução.
4. Tabela dos três jeitos, bug a bug, e leitura dos outros avisos.

## Como comparar

Os mesmos bugs passam pelos três jeitos, então a comparação é bug a bug: quantos só um jeito confirmou e quantos só o outro
(teste de McNemar exato), com intervalo de confiança. Com poucos bugs, uma diferença pequena não prova nada, e isso é dito.

## Cuidados que o texto precisa declarar

- A LLM pode conhecer projetos famosos, mesmo com conserto recente.
- O programa de teste é montado a partir de uma resposta da LLM; se ele for ruim, os jeitos 2 e 3 erram juntos.
- O jeito 3 pode chamar a LLM mais vezes que o 2, porque ela conserta programas que o ESBMC recusa. O custo é mostrado.
- Os 98 bugs do BugsInPy já usados antes não servem como teste final.

## Decisões que faltam (Fernanda e orientador)

- [ ] Só exceção no teste principal, com resultado errado à parte?
- [ ] Quantos bugs?
- [ ] Quem lê os outros avisos, além de Fernanda?
