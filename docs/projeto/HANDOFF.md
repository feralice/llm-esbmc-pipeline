# Handoff (atualizado em 22/12/2026)

## Atualização de 22/12/2026 (arrumação, sem rodar experimento)

- **Pastas:** documentos antigos foram para `docs/historico/planejamento/`, leituras para `docs/literatura/`, relatos de
  scan para `docs/experimentos/scans/`, e `docs/superpowers/` foi juntada a `docs/desenho/`. Índices: `docs/README.md` e
  `scripts/README.md`. Nada foi apagado.
- **ESBMC:** `~/esbmc-master` está no master de 22/12 (`c5ba260110`, 8.9.0), com Bitwuzla (padrão) e Z3; testes de integração
  passaram. Antes estava no branch de um PR e só com Z3. Para atualizar: `bash scripts/atualizar_esbmc.sh --execute`.
- **BugsInPy em blocos (Fernanda, 22/12: "ir aos poucos e ir vendo as melhorias"):** cada bloco roda inteiro no Sonnet 5.5 e no
  Opus 5.5, com `scripts/base_bugsinpy_2026-12-22.sh BLOCO REPETICAO MODELO`. Depois de cada bloco: ver onde cada bug parou, separar
  melhoria do pipeline de limite do ESBMC, e só então seguir. Registro no fim de `docs/experimentos/README.md`.
- **Filas de scan:** nenhuma rodando. `aws-sdk-pandas` parou em 22/41 no Claude (limite semanal).
- O texto abaixo é de 20/12; onde houver conflito, vale esta seção.

## PARADO AQUI: 20/12/2026 (para qualquer agente continuar: Claude, Codex, Antigravity, OpenCode)

Fernanda pediu: "deixe um .md pra quando seus tokens terminarem outro continuar". Leia antes o `AGENTS.md`/`CLAUDE.md`.
Objetivo dela agora: **achar o máximo de bugs reais nos projetos da Amazon com o pipeline**, **registrar tudo para a
quali** e **preparar os próximos passos com o orientador** (`docs/projeto/RESUMO_PARA_ORIENTADOR_2026-12-20.md` e `.docx`).
Registro anterior: `docs/experimentos/registro_2026-12-19.md`.

### Atualização de 20/12/2026
- **Pente fino concluído no `aws-lambda-builders` (38 `LLM_ONLY` + 7 `held`):** 1 bug real reproduzido de ponta a ponta
  (`artifacts/scan_amazon_codex_2026-12-15/repro_alb_utf8/repro.py`) e aberto com ok de Fernanda como
  **`aws/aws-lambda-builders#1004`** (veio de `held`: `open()` sem `encoding="utf-8"` em `lockfile_closure.py` e
  `nodejs_npm/utils.py`, quebrando builds ou vazando `devDependencies` no Windows). Agora são **6 bugs reais abertos na AWS**.
  Triagem anotada em `artifacts/scan_amazon_codex_2026-12-15/triagem_noite_2026-12-19.md`.
