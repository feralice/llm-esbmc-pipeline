# llm-esbmc extension for Claude Code

Command `/verify <target> [options] [focus]`. The target is a folder, a file (`path/file.py`) or a single
function (`path/file.py::function`, `path/file.py::Class.method`). The call graph picks the functions, the LLM
points out possible runtime bugs, a harness is built for each suspicion and ESBMC-Python confirms them. The
report separates the confirmed bugs (each with the failing test) from the LLM's suspicions that were not
confirmed, and is saved twice: `relatorio.md` (summary, one card per confirmed bug), `relatorio.html` (the same as one page, opens in any
browser, no server) and `relatorio_detalhado.md` (the full list).

`/verify-repo` is the old name and still works.

Self-healing is part of the run: when ESBMC stops without a verdict, the agent rewrites the harness from the
ESBMC message, following the rules in the repair notebook (`verify/skills/reparos-aprendidos/SKILL.md`), and
each repair that works is added to the notebook for the next case.

## Install (once)

Linux x86_64 or WSL, Python 3.11+, and Claude Code (or the Codex CLI) logged in.

```bash
git clone <this repository> llm_esbmc && cd llm_esbmc
bash extension/instalar.sh          # .venv + official ESBMC v8.8 (checked by sha256) in ~/esbmc-oficial-v8.8
export LLM_ESBMC_HOME=$PWD
claude --plugin-dir "$LLM_ESBMC_HOME/extension"
```

ESBMC elsewhere: `export LLM_ESBMC=/path/to/esbmc-wrapper`.

## Options

Every run uses `--profile completo` (all improvements on together). Options:

| Option | Values | What it does |
|---|---|---|
| `backend=` | `claude` (default), `codex` | which subscription pays for the LLM calls |
| `harness=` | `motor` (default), `agente` | who builds the harness: the rule engine with its fallbacks and checks, or the agent |
| `economia=` | `on` (default), `off` | `on`: at most 2 suspicions per function go to ESBMC; `off`: all of them |
| `limite=` | number | only the first N functions of the ranking |

Examples: `/verify src/` · `/verify src/parser.py economia=off` · `/verify src/parser.py::parse_header harness=motor`.

## Backend

`/verify <target> backend=codex` runs the same flow with the Codex CLI (ChatGPT account) instead of
Claude. The default is `backend=claude`. Outputs go to `artifacts/extensao/<backend>/<name of the target>`, so the two
backends never overwrite each other. Gemini is not available yet: it has no command-running agent.

## Cost

The command always does a dry run first and only spends after you confirm. Detection makes one call per chosen
function; confirmation, one harness (agent session or engine attempts) per hypothesis. `economia=on` caps that
at 2 per function. The cost script `scripts/custo_rodada.py <output folder>` gives tokens and the cost the backend
reported after the run.

## Using it inside this repository

In a Claude Code session opened in this repository, `/verify` works without installing the plugin: the command
is linked at `.claude/commands/verify.md` (local, not committed) and finds the pipeline from the repository's
top folder. `/verify status` shows how the runs in `artifacts/extensao/` are going.
