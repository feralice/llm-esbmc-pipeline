---
name: verify
description: Look for runtime bugs in a Python folder, file or function, confirm them with ESBMC and show the final report (confirmed bugs with a test, suspicions apart)
arguments:
  - name: target
    description: "A folder, a file (path/to/file.py), one function (path/to/file.py::function or ::Class.method), or status (progress of the runs)"
    required: true
  - name: options
    description: "Optional words: backend=claude|codex, harness=agente|motor, economia=on, limite=N; anything else is the focus, in free text"
    required: false
---

# Verify Python code with an LLM and ESBMC

Arguments: $ARGUMENTS. The first word is the target. Options are words of the form `key=value` anywhere; the
rest, if any, is the focus (what to prioritise).

Every run uses `--profile completo`: all the improvements that help find and filter bugs are on together, so
the user does not pick switches. Options only change what the profile cannot guess:

| Option | Values | Flags it adds to the command |
|---|---|---|
| `backend` | `claude` (default), `codex` | `claude`: `--backend claude_cli --agent-backend claude`; `codex`: `--backend codex --agent-backend codex` |
| `harness` | `motor` (default), `agente` | `motor`: `--scan-verify engine`; `agente`: `--scan-verify agent` |
| `economia` | `on` (default), `off` | `off`: `--max-hypotheses-per-function 1000` (every suspicion goes to ESBMC) |
| `limite` | a number | `--scan-limit N` (only the first N functions of the ranking) |

What the profile turns on, to tell the user when they ask:
- when ESBMC refuses the test program, it stubs the called functions and then cuts the function down to the
  suspicion (a "safe" there is only inconclusive);
- a confirmation that depends on a value a stub invented is a lead, not a bug; each confirmation records whether a
  public caller reproduces it, and one that no public call reproduces is also a lead;
- suspicions of a wrong value or state (no exception) go to ESBMC with a property the LLM writes;
- economy: at most 2 suspicions per function go to ESBMC, identical functions are verified once, a cheap filter
  drops suspicions the code already rules out, and Codex runs without its agent context. Suspicions left out are
  listed as "fora da fila por economia": neither bugs nor safe.
- `harness=agente`: the agent writes the test program itself and repairs it from the ESBMC message; the motor
  fallbacks above do not apply to it.

1. **Find the pipeline.** Use the `LLM_ESBMC_HOME` environment variable (the llm_esbmc repository folder). If
   it is not set and the current folder is inside a git repository whose top folder has `src/main.py` and
   `extension/commands/verify.md`, use that top folder. Otherwise ask the user where the pipeline is and stop
   until you have the answer. From here on `$HOME_P`
   is that folder. If `$HOME_P/.venv/bin/python` does not exist, or ESBMC is missing, tell the user to run
   `bash "$HOME_P/extension/instalar.sh"` once, and stop.

   **`status` as the target:** do not run anything. For each folder under `$HOME_P/artifacts/extensao/*/*/` (and
   any output folder the user names), say whether a run is still going (`pgrep -f` on the folder), the last
   progress line of its `run.log` (`[N/M] file::function`) and the verdicts so far (count the `-> VERDICT` lines),
   then stop.

2. **Dry run, no spending.** Before any `cd`, keep the target as an absolute path and the focus in a variable in
   single quotes (replace each `'` in the focus with `'\''`), so no character of the focus becomes a command. For
   `file.py::function`, `realpath` takes only the part before `::`, and `::function` is appended after it:

   ```bash
   TARGET="$(realpath '<folder or file, without ::function>')<::function, or nothing>"
   FOCUS='<focus, or empty>'
   NAME=$(basename "${TARGET%%::*}" .py)
   OUT="$HOME_P/artifacts/extensao/<backend>/$NAME"
   cd "$HOME_P" && .venv/bin/python src/main.py --mode scan --input "$TARGET" --output-dir "$OUT" \
     --profile completo <backend flags> <economia and limite flags> --scan-rank pagerank --scan-focus "$FOCUS"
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
   - leads (confirmed only on simplified code, only in CPython, handled by the caller, depending on a stub, on a
     `None` or on a missing dict key that the test program invented with no sign in the code) and what the
     controls stopped, as leads, not as bugs;
   - the **LLM's suspicions**, always labelled as suspicions, with the reason they were not confirmed.

   Then give the path of `$OUT/relatorio.html`, the same report as a page that opens in any browser, to keep or
   send to someone.

   Never present a suspicion as a confirmed bug, and do not add detail the report does not have. A "safe" from
   ESBMC holds up to the loop bound and time limit used: it is not a proof.
