# Documentação: onde está cada coisa

Comece por `projeto/HANDOFF.md` (estado atual) e `projeto/PLANO_QUALI_2026-11-28.md` (o único plano da quali).

| Pasta | O que tem | Muda? |
|---|---|---|
| [`projeto/`](projeto/) | documentos vivos: estado, plano, ideias, guias do pipeline, rascunhos de issues | sim |
| [`desenho/`](desenho/) | desenho do motor ([`motor_verify.md`](desenho/motor_verify.md)), especificações (`specs/`) e planos de implementação (`planos/`) | só com mudança no código |
| [`experimentos/`](experimentos/) | registro das rodadas, versões do ESBMC, mapas de scans e de issues, resultados por fase | a cada rodada |
| [`literatura/`](literatura/) | fichamentos, leituras, trabalhos relacionados e referências candidatas | sim |
| [`escrita/`](escrita/) | diretrizes de escrita acadêmica e uso de IA | raramente |
| [`esbmc/`](esbmc/) | instalação e referência do frontend Python do ESBMC | raramente |
| [`pgene601/`](pgene601/) | artigo, apresentação e dados da disciplina | não (entregue) |
| [`audits/`](audits/) | auditorias do código e dos dados, com data | não |
| [`historico/`](historico/) | V1, planos, passagens e resumos antigos | não |

## Documentos vivos (`projeto/`)

| Arquivo | Para quê |
|---|---|
| [`HANDOFF.md`](projeto/HANDOFF.md) | onde o trabalho parou e como continuar |
| [`PLANO_QUALI_2026-11-28.md`](projeto/PLANO_QUALI_2026-11-28.md) | plano curto da quali; a versão longa é o [anexo](projeto/PLANO_QUALI_anexo_ate_2026-12-08.md) |
| [`IDEIAS_EVOLUCAO.md`](projeto/IDEIAS_EVOLUCAO.md) | tudo que dá para fazer com o pipeline |
| [`RESUMO_PARA_ORIENTADOR_2026-12-20.md`](projeto/RESUMO_PARA_ORIENTADOR_2026-12-20.md) | resumo mais recente para o orientador |
| [`REGRA_DE_ACERTO_2026-11-14.md`](projeto/REGRA_DE_ACERTO_2026-11-14.md) | quando uma detecção conta como acerto |
| [`ORIGEM_DOS_47_BUGS.md`](projeto/ORIGEM_DOS_47_BUGS.md) | de qual pull request veio cada bug da disciplina |
| [`guia_v2.md`](projeto/guia_v2.md), [`entendendo_o_pipeline.md`](projeto/entendendo_o_pipeline.md) | como o pipeline funciona |
| [`modo_scan_2026-10-14.md`](projeto/modo_scan_2026-10-14.md), [`scan_codex.md`](projeto/scan_codex.md) | como varrer um repositório |
| [`manutencao.md`](projeto/manutencao.md) | isolamento, manutenção e checagens |
| [`possiveis_problemas/`](projeto/possiveis_problemas/) | programas pequenos que mostram limites do ESBMC-Python |
| [`rascunhos_issues/`](projeto/rascunhos_issues/) | textos de issues ainda não abertas, ou já abertas |

## Registros dos experimentos (`experimentos/`)

| Arquivo | Para quê |
|---|---|
| [`README.md`](experimentos/README.md) | toda rodada: data, commit, comando, resultado |
| [`ESBMC_VERSOES.md`](experimentos/ESBMC_VERSOES.md) | versão e commit do ESBMC de cada rodada |
| [`MAPA_SCANS.md`](experimentos/MAPA_SCANS.md) | scans e melhorias (gerado por `scripts/mapa_scans.py`) |
| [`ISSUES.md`](experimentos/ISSUES.md) | issues abertas (gerado por `scripts/mapa_issues.py`) |
| [`scans/`](experimentos/scans/) | relatos de cada varredura |
| `fase-1/` a `fase-11/` | arquivos brutos versionados de cada fase |

## Regra para não bagunçar de novo

Documento substituído vai para `historico/planejamento/` com `git mv`; plano novo não vira arquivo novo, entra no
`PLANO_QUALI` ou em `IDEIAS_EVOLUCAO.md`; relato de scan vai para `experimentos/scans/`.
