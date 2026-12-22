# Tutorial: Execução do Pipeline

> **Nota:** A V2 é o fluxo principal atual (`--mode hybrid`, `--mode benchmark` e `--mode scan`). O código da V1 foi removido; os resultados e o dataset da V1 continuam em `archive/` e `dataset/v1_sintetico/`.

## Pré-requisitos

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env          # preencha apenas a chave do provedor que for usar
chmod 600 .env
```

Para instalar também o ESBMC v8.8 oficial com verificação de `sha256` (Linux x86_64 ou WSL):

```bash
bash extension/instalar.sh
```

Verifique o ambiente e rode os testes offline (não chamam APIs pagas):

```bash
# mostra qual ESBMC o pipeline vai usar e a versão dele
"$(PYTHONPATH=src .venv/bin/python -c 'from research_pipeline.verification.esbmc_runner import DEFAULT_ESBMC; print(DEFAULT_ESBMC)')" --version
.venv/bin/python -m pytest -q
```

Para executar testes que chamam APIs reais, use `.venv/bin/python -m pytest -m live_llm -q`.

---

## 1. Escanear qualquer repositório, arquivo ou função (`--mode scan`)

Sem `--yes`, o comando apenas monta o grafo de chamadas, escolhe as funções e mostra o plano, sem gastar nada:

```bash
PYTHONPATH=src .venv/bin/python src/main.py --mode scan \
  --input /caminho/do/projeto \
  --output-dir artifacts/scan/meu-projeto \
  --profile completo \
  --scan-rank pagerank --scan-limit 20 \
  --backend openai_compat --base-url http://localhost:1234/v1 --model qwen2.5-coder:7b \
  --bound 5 --timeout 180
```

Repita o comando com `--yes` para executar as chamadas à LLM e ao ESBMC. Para retomar uma rodada interrompida na mesma pasta, adicione `--resume`.

Você também pode usar o atalho instalável (`pip install -e .`):

```bash
llm-esbmc scan /caminho/do/projeto --backend ollama --model qwen2.5-coder:7b --limit 10
```

Ao final, o pipeline gera `scan_report.json`, `relatorio.md`, `relatorio.html` (abre direto no navegador, sem servidor) e `relatorio_detalhado.md`.

---

## 2. Benchmark V2 ponta a ponta (`--mode hybrid` / `--mode benchmark`)

Mede o método completo em um conjunto com gabarito: a LLM recebe o recorte de cada função, aponta a expressão suspeita, e o motor de verificação confirma no arquivo completo.

```bash
PYTHONPATH=src .venv/bin/python src/main.py \
  --mode hybrid --v2-stage end-to-end \
  --input dataset/bugs_reais/funcao_com_bug \
  --ground-truth dataset/bugs_reais/ground_truths.json \
  --verification-sources dataset/bugs_reais/arquivo_com_bug \
  --backend openai --model gpt-4o-mini --synth-backend openai --synth-model gpt-4o-mini \
  --bound 5 --timeout 180 \
  --output-dir artifacts/v2/e2e
```

Saídas: `v2_verify_report.json`, `v2_checkpoint.json`, `programs/` (cada programa verificado) e `llm_telemetry.json`. Para retomar, repita o comando com `--resume`.

### Variantes úteis para experimentos

- `--v2-stage synthesis`: usa as hipóteses do gabarito para medir só a verificação.
- `--v2-stage detection`: para depois da detecção, para comparar prompts sem gastar ESBMC.
- `--profile congelado`: experimento isolado e comparável (uma mudança por vez).
- `--spec-strategy resample`: amostras independentes com o mesmo orçamento (linha de base do reparo).
- `--verification-sources dataset/bugs_reais/arquivo_corrigido --verification-sources-strict`: controle negativo nas versões corrigidas.
- `--detection-cache artifacts/cache_deteccao`: reaproveita detecções idênticas sem repetir chamadas à LLM.
- `.venv/bin/python scripts/v2_reverdict.py <relatório>`: recalcula vereditos sem chamar LLM nem ESBMC.

---

## 3. Referência de modos e backends (qualquer LLM ou SLM)

### Modos (`--mode`)

| Modo | O que faz |
|---|---|
| `hybrid` | V2: detecção pela LLM e motor de verificação formal. |
| `benchmark` | Igual a `hybrid`, mas fixa `--v2-stage end-to-end` e exige `--ground-truth`. |
| `scan` | Varre um repositório, arquivo `.py` ou `arquivo.py::função`. Sem `--yes`, só simula. |

### Backends (`--backend`, `--synth-backend`, `--agent-backend`)

| Backend | Onde roda | Configuração necessária |
|---|---|---|
| `openai` | API OpenAI | `OPENAI_API_KEY` |
| `anthropic` | API Anthropic (com prompt caching no prompt de sistema) | `ANTHROPIC_API_KEY` |
| `google` | API Gemini | `GEMINI_API_KEY` |
| `ollama` | Ollama local (SLMs como `qwen2.5-coder:7b`, `deepseek-r1:7b`) | `OLLAMA_BASE_URL` ou `--ollama-base-url` (padrão `http://localhost:11434/v1`) |
| `openai_compat` | Qualquer servidor compatível com OpenAI (vLLM, LM Studio, llama.cpp, OpenRouter, Groq, DeepSeek API) | `--base-url` (ou `LLM_BASE_URL`), `--model` e opcionalmente `--api-key` (ou `LLM_API_KEY`) |
| `codex` | `codex exec` local | Assinatura ChatGPT/Codex (`codex login`), sem chave de API |
| `claude_cli` | `claude -p` local | Assinatura Claude (`claude`), sem chave de API |

Combinações mistas funcionam em qualquer modo, por exemplo:
- Detectar com um modelo local barato e sintetizar com outro: `--backend ollama --model qwen2.5-coder:7b --synth-backend openai_compat --base-url https://openrouter.ai/api/v1 --synth-model ...`
- Usar assinatura local nas duas etapas: `--backend claude_cli --synth-backend claude_cli` ou `--backend codex --synth-backend codex`.

Modelos locais de raciocínio (como `deepseek-r1` e `qwen3`) que retornam blocos `<think>...</think>` e servidores que não suportam `response_format={"type": "json_object"}` são tratados automaticamente nas etapas de detecção e síntese.

---

## 4. V1 (histórico)

A V1 (fluxos A/B/C, benchmark V1 e ensemble) foi removida do código executável. Os resultados continuam em `archive/v1_reports/json/v1_benchmark/` e `archive/v1_logs/`, o dataset em `dataset/v1_sintetico/` e a descrição em `docs/historico/v1/`.
