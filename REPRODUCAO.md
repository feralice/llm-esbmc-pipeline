# Como reproduzir o trabalho da PGENE601

Este roteiro leva do zero até os números do artigo (`docs/pgene601/artigo/artigo.pdf`).
Há três níveis, do mais barato ao mais caro. O nível 1 não gasta nada e não precisa de ESBMC nem de LLM.

**Em uma frase:** um modelo de linguagem (LLM) aponta onde pode haver um defeito em código Python; o verificador
ESBMC-Python tenta provar que o erro acontece; o erro é executado no CPython (o interpretador padrão) para conferir.
Foi avaliado em 47 defeitos reais de projetos ciberfísicos (dados que se comunicam com hardware, barramentos e protocolos).

## O que há no repositório

| Pasta | Conteúdo |
|---|---|
| `src/research_pipeline/` | código do pipeline (`src/main.py` é a porta de entrada) |
| `tests/` | testes automáticos; não chamam LLM |
| `dataset/disciplina_pgene601/` | os 47 defeitos: código com bug, código corrigido, gabarito, patches |
| `docs/pgene601/dados_do_artigo/` | relatórios que sustentam os números do artigo (rodadas, varreduras, mypy, Pylint, pytest) |
| `docs/pgene601/artigo/` | PDF do artigo, mapa "número do artigo → arquivo" (`mapa_dados.md`) |
| `docs/pgene601/apresentacao_final/` | apresentação final |
| `scripts/` | rodadas dos 47, varreduras, tabelas |
| `docs/projeto/ORIGEM_DOS_47_BUGS.md` | de qual pull request de correção veio cada defeito |

O que ficou de fora: os programas de teste (*harnesses*) que o pipeline gera a cada rodada (cerca de 300 MB, são refeitos ao rodar) e os resultados brutos de `artifacts/`, que não estão no Git.

Nesta branch (`feat/qualificacao`) também estão os datasets e documentos das fases anteriores (`dataset/bugs_reais`, V1, histórico dos experimentos). A branch `feat/disciplina-pgene601` é a versão enxuta entregue na disciplina.

## Nível 1: conferir os resultados (sem custo)

