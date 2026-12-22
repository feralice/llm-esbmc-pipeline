# llm-esbmc-pipeline

Pipeline de pesquisa que combina análise semântica por modelos de linguagem (LLMs e SLMs locais) com verificação formal por Bounded Model Checking (**ESBMC-Python**) e reexecução isolada em CPython para detectar e confirmar bugs de runtime em código Python real.

> **Contexto:** Dissertação de mestrado no PPGINF, área de Verificação de Software e Sistemas.
> Investiga se a verificação formal com o ESBMC remove os alarmes falsos de LLMs sem perder bugs reais, e qual forma de montar o programa de teste (*harness*) confirma mais defeitos sem esconder falhas.

---

## Início rápido (3 passos, qualquer LLM ou SLM)

**Requisitos:** Linux x86_64 (ou WSL no Windows), Python 3.11+ e `libseccomp.so.2` (para o replay isolado com Landlock). Nenhum SDK de LLM é obrigatório: as chamadas HTTP usam apenas a biblioteca padrão (`urllib`).

```bash
# 1. Instalar ambiente Python, comando `llm-esbmc` e ESBMC v8.8 oficial (com conferência de sha256)
git clone https://github.com/feralice/llm-esbmc-pipeline.git
cd llm-esbmc-pipeline
bash extension/instalar.sh

# 2. Simular um scan (sem gastar tokens: só monta o grafo e seleciona as funções)
.venv/bin/llm-esbmc scan /caminho/do/projeto \
  --backend ollama --model qwen2.5-coder:7b --limit 10

# 3. Executar de verdade adicionando --yes (gera relatorio.md e relatorio.html)
```

> **Sem gastar tokens nem instalar o ESBMC:** você já pode conferir os resultados publicados e rodar os testes offline seguindo [`REPRODUCAO.md`](REPRODUCAO.md) (Níveis 1 e 2).

### Exemplos prontos com diferentes LLMs e SLMs

| Cenário | Flags de modelo |
|---|---|
| **SLM local no Ollama** | `--backend ollama --model qwen2.5-coder:7b` (ou `deepseek-r1:7b`) |
| **vLLM / LM Studio / llama.cpp** | `--backend openai_compat --base-url http://localhost:1234/v1 --model <nome>` |
| **OpenRouter / Groq / DeepSeek API** | `--backend openai_compat --base-url https://openrouter.ai/api/v1 --model <nome>` (com `LLM_API_KEY` no `.env`) |
| **OpenAI API** | `--backend openai --model gpt-4o-mini` (com `OPENAI_API_KEY`) |
| **Anthropic API (com prompt caching)** | `--backend anthropic --model claude-sonnet-5-5` (com `ANTHROPIC_API_KEY`) |
| **Gemini API** | `--backend google --model gemini-2.5-flash` (com `GEMINI_API_KEY`) |
| **Assinatura Claude Code / Codex CLI** | `--backend claude_cli --synth-backend claude_cli` ou `--backend codex --synth-backend codex` |

Também é possível instalar o comando de terminal (`pip install -e .`) e rodar `llm-esbmc scan <pasta> --backend ollama --model qwen2.5-coder:7b`, ou usar a extensão `/verify` no Claude Code (ver [`extension/README.md`](extension/README.md)).

---

## Como o pipeline funciona (V2)

O fluxo principal é a **V2**: a LLM aponta a função e a expressão suspeita no código real, o pipeline monta o programa de verificação de forma determinística (a LLM escreve apenas um JSON com os tipos das entradas), o ESBMC busca uma entrada concreta que dispara o erro e o CPython confinado valida a exceção.

