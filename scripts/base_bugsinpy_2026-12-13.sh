#!/bin/bash
# Base de comparação de 13/12/2026: os 10 bugs do BugsInPy do piloto (artifacts/piloto_2026-12-08/amostra.json, regra
# escrita em 08/12 antes de qualquer rodada), pipeline inteiro (detecção + síntese + ESBMC), ESBMC oficial v8.8,
# perfil congelado, TODAS as chaves novas desligadas (--ladder, --real-callee-check, --public-entry-check).
# Uma execução. Se a cota acabar (código 3), espera 30 minutos e retoma a mesma rodada, sem mudar nada.
# Uso: scripts/base_bugsinpy_2026-12-13.sh
cd "$(dirname "$0")/.."
ulimit -v 8000000
PY=${PY:-.venv/bin/python}
ESBMC="$HOME/esbmc-oficial-v8.8/esbmc.sh"
OUT=artifacts/base_bugsinpy_2026-12-13
mkdir -p "$OUT"
mapfile -t files < <("$PY" -c 'import json; print("\n".join("dataset/bugs_reais/funcao_com_bug/"+i+".py" for i in json.load(open("artifacts/piloto_2026-12-08/amostra.json"))["pilot"]))')
{ git rev-parse --short HEAD; "$ESBMC" --version | head -1; "$PY" --version; date -Is; } > "$OUT/commit.txt" 2>&1
git status --short > "$OUT/git_status.txt" 2>&1
resume=()
for attempt in $(seq 1 20); do
  [[ -f $OUT/v2_checkpoint.json ]] && resume=(--resume)
  PYTHONPATH=src "$PY" -W ignore::SyntaxWarning src/main.py --mode hybrid --v2-stage end-to-end \
    --input "${files[@]}" --ground-truth dataset/bugs_reais/ground_truths.json \
    --verification-sources dataset/bugs_reais/arquivo_com_bug --fixed-sources dataset/bugs_reais/arquivo_corrigido \
    --v2-variants A1,A2 --backend claude_cli --model claude-sonnet-5-5 \
    --synth-backend claude_cli --synth-model claude-sonnet-5-5 --profile congelado \
    --esbmc-command "$ESBMC" --bound 5 --timeout 180 \
    --output-dir "$OUT" "${resume[@]}" >> "$OUT/run.log" 2>&1
  code=$?
  echo "$(date -Is) tentativa $attempt saiu com $code" >> "$OUT/status.log"
  [[ -f $OUT/v2_verify_report.json ]] && ! grep -q '"verdict": "PIPELINE_ERROR"' "$OUT/v2_verify_report.json" && break
  [[ $code -eq 3 ]] || break
  sleep 1800
done
echo "$(date -Is) fim" >> "$OUT/status.log"
