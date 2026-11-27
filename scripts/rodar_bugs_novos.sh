#!/bin/bash
# Primeira rodada completa do conjunto novo (dataset/bugs_novos_2026-11-17) no perfil congelado, pela assinatura.
# Retoma sozinha se a cota acabar (código 3). Uso: scripts/rodar_bugs_novos.sh CAMINHO_DO_ESBMC
cd "$(dirname "$0")/.."
ulimit -v 8000000
ESBMC="${1:?informe o caminho do ESBMC}"
D=dataset/bugs_novos_2026-11-17
OUT=artifacts/pgene601/novos-$(date +%Y-%m-%d)-r1
mkdir -p "$OUT"
resume=()
[[ -f $OUT/v2_checkpoint.json ]] && resume=(--resume)
{ git rev-parse --short HEAD; "$ESBMC" --version | head -1; } > "$OUT/commit.txt" 2>&1
for attempt in $(seq 1 20); do
  PYTHONPATH=src .venv/bin/python -W ignore::SyntaxWarning src/main.py --mode hybrid --v2-stage end-to-end \
    --input $D/funcao_com_bug --ground-truth $D/ground_truths.json \
    --verification-sources $D/arquivo_com_bug --fixed-sources $D/arquivo_corrigido \
    --v2-variants A1,A2 --backend claude_cli --model claude-sonnet-5-5 \
    --synth-backend claude_cli --synth-model claude-sonnet-5-5 --profile congelado \
    --esbmc-command "$ESBMC" --bound 5 --timeout 180 \
    --output-dir "$OUT" "${resume[@]}" >> "$OUT/run.log" 2>&1
  code=$?
  echo "$(date -Is) tentativa $attempt saiu com $code" >> "$OUT/status.log"
  [[ -f $OUT/v2_verify_report.json ]] && ! grep -q '"verdict": "PIPELINE_ERROR"' "$OUT/v2_verify_report.json" && break
  [[ $code -eq 3 ]] || break
  [[ -f $OUT/v2_checkpoint.json ]] && resume=(--resume)
  sleep 1800
done
echo "$(date -Is) fim" >> "$OUT/status.log"
