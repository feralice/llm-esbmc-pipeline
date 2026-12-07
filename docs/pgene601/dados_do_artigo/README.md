# Dados do artigo da PGENE601

Cópia dos relatórios que sustentam os números do artigo (`docs/pgene601/artigo/artigo.pdf`),
feita em 29/11/2026 a partir de `artifacts/` (pasta fora do Git). Os programas de teste gerados
(`programs/`, cerca de 300 MB) ficaram de fora; eles são refeitos ao rodar o pipeline no commit
indicado em `commit.txt`.

| Pasta | O que tem | Onde é usado no artigo |
|---|---|---|
| `rodadas/congelado-2026-11-16-r1` | rodada de referência dos 47 defeitos (16/11) | Resultados, tabelas de vereditos e parada; Conclusão |
| `rodadas/congelado-2026-11-28-r2`, `-r3` | repetições com a mesma configuração (28 e 29/11) | Metodologia (rodadas); Conclusão |
| `scans/<projeto>` | varreduras de 12 e 18/11 (`scan_report.json`, `scan_summary.md`) | Tabela de CPS; Desafios em aberto (44 de 169) |
| `comparacao/mypy-2026-10-18`, `pylint-2026-11-23`, `pytest-2026-11-03` | saídas do mypy, do Pylint e dos testes dos PRs | Comparação com outras ferramentas |
| `comparacao/reproducao_issues_2026-11-25` | reprodução das issues no ESBMC com programas escritos à mão | Tabela de issues |

Os arquivos contêm caminhos locais (`/home/fernanda/...`). Não há chaves nem senhas: as ocorrências
de "password" vêm do código dos projetos analisados.