Precisa só de Python 3.11 ou mais novo.

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
```

Recalcular onde cada um dos 47 defeitos parou na rodada de referência (16/11/2026):

```bash
R=docs/pgene601/dados_do_artigo/rodadas
python scripts/funil.py $R/congelado-2026-11-16-r1 dataset/disciplina_pgene601/ground_truths.json
```

Resultado esperado: `Bugs com hipótese certa: 36 de 47` e `CONFIRMED: 8`. Para as repetições, troque a pasta por
`congelado-2026-11-28-r2` (esperado 34 de 47 e 6 confirmados) ou `congelado-2026-11-28-r3` (35 de 47 e 7 confirmados).
A diferença entre as três rodadas é a variação natural da LLM, que não é determinística.

Cada pasta de `dados_do_artigo/` diz em que parte do artigo o dado é usado (veja o `README.md` dela).
Os arquivos têm caminhos locais (`/home/fernanda/...`); não há chaves nem senhas.

## Nível 2: testes do código (sem custo)

```bash
make check       # ruff + mypy + pytest (sem chamadas a LLMs)
```

Estado medido nesta branch (`feat/qualificacao`) em 21/12/2026 (Linux/WSL x86_64 com Landlock/userns, Python 3.14): `ruff` e `mypy` sem erros; suíte `pytest` completa sem falhas (testes de integração que dependem de binário local do ESBMC são pulados automaticamente se o ESBMC não estiver instalado). Em contêineres ou ambientes sem suporte do kernel a *user/network namespaces*, os testes de confinamento de rede (`test_verify_confinement.py` e `test_verify_differential.py`) falham fechado por desenho.

Você também pode testar o pipeline em uma pasta pequena sem gastar nenhum token (modo simulação, sem `--yes`):

```bash
mkdir -p /tmp/demo_esbmc
printf 'def divide(a: int, b: int) -> float:\n    return a / b\n' > /tmp/demo_esbmc/calc.py
.venv/bin/llm-esbmc scan /tmp/demo_esbmc --backend ollama --model qwen2.5-coder:7b --limit 5
```

## Nível 3: rodar de novo o pipeline (gasta dinheiro e tempo)

Precisa de:

- **ESBMC-Python.** Para instalar rapidamente o ESBMC v8.8 oficial (com verificação de `sha256`), o ambiente `.venv` e o comando `llm-esbmc` em Linux x86_64/WSL, rode `bash extension/instalar.sh`. As rodadas do artigo PGENE601 usaram o ESBMC 8.6.0, commit `de72a905e0` (versões em `docs/experimentos/ESBMC_VERSOES.md`); compile esse commit ou passe outro via `LLM_ESBMC=/caminho/esbmc` ou `--esbmc-command` (outro commit pode mudar os resultados).
- **Um LLM ou SLM.** O artigo usou o Claude Sonnet 5.5 pelo Claude Code (`--backend claude_cli`, que usa `claude -p` e a assinatura já paga). Outros backends suportados: `openai`, `anthropic`, `google`, `ollama`, `openai_compat` (vLLM, LM Studio, llama.cpp, OpenRouter, Groq, DeepSeek) e `codex` (ver `.env.example` e `TUTORIAL.md`).
- **Linux com Landlock e `libseccomp`**, para o replay em CPython isolado (veja `docs/projeto/manutencao.md`).

### Os 47 defeitos

Exporte `LLM_ESBMC=/caminho/do/seu/esbmc` (ou deixe o padrão `~/esbmc-oficial-v8.8/esbmc.sh` instalado por `extension/instalar.sh`) e rode:

```bash
scripts/rodar_47_ruido.sh                         # rodada de referência (r1); custou cerca de US$ 42
scripts/rodar_47_repeticao_2026-11-28.sh          # repetição r2
scripts/rodar_47_repeticao_2026-11-28_r3.sh       # repetição r3
```

O comando central (o que o script chama) é:

```bash
D=dataset/disciplina_pgene601
PYTHONPATH=src python src/main.py --mode hybrid --v2-stage end-to-end \
  --input $D/funcao_com_bug --ground-truth $D/ground_truths.json \
  --verification-sources $D/arquivo_com_bug --fixed-sources $D/arquivo_corrigido \
  --v2-variants A1,A2 --backend claude_cli --model claude-sonnet-5-5 \
  --synth-backend claude_cli --synth-model claude-sonnet-5-5 --profile congelado \
  --esbmc-command /caminho/esbmc --bound 5 --timeout 180 \
  --output-dir artifacts/pgene601/minha-rodada
```

Para retomar uma rodada interrompida, repita o comando com `--resume`. Ao terminar, confira com `scripts/funil.py` (nível 1).
Cada rodada deve ser registrada (data, comando, commit do pipeline, versão do ESBMC, modelo, tokens e custo); veja `AGENTS.md`.

### Varrer um repositório (scan)

Sem `--yes`, o scan só conta as chamadas à LLM e não gasta nada. Com `--yes`, confirma o gasto.

```bash
python -u src/main.py --mode scan \
  --input ~/alvos/REPO --output-dir artifacts/scan/REPO \
  --scan-rank pagerank --scan-limit 40 \
  --scan-repository-context evidence --scan-prefilter --scan-dedupe \
  --backend claude_cli --synth-backend claude_cli --model sonnet \
  --esbmc-command /caminho/esbmc --bound 5 --timeout 180 --yes
```

Atalho com retomada: `scripts/scan_com_retomada.sh <repositório> <saída>`. Resumo de várias varreduras:
`scripts/relatorio_scans.py`. Antes de abrir issue de um achado, confira duplicatas, o contrato do projeto e se o projeto
está arquivado.

## Limites desta reprodução

- A LLM não é determinística. Mesmo com a mesma configuração, os números mudam um pouco (por isso há r2 e r3).
- Rodadas depois de 06/11 não são fora da amostra: os 47 defeitos guiaram correções do pipeline (veja o artigo).
- `scripts/pareado.py` lê caminhos gravados dentro de cada rodada e deu "0 de 0" nas repetições r2 e r3 desta cópia dos
  dados; só `scripts/funil.py` foi conferido contra os números acima.
- Os programas gerados em cada rodada não estão aqui; só relatórios, respostas da LLM (`v2_checkpoint.json`) e telemetria.