```mermaid
flowchart TD
    A["Código Python real"] --> B["LLM/SLM aponta função e expressão suspeita"]
    B --> C["AST confere que a expressão existe na função"]
    C --> D["Recorte verbatim + stubs de bibliotecas + estado do objeto"]
    D --> E["LLM/SLM descreve tipos das entradas em JSON"]
    E --> F["Harness montado por código determinístico"]
    F --> G["ESBMC-Python"]
    G --> H["Reexecução isolada no CPython (Landlock + seccomp)"]
    H --> I["Filtros de valor inventado + entrada pública"]
    I --> J["Veredito e relatório (JSON, Markdown e HTML)"]
    G -- "erro de conversão" --> E
    G -- "recusa / timeout" --> K["Escada de simplificação (opcional) / Fallback CPython (opcional)"]
    K --> J
```

### Regras centrais do método

Detalhes completos em [`docs/desenho/motor_verify.md`](docs/desenho/motor_verify.md):

- **Hipótese congelada:** localização e expressão suspeita não mudam entre tentativas.
- **LLM não escreve código no motor:** devolve apenas um JSON com tipos, pré-condições e retornos de bibliotecas ausentes. O harness é gerado por código determinístico.
- **Código original sem alteração lógica:** adaptações (estado do objeto, stubs de bibliotecas, formatação `%`) são determinísticas e registradas em `transforms`.
- **Confirmação exige acordo:** `CONFIRMED` exige violação no ESBMC **e** reprodução da mesma exceção na mesma linha no CPython confinado. Quando o ESBMC recusa e `--cpython-fallback` está ligado, uma reprodução apenas no CPython recebe o veredito separado `REPRODUCED_CPYTHON` (nunca se mistura com `CONFIRMED`).
- **Filtros de falsos positivos (opcionais / ligados em `--profile completo`):** marcam confirmações que dependem de `None` inventado (`INVENTED_NONE`), chave de dicionário inventada (`INVENTED_KEY`), stub de biblioteca ou objeto opaco (`DEPENDS_ON_LIBRARY`) ou exceção já capturada por chamadores, além de conferir reprodução pela entrada pública (`--public-entry-check`).
- **Rigor experimental:** em experimentos científicos controlados, as flags novas ficam desligadas por padrão para permitir comparar uma mudança por vez (ou use `--profile congelado`). Para varreduras de uso prático e extensão, `--profile completo` liga todos os filtros e otimizações de custo juntos.

### Principais vereditos

Os relatórios agrupam os vereditos detalhados em **5 grupos** (definidos em [`src/research_pipeline/verify/verdict_groups.py`](src/research_pipeline/verify/verdict_groups.py)):

| Veredito | Significado |
|---|---|
| `CONFIRMED` | ESBMC e CPython reproduzem a mesma exceção na linha da hipótese |
| `REPRODUCED_CPYTHON` | ESBMC recusou o programa, mas o CPython confinado reproduziu a exceção na linha (separado de `CONFIRMED`) |
| `ESBMC_MISSED` | CPython reproduz o bug e o ESBMC não detecta (falso negativo do verificador) |
| `UNVALIDATED` / `OTHER_FAILURE` | ESBMC aponta violação que o CPython não reproduz, ou que falha em outra linha |
| `INVENTED_NONE` / `INVENTED_KEY` / `DEPENDS_ON_LIBRARY` | Violação reproduzida, mas dependente de valor inventado pelo harness ou de stub externo (pista, não bug) |
| `NOT_CONFIRMED` / `SIMPLIFIED_INCONCLUSIVE` | Nenhuma violação encontrada no bound; após simplificação pela escada vale apenas como inconclusivo |
| `UNSUPPORTED` / `MISSING_DEPENDENCY` | Limite do ESBMC-Python ou dependência externa ausente |
| `ESBMC_TIMEOUT` / `ESBMC_OUT_OF_MEMORY` / `ESBMC_ERROR` | Tempo esgotado, falta de memória ou erro interno do verificador |
| `SPEC_FAILED` / `GROUNDING_FAILED` | Especificação JSON inválida ou expressão inexistente na AST |

---

## Modos de execução

