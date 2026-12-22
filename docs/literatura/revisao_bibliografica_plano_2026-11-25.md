# Plano da revisão bibliográfica (25/11/2026)

Rascunho de organização, sem referências novas. Cada trabalho só entra no artigo depois que a autora o lê e avalia (guia do Lucas). Conferir metadados (título, autores, venue, ano, DOI) na base original antes de citar.

## Perguntas que a revisão precisa responder

1. Por que Python importa em sistemas ciberfísicos e IoT, e que bugs de execução ocorrem nele?
2. O que LLMs acertam e erram ao apontar bugs, e qual a evidência de falso positivo?
3. O que o BMC e o ESBMC provam, e o que fica de fora em Python?
4. Quem já combina LLM com verificador (estático ou formal), e em que linguagem?
5. O que mypy, Pylint e testes detectam em Python, e o que não detectam?

A lacuna só pode ser escrita depois de responder estas perguntas com os trabalhos lidos.

## Onde buscar

ACM Digital Library, IEEE Xplore, Springer, Scopus (o guia pede estas fontes). DBLP e arXiv servem para descobrir candidatas. Descrever no artigo: bases, termos, datas e critérios de inclusão.

## Termos de busca por tema

| Tema | Termos |
|---|---|
| Python em CPS e IoT | "Python" "cyber-physical systems" bugs; Python IoT software defects; empirical study Python runtime errors |
| LLM e bugs | LLM bug detection; LLM vulnerability detection evaluation; LLM code review bias |
| BMC e ESBMC | bounded model checking; ESBMC; ESBMC Python; model checking Python programs |
| LLM e verificação | LLM static analysis false positives; LLM generate verification harness; LLM assisted bug detection model checking |
| Ferramentas estáticas | Python type checking evaluation; mypy bugs; Pylint evaluation; BugsInPy static analysis detect |

## Critérios de inclusão (a autora ajusta)

- Trata de detecção ou verificação de bugs em código, com ou sem LLM.
- Tem avaliação com dados, não só proposta.
- Publicado em venue com revisão por pares, ou preprint claramente marcado como tal.
- Idioma: inglês ou português.

## Ficha de leitura (uma por trabalho)

| Campo | Preencher |
|---|---|
| Referência completa e link | |
| Problema | |
| Técnica | |
| Linguagem alvo | |
| Verificador usado | |
| O que mede e com que dados | |
| O que NÃO faz | |
| Relação com este trabalho | |
| Li o texto inteiro ou só o resumo? | |

## Candidatas já registradas (não lidas, exceto onde indicado)

Arquivo: `docs/literatura/referencias_candidatas_2026-11-23.bib`. Estado conhecido: LLift, IRIS, LLM4PFA e ZeroFalse lidas só pelo resumo; Model-Bench lida inteira. Confirmar cada uma.

## Pendências

- A busca automática de candidatas na DBLP não respondeu hoje (resposta 202, fila). Repetir ou fazer a busca direto nas bases acima.
- Para cada tema, achar pelo menos 3 trabalhos além dos já listados antes de escrever a seção.
- Passar o `.bib` final pela verificação de citações antes da entrega.
