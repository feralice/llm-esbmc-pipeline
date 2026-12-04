# Pipeline LLM + ESBMC-Python para achar defeitos em Python ciberfísico (PGENE601)

Trabalho da disciplina PGENE601 (PPGINF/UFAM). Um modelo de linguagem (LLM) aponta onde pode haver um defeito
em código Python. O verificador formal ESBMC-Python tenta provar que o erro acontece, e o erro é executado no
CPython (o interpretador padrão) para conferir. O pipeline foi avaliado em **47 defeitos reais** de 21 projetos
ciberfísicos e aplicado a 17 repositórios.

O artigo está em [`docs/pgene601/artigo/artigo.tex`](docs/pgene601/artigo/artigo.tex).

## Onde está cada coisa

| O que | Onde |
|---|---|
| **Os 47 defeitos** (código com bug, código corrigido, gabarito, patches) | [`dataset/disciplina_pgene601/`](dataset/disciplina_pgene601/README.md). A origem de cada um (PR de correção) está em [`docs/projeto/ORIGEM_DOS_47_BUGS.md`](docs/projeto/ORIGEM_DOS_47_BUGS.md) |
| **Resultados que sustentam os números do artigo** (rodadas dos 47, varreduras, mypy, Pylint, pytest) | [`docs/pgene601/dados_do_artigo/`](docs/pgene601/dados_do_artigo/README.md) |
| **Mapa "número do artigo → arquivo"** | [`docs/pgene601/artigo/mapa_dados.md`](docs/pgene601/artigo/mapa_dados.md) e [`dados_para_o_artigo.md`](docs/pgene601/artigo/dados_para_o_artigo.md) |
| **Issues abertas em projetos de terceiros** (lista, origem e estado) | tabela `tab:issues` no artigo; detalhes na seção 5.3 de `dados_para_o_artigo.md` |
| **Reprodução das issues no ESBMC** (programas escritos à mão) | [`docs/pgene601/dados_do_artigo/comparacao/reproducao_issues_2026-11-25/`](docs/pgene601/dados_do_artigo/comparacao/reproducao_issues_2026-11-25/LEIA-ME.md) |
| **Issues e PRs que ajudamos a abrir no ESBMC** | seção 5.4 de `dados_para_o_artigo.md` (estado no GitHub) |
| **Comparação com mypy, Pylint e testes dos PRs** | `docs/pgene601/dados_do_artigo/comparacao/` |
| **Diário dos experimentos por fase** | [`docs/experimentos/README.md`](docs/experimentos/README.md) |
| **Apresentação final** | [`docs/pgene601/apresentacao_final/`](docs/pgene601/apresentacao_final/) |
| Código do pipeline | `src/research_pipeline/` (testes em `tests/`) |

## Como reproduzir

### 1. Ver os resultados sem rodar nada

Abra [`docs/pgene601/dados_do_artigo/README.md`](docs/pgene601/dados_do_artigo/README.md). Cada pasta diz em que parte
do artigo o dado é usado.

### 2. Preparar o ambiente

Precisa de Python 3.11 ou mais novo, do ESBMC-Python e de um LLM. As rodadas do artigo usaram o ESBMC 8.6.0
(commit `de72a905e0`, versões em [`docs/experimentos/ESBMC_VERSOES.md`](docs/experimentos/ESBMC_VERSOES.md)) e o
Claude Sonnet 5.5 pelo Claude Code (`--backend claude_cli`).

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
export LLM_ESBMC=/caminho/do/esbmc     # ou passe --esbmc-command
```

As chaves de API, se usar outro modelo, vão num `.env` (modelo em `.env.example`).
O replay em CPython exige Linux com Landlock e `libseccomp` (veja `docs/projeto/manutencao.md`).

### 3. Testes (não chamam LLM)

```bash
make test
```

### 4. Rodar os 47 defeitos

Ajuste o caminho do `ESBMC` no começo do script e rode:

```bash
scripts/rodar_47_ruido.sh                         # rodada de referência
scripts/rodar_47_repeticao_2026-11-28.sh          # repetição r2
scripts/rodar_47_repeticao_2026-11-28_r3.sh       # repetição r3
```

A rodada de referência custou cerca de US$ 42. A LLM não é determinística: por isso há as repetições r2 e r3,
que medem a variação entre execuções. As tabelas do artigo saem de `scripts/pgene601_tabela.py`,
`scripts/funil.py` e `scripts/pareado.py`.

### 5. Rodar o scan em um repositório

Sem `--yes`, o scan só conta as chamadas à LLM e não gasta nada. Com `--yes`, confirma o gasto.
`--resume` retoma uma rodada interrompida.

```bash
.venv/bin/python -u src/main.py --mode scan \
  --input ~/alvos/REPO --output-dir artifacts/scan/REPO \
  --scan-rank pagerank --scan-limit 40 \
  --scan-repository-context evidence --scan-prefilter --scan-dedupe \
  --backend claude_cli --synth-backend claude_cli --model sonnet \
  --esbmc-command /caminho/esbmc --bound 5 --timeout 180 --yes
```

Atalho com retomada: `scripts/scan_com_retomada.sh <repositório> <saída>`. Resumo de várias varreduras:
`scripts/relatorio_scans.py`. Antes de abrir issue de um achado, confira duplicatas, o contrato do projeto e se o
projeto não está arquivado.

## O que este repositório não tem

- Os programas de teste gerados (cerca de 300 MB) ficaram de fora. Eles são refeitos ao rodar o pipeline.
- Os relatórios da V1, o dataset de code smells e a coleta do BugsInPy estão na branch `feat/qualificacao`.
- O README completo do pipeline (V1, métricas, estrutura) está em
  [`docs/projeto/README_PIPELINE_COMPLETO.md`](docs/projeto/README_PIPELINE_COMPLETO.md).

## Uso de IA

O uso de IA neste trabalho está declarado no artigo. No `artigo.tex`, cada trecho em que a IA escreveu, montou
ou revisou aparece numa caixa colorida (`\caixasiafalse` no preâmbulo esconde as caixas).