| Fluxo | Modo | Descrição |
|---|---|---|
| **V2 (benchmark/pesquisa)** | `--mode hybrid` / `--mode benchmark` | Detecção e verificação sobre datasets com gabarito e controle negativo (versões corrigidas) |
| **Scan (projetos reais)** | `--mode scan` | Varre um repositório, arquivo `.py` ou `arquivo.py::função` com grafo de chamadas, relatório Markdown e HTML |

### Rodar um scan em um repositório

Sem `--yes`, o scan só estima e salva a seleção de funções sem gastar chamadas. Com `--yes`, executa; com `--resume`, retoma do checkpoint.

```bash
PYTHONPATH=src .venv/bin/python -u src/main.py --mode scan \
  --input /caminho/do/repo --output-dir artifacts/scan/repo \
  --profile completo \
  --scan-rank pagerank --scan-limit 40 \
  --scan-repository-context evidence \
  --backend claude_cli --synth-backend claude_cli --model sonnet \
  --bound 5 --timeout 180 --yes
```

Sem `--esbmc-command`, o pipeline procura o ESBMC nesta ordem: variável `LLM_ESBMC`, `~/esbmc-master/esbmc.sh` (o mais novo, usado nos experimentos), `~/esbmc-oficial-v8.8/esbmc.sh` (instalado por `extension/instalar.sh`) e o `esbmc` do `PATH`.

Opções úteis: `--scan-duplicates` (busca issues/PRs no GitHub via `gh`), `--scan-skip N`, `--scan-only FUNÇÃO`, `--scan-focus "texto"`, `--scan-verify agent`, `--cpython-fallback`, `--workers N`.

### Rodar o benchmark V2 ponta a ponta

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

---

## Economia de tokens e suporte a SLMs

- **Prompt caching na API da Anthropic:** o prompt de sistema fixo envia `cache_control: {"type": "ephemeral"}` na detecção e na síntese, reduzindo o custo dos tokens fixos repetidos sem alterar o texto do prompt.
- **Prompts ordenados para cache automático:** instruções fixas vêm sempre no topo e o código dinâmico no fim, favorecendo também o cache automático da OpenAI.
- **Controles de orçamento em scans:** `--max-hypotheses-per-function 2`, `--stop-repeated-repair` (interrompe reparos repetidos quando especificação e erro do ESBMC não mudam), `--scan-dedupe`, `--scan-prefilter`, `--detection-cache DIR` e `--codex-lean`.
- **Compatibilidade com SLMs locais:** blocos `<think>...</think>` de modelos de raciocínio (`deepseek-r1`, `qwen3`) são removidos automaticamente tanto na detecção quanto na síntese, e servidores compatíveis com OpenAI que rejeitam `response_format={"type": "json_object"}` recebem fallback automático sem esse parâmetro.

---

## Segurança e isolamento

- **Replay confinado no CPython:** os workers exigem Linux x86_64/aarch64 com Landlock ABI >= 3 e `libseccomp.so.2`, restringindo escrita ao diretório temporário (e `/dev/null`) e bloqueando alterações de metadados, novos processos e conexões de rede. Se o host não oferecer essa contenção, o replay falha fechado (`unavailable`). Ver [`docs/projeto/manutencao.md`](docs/projeto/manutencao.md).
- **Chaves locais:** copie `.env.example` para `.env`, proteja com `chmod 600 .env` e nunca versione `.env`. Os backends `claude_cli` e `codex` usam o login local da CLI sem exigir chave de API (e `claude_cli` remove `ANTHROPIC_API_KEY` do ambiente do subprocesso).

---

## Datasets e reprodutibilidade

O mapa completo dos datasets está em [`dataset/README.md`](dataset/README.md):

