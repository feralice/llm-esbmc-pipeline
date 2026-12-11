#!/usr/bin/env bash
# Piloto de 08/12/2026, parte 2: jeitos de PASSAR o código ao ESBMC, com as MESMAS hipóteses.
# As hipóteses vêm do gabarito (--v2-stage synthesis), para separar a montagem da detecção (a detecção é a parte 1).
# Braço "motor": a LLM só dá os tipos (JSON) e regras montam o programa (pipeline atual, perfil congelado).
# Braço "agente": Claude Code com o plugin do ESBMC (PR #7 de Fernanda, versão 1.2.0) monta o programa, com a trava
# de preservação do corpo; roda em TODAS as hipóteses do motor, não só nas que o motor não resolveu.
# Conjunto: os 10 bugs do piloto (artifacts/piloto_2026-12-08/amostra.json), com a versão corrigida como controle.
set -u
cd "$(dirname "$0")/.."
ulimit -v 8000000
PY=${PY:-.venv/bin/python}
ESBMC="$HOME/esbmc-master/build/src/esbmc/esbmc"
base=artifacts/piloto_2026-12-08/passagem
mkdir -p "$base"
mapfile -t files < <("$PY" -c 'import json; print("\n".join("dataset/bugs_reais/funcao_com_bug/"+i+".py" for i in json.load(open("artifacts/piloto_2026-12-08/amostra.json"))["pilot"]))')
{ git rev-parse --short HEAD; "$ESBMC" --version | head -1; "$PY" --version; claude --version; date -Is; } > "$base/commit.txt" 2>&1

out=$base/motor
for attempt in 1 2 3 4 5; do
  resume=(); [[ -f $out/v2_checkpoint.json ]] && resume=(--resume)
  PYTHONPATH=src "$PY" -W ignore::SyntaxWarning src/main.py --mode hybrid --v2-stage synthesis \
    --input "${files[@]}" --ground-truth dataset/bugs_reais/ground_truths.json \
    --verification-sources dataset/bugs_reais/arquivo_com_bug --fixed-sources dataset/bugs_reais/arquivo_corrigido \
    --backend claude_cli --model claude-sonnet-5-5 --synth-backend claude_cli --synth-model claude-sonnet-5-5 \
    --profile congelado --esbmc-command "$ESBMC" --bound 5 --timeout 180 \
    --output-dir "$out" "${resume[@]}" >> "$out.log" 2>&1
  code=$?
  echo "$(date -Is) motor tentativa $attempt saiu com $code" >> "$base/status.log"
  [[ $code -eq 3 ]] || break   # 3 = limite de uso: espera e retoma
  sleep 1800
done

report=$out/v2_verify_report.json
[[ -f $report ]] || { echo "$(date -Is) sem relatório do motor; agente não roda" >> "$base/status.log"; exit 1; }
verdicts=$("$PY" -c 'import json,sys; d=json.load(open(sys.argv[1])); r=d["results"] if isinstance(d,dict) else d; print(",".join(sorted({x["verdict"] for x in r})))' "$report")
echo "$(date -Is) veredictos do motor: $verdicts" >> "$base/status.log"
for attempt in 1 2 3; do
  "$PY" scripts/v2_agent_arm.py --report "$report" --verdicts "$verdicts" \
    --verification-sources dataset/bugs_reais/arquivo_com_bug --fixed-sources dataset/bugs_reais/arquivo_corrigido \
    --esbmc "$ESBMC" --backend claude --model claude-sonnet-5-5 --project-skills --log-rounds --retry \
    --differential --pytest --agent-timeout 1500 --out "$base/agente" >> "$base/agente.log" 2>&1
  code=$?
  echo "$(date -Is) agente tentativa $attempt saiu com $code" >> "$base/status.log"
  [[ $code -eq 3 ]] || break
  sleep 1800
done
echo "$(date -Is) fim" >> "$base/status.log"