- **Quatro melhorias implementadas, testadas e registradas no pipeline (M18 a M21):**
  - **M18 (`cface2e`):** reforço dos filtros de falsos positivos no `CONFIRMED` (`partial_timeout` passa pelos filtros,
    `INVENTED_NONE` rastreia laços sobre coleções e `null` de JSON, `_Opaque` vira `DEPENDS_ON_LIBRARY`). Medição
    offline sem LLM em 5 scans AWS: 5 de 8 `CONFIRMED` falsos positivos filtrados (62,5%), mantendo `botocore#3917`.
  - **M19 (`0295187`):** leitor de `Violated property:` ignora linhas `called from ...` do ESBMC 8.9+ (3 de 3 amostras
    `artifact` no ESBMC 8.9.0 recuperaram o veredito real `violation` com aumento automático de `--unwind`).
  - **M20 / B30 (`d1aaa71`):** flag `--cpython-fallback` (desligada por padrão, ligada no perfil `completo`). Quando o
    ESBMC recusa ou não decide, reexecuta no CPython confinado (sem rede) com os filtros de valores inventados e marca
    como `REPRODUCED_CPYTHON` (separado de `CONFIRMED`). Medição offline sem LLM: `chalice` 31 `LLM_ONLY` -> 7 falsos
    positivos barrados e 3 `REPRODUCED_CPYTHON` (2 na função real de `aws/chalice#2222`); `aws-lambda-builders` 38 ->
    3 `DEPENDS_ON_LIBRARY` e 3 `REPRODUCED_CPYTHON`.
  - **M21 (`c4fda2c`):** suporte universal a qualquer LLM/SLM (`--backend openai_compat` com `--base-url`/`LLM_BASE_URL`,
    leitura de `OLLAMA_BASE_URL`, remoção de `<think>...</think>` na síntese, fallback automático quando um servidor
    rejeita `response_format`), prompt caching (`cache_control: {"type": "ephemeral"}`) e retry na API Anthropic,
    higiene de segurança (`.env` `chmod 600`, `.aws/` no `.gitignore`), `CITATION.cff`, `README.md` e `TUTORIAL.md`
    atualizados e `analise-verificao-formal.md` movido para `docs/historico/`. Suíte completa: 2331 passam, 0 falhas.
- **Resumo para o orientador atualizado e convertido para `.docx`:** `docs/projeto/RESUMO_PARA_ORIENTADOR_2026-12-20.md`
  e `docs/projeto/RESUMO_PARA_ORIENTADOR_2026-12-20.docx` (pronto para subir no Google Docs via `scripts/md_para_docx.py`).
- **Comparação `esbmc-88-vs-master` concluída (19/12 21:39, 307 programas de 5 scans):** resumo completo em
  `artifacts/esbmc_88_vs_master_2026-12-19/resumo_2026-12-20.md`.
- **`esbmc#12543` (`Exception.args`):** o PR `#12571` (de `adilanwar2399`) já foi **mergeado no `master` do ESBMC em 19/12**.
- **Fila do Claude (`fila-claude-1912c`):** terminou em 20/12 15:53 após atingir o **limite semanal** em 22/41 do
  `aws-sdk-pandas` (renova em 21/12 00:00). Codex segue pausado até 24/12 15:21.

### Regras que valem (dela)
- Português, palavras simples, uma pergunta por vez; decisões científicas são dela.
- Commit só com pedido dela. Push só com ok explícito (o `master` do GitHub é público).
- **Issue só com ok dela.** Antes de abrir: ler o modelo do repositório (`.github/ISSUE_TEMPLATE/`) e escrever nas
  seções dele; testar no ESBMC **master do dia** (`~/esbmc-hoje`, ver abaixo) se for issue do ESBMC; procurar
  duplicata (issues e PRs abertos e fechados). Citar o ESBMC na issue só quando ele de fato confirmou o bug.
  Achado de segurança da AWS vai pelo canal privado, não por issue pública.
- Toda issue nova: acrescentar uma linha em `docs/experimentos/issues_origem.csv` e rodar
  `.venv/bin/python scripts/mapa_issues.py` (gera `docs/experimentos/ISSUES.md`).
- Todo scan/melhoria: `docs/experimentos/melhorias_scan.csv` + `.venv/bin/python scripts/mapa_scans.py`
  (gera `docs/experimentos/MAPA_SCANS.md`).
- **Não deixar arquivo versionado alterado na pasta principal enquanto um scan roda dela**: o scan registra
  `dirty: True` no `execucoes.jsonl`. Editar numa worktree (`git worktree add ../llm_esbmc_dev ...`, com
  `ln -s ../llm_esbmc/.venv .venv`) ou esperar a fila parar entre repositórios.

### O que está rodando (unidades systemd do usuário; `systemctl --user status <nome>`)
- `fila-claude-1912c` (agendada; a b parou no limite): scans da Amazon com `claude_cli`, script `artifacts/scan_amazon_claude_2026-12-19/fila.sh`
  (aws-sdk-pandas, depois powertools; retoma do checkpoint; espera 1 h quando bate no limite). Log:
  `artifacts/scan_amazon_claude_2026-12-19/fila.log`. A cota do Claude é a mesma da conversa e de subagentes.