- **`dataset/bugs_reais/`:** bugs reais de projetos públicos Python (BugsInPy e commits/PRs validados), com recorte da função, arquivo completo com bug, arquivo corrigido (controle negativo), patches e proveniência em `manifest.json`.
- **`dataset/disciplina_pgene601/`:** 47 bugs reais de sistemas ciberfísicos avaliados no artigo da disciplina (roteiro completo em [`REPRODUCAO.md`](REPRODUCAO.md)).
- **`dataset/coleta_bugsinpy/`**, **`dataset/code_smell/`** e **`dataset/v1_sintetico/`** (legado V1, 70 arquivos sintéticos).

Resultados e mapas rastreáveis de experimentos e issues:
- [`docs/experimentos/MAPA_SCANS.md`](docs/experimentos/MAPA_SCANS.md): mapa de rodadas de scan e melhorias do pipeline (M1 a M21+).
- [`docs/experimentos/ISSUES.md`](docs/experimentos/ISSUES.md): registro de bugs reais reportados em projetos analisados e issues abertas no ESBMC-Python.
- [`REPRODUCAO.md`](REPRODUCAO.md): roteiro em três níveis (sem custo, testes, execução completa).

---

## Estrutura do projeto

```text
llm-esbmc-pipeline/
├── src/
│   ├── main.py                     # CLI principal: --mode hybrid|benchmark|scan
│   └── research_pipeline/
│       ├── cli.py                  # Comando instalável: llm-esbmc scan ...
│       ├── preprocess.py           # Extrai funções via AST
│       ├── llm/                    # Backends (openai, anthropic, google, ollama, openai_compat, codex, claude_cli)
│       ├── prompts/                # Prompts de detecção, síntese, reparo e variantes
│       ├── scan/                   # Grafo de chamadas, ranking PageRank, pré-filtro, dedupe
│       ├── verification/           # Executor e parser de saída do ESBMC-Python
│       └── verify/                 # Motor determinístico, escada, filtros, CPython confinado, relatórios MD/HTML
├── extension/                      # Extensão /verify e instalador (extension/instalar.sh)
├── dataset/                        # Datasets com gabarito e versões corrigidas (ver dataset/README.md)
├── scripts/                        # Rodadas, auditoria, mapas e custo (índice em scripts/README.md)
├── tests/                          # Suíte de testes offline (pytest)
├── docs/                           # Documentação por assunto (índice em docs/README.md)
├── archive/                        # Resultados brutos da V1 (só histórico)
├── CITATION.cff                    # Metadados acadêmicos para citação
├── pyproject.toml                  # Empacotamento Python, ruff e mypy
└── requirements.txt                # Dependências mínimas (python-dotenv, networkx, pytest)
```

---

## Desenvolvimento e testes

```bash
pip install -r requirements-dev.txt
make check        # ruff check + mypy + pytest (offline, sem chamadas pagas)
```

---

## Documentação técnica

| Documento | Conteúdo |
|---|---|
| [`docs/README.md`](docs/README.md) | Índice de toda a documentação |
| [`scripts/README.md`](scripts/README.md) | Índice dos scripts, com aviso de quais gastam LLM |
| [`TUTORIAL.md`](TUTORIAL.md) | Passo a passo de instalação, modos e backends |
| [`REPRODUCAO.md`](REPRODUCAO.md) | Roteiro de reprodução científica em 3 níveis |
| [`extension/README.md`](extension/README.md) | Uso da extensão `/verify` no Claude Code |
| [`docs/desenho/motor_verify.md`](docs/desenho/motor_verify.md) | Desenho do motor de verificação da V2, vereditos e limitações |
| [`docs/projeto/manutencao.md`](docs/projeto/manutencao.md) | Isolamento de workers, manutenção e checagens |
| [`docs/experimentos/MAPA_SCANS.md`](docs/experimentos/MAPA_SCANS.md) | Histórico de scans e melhorias do pipeline |
| [`docs/experimentos/ISSUES.md`](docs/experimentos/ISSUES.md) | Bugs reais reportados e contribuições ao ESBMC-Python |
| [`docs/historico/v1/benchmark_reference.md`](docs/historico/v1/benchmark_reference.md) | Especificação histórica da V1 |
