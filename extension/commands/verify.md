---
name: verify
description: Look for runtime bugs in a Python folder, file or function, confirm them with ESBMC and show the final report (confirmed bugs with a test, suspicions apart)
arguments:
  - name: target
    description: "A folder, a file (path/to/file.py) or one function (path/to/file.py::function or ::Class.method)"
    required: true
  - name: options
    description: "Optional words: backend=claude|codex, harness=agente|motor, economia=on, limite=N; anything else is the focus, in free text"
    required: false
---

# Verify Python code with an LLM and ESBMC

Arguments: $ARGUMENTS. The first word is the target. Options are words of the form `key=value` anywhere; the
rest, if any, is the focus (what to prioritise).

| Option | Values | Flags it adds to the command |
|---|---|---|
| `backend` | `claude` (default), `codex` | `claude`: `--backend claude_cli --agent-backend claude`; `codex`: `--backend codex --agent-backend codex` |
| `harness` | `agente` (default), `motor` | `agente`: `--scan-verify agent`; `motor`: `--scan-verify engine --ladder --real-callee-check --public-entry-check` |
| `economia` | `on`, `off` (default) | `on`: `--max-hypotheses-per-function 2 --scan-dedupe` |
| `limite` | a number | `--scan-limit N` (only the first N functions of the ranking) |

What the options mean, to tell the user when they ask:
- `harness=agente`: the agent writes the test program (harness) for ESBMC and repairs it from the ESBMC message.
- `harness=motor`: the rule engine builds the harness from the types the LLM gives; when ESBMC refuses it, it
  tries stubbing the called functions and then cutting the function down to the suspicion (a "safe" there is
  only inconclusive); a confirmation that depends on a stubbed value is marked `DEPENDS_ON_LIBRARY`, and each
  confirmation records whether a public caller reproduces it.
- `economia=on`: at most 2 suspicions per function go to ESBMC (most of the tokens go to building the harness,
  one per suspicion) and identical functions are verified once. The others are listed in the report as "fora da
  fila por economia": neither bugs nor safe.

1. **Find the pipeline.** Use the `LLM_ESBMC_HOME` environment variable (the llm_esbmc repository folder). If
   it is not set, ask the user where the pipeline is and stop until you have the answer. From here on `$HOME_P`
   is that folder. If `$HOME_P/.venv/bin/python` does not exist, or ESBMC is missing, tell the user to run
   `bash "$HOME_P/extension/instalar.sh"` once, and stop.

2. **Dry run, no spending.** Before any `cd`, keep the target as an absolute path and the focus in a variable in
   single quotes (replace each `'` in the focus with `'\''`), so no character of the focus becomes a command. For
   `file.py::function`, `realpath` takes only the part before `::`, and `::function` is appended after it:

   ```bash
   TARGET="$(realpath '<folder or file, without ::function>')<::function, or nothing>"
   FOCUS='<focus, or empty>'
   NAME=$(basename "${TARGET%%::*}" .py)
   OUT="$HOME_P/artifacts/extensao/<backend>/$NAME"
   cd "$HOME_P" && .venv/bin/python src/main.py --mode scan --input "$TARGET" --output-dir "$OUT" \
     <backend flags> <economia and limite flags> --scan-rank pagerank --scan-focus "$FOCUS"
   ```

   Read `$OUT/scan_selection.json` and say, in a few lines: how many functions were chosen, the first five, and
   the token estimate for detection. Then give a rough cost of the whole run: detection is the estimate above;
   building and checking the harness costs, per suspicion, about 20 to 50 thousand tokens with the motor and
   is not measured with the agent (on a scan of 10 functions in December 2026, detection took about 600
   thousand tokens and the harnesses about 240 thousand). Say it is a rough figure, not a measure.

3. **Ask for confirmation.** Ask whether the run may spend the subscription (name it: Claude or Codex). On a
   folder with more than 20 functions, suggest `limite=10` or `economia=on`. Without an explicit yes, stop here:
   the dry run is already saved.

4. **Run.** With the yes, repeat the command from step 2 adding `--yes` and the harness flags. With `codex`,
   the subscription is the ChatGPT account used by the Codex CLI: say so, and stop if the Codex CLI reports a
   usage limit. It can take a while: run it in the background and say when it finishes. If it stops halfway
   (usage limit, closed terminal), the same command with `--resume` continues from where it stopped. Check the
   exit code: anything other than 0 means part of detection failed, and the report starts by listing those
   failures.

5. **Show the result.** Read `$OUT/relatorio.md` (the summary; `relatorio_detalhado.md` has the full list) and present, with what the report contains, in this order:
   - detection failures, if any (functions that were not analysed);
   - the 5-group summary table;
   - bugs **confirmed by ESBMC**, each with the expression, the input that breaks it and the test, when there is one;
   - leads (confirmed only on simplified code, only in CPython, handled by the caller, depending on a stub) and
     what the controls stopped, as leads, not as bugs;
   - the **LLM's suspicions**, always labelled as suspicions, with the reason they were not confirmed.

   Then give the path of `$OUT/relatorio.html`, the same report as a page that opens in any browser, to keep or
   send to someone.

   Never present a suspicion as a confirmed bug, and do not add detail the report does not have. A "safe" from
   ESBMC holds up to the loop bound and time limit used: it is not a proof.