- `esbmc-88-vs-master`: compara ESBMC 8.8 × master 9333e84 nos programas de 7 scans, sem LLM
  (`artifacts/esbmc_88_vs_master_2026-12-19/comparar.py`, resultados em `resultados.jsonl`, retomável). Fernanda
  escolheu "repetir com o master". Quando acabar: contar o que mudou (recusa→veredito, alarme sumiu) e separar
  mudança por correção de mudança por tempo/acaso (o 8.8 foi rodado de novo como controle).
- Subagente preparando o PR da **esbmc#12543** no branch `python-exception-args-12543` de `~/esbmc-hoje`
  (mudança em `src/python-frontend/converter/converter_expr.cpp` + testes `regression/python/github_12543*`).
  Regra: PR só se a suíte `regression/python` não piorar em relação ao master; push só para o remoto `fork`
  (feralice/esbmc), nunca para `origin`. #10207 (`bytearray`): só avaliar viabilidade.

### Parado
- Codex: **limite semanal até 24/12 15:21**. Faltam no Codex: aws-sdk-pandas (checkpoint), powertools, botocore
  (22/64). Retomar com `bash artifacts/scan_amazon_codex_2026-12-15/fila5_retomada.sh` (pula quem tem
  `scan_report.json`; botocore usa a cópia `../llm_esbmc_3a77d82` e o script `scan_botocore_sem_perfil.sh`).
  Apagar `../llm_esbmc_3a77d82` só depois que o botocore terminar.

### Como achar bugs (o que funcionou)
- Os CONFIRMED dos scans da Amazon foram quase todos falsos positivos (valor inventado pelo harness).
- Dos 5 bugs reais abertos (boto3#4891, botocore#3915, #3917, chalice#2220, #2222), 4 vieram de suspeitas que o
  ESBMC não decidiu (`LLM_ONLY`, `held`) ou da leitura do código. Então, a cada scan terminado:
  1. triar os CONFIRMED/ESBMC_MISSED/VALUE_VIOLATION no código real (anotar em
     `artifacts/scan_amazon_codex_2026-12-15/triagem_noite_2026-12-19.md` ou num arquivo novo do dia);
  2. **pente fino nas `LLM_ONLY` e `held`** que mexem com entrada externa: ler o código, achar o chamador real,
     reproduzir no código real (botocore com `Stubber`, sem conta AWS); descartar o que depende de valor inventado.
  3. Bug real e sem duplicata: escrever a issue no modelo do repositório e pedir o ok dela.
- Pente fino já feito: aws-cli, chalice, sagemaker, aws-sam-cli (parcial). Falta: LLM_ONLY do aws-lambda-builders
  (lista em `scan_report.json`), e todos os scans novos.

### Pendências e decisões abertas
- B30 (reexecutar no CPython as suspeitas que o ESBMC recusa): registrada em `docs/projeto/IDEIAS_EVOLUCAO.md`;
  Fernanda pediu que seja **automática** no pipeline. Não implementada. Fazer numa worktree, com testes.
- Pergunta em aberto para ela: orquestrador Codex/Claude/Gemini, trocar **por scan** (recomendado: cada scan num
  modelo só, comparável) ou por chamada; objetivo é achar o máximo de bugs ou comparar modelos?
- `../llm_esbmc_3a77d82`: apagar quando o botocore do Codex terminar. `~/esbmc-hoje`: worktree do ESBMC master
  (wrapper `~/esbmc-hoje/esbmc.sh`, mesmas opções do 8.8; recompilar: `git -C ~/esbmc-hoje pull`; `ninja -C
  ~/esbmc-hoje/build -j3 esbmc` dentro de `systemd-run --user -p MemoryMax=6G`).
- botocore#3915 usa títulos próprios, fora do modelo do botocore; reescrever só se ela quiser.
