#!/bin/bash
# Repetição da rodada de referência dos 47 (congelado-2026-11-16-r1) para medir a variação entre execuções,
# pedida pelo orientador em 27/11/2026. Mesmo comando de scripts/rodar_47_ruido.sh (repetição 1, de ponta a ponta),
# com três diferenças forçadas pelo ambiente e registradas em docs/experimentos/README.md:
#   - código: worktree em ~/llm_esbmc-repeticao no commit f086e22 (o mesmo da rodada de 16/11);
#   - ESBMC: mesmo commit de72a905e0, recompilado em 28/11 (Ubuntu 26.04, Bitwuzla e Z3) em ~/esbmc-de72a905;
#   - Python 3.14 (a rodada de 16/11 usou 3.12).
# Escrito pela IA (Claude Code) a pedido de Fernanda, em 28/11/2026.
set -u
REPO_ROOT="$(cd "$(dirname "$0")/.." && pwd)"
WT="${WT:-$REPO_ROOT}"
OUT="${OUT:-$REPO_ROOT/artifacts/pgene601/congelado-2026-11-28-r2}"
ESBMC="${LLM_ESBMC:-$HOME/esbmc-oficial-v8.8/esbmc.sh}"
D=dataset/disciplina_pgene601
cd "$WT" || exit 1
ulimit -v 8000000
mkdir -p "$OUT"
{ git rev-parse --short HEAD; "$ESBMC" --version | head -1; sha256sum "$ESBMC" | cut -d' ' -f1; .venv/bin/python --version; claude --version; } > "$OUT/commit.txt" 2>&1
resume=()
[[ -f $OUT/v2_checkpoint.json ]] && resume=(--resume)
for attempt in $(seq 1 20); do
  PYTHONPATH=src .venv/bin/python -W ignore::SyntaxWarning src/main.py --mode hybrid --v2-stage end-to-end \
    --input $D/funcao_com_bug --ground-truth $D/ground_truths.json \
    --verification-sources $D/arquivo_com_bug --fixed-sources $D/arquivo_corrigido \
    --v2-variants A1,A2 --backend claude_cli --model claude-sonnet-5-5 \
    --synth-backend claude_cli --synth-model claude-sonnet-5-5 --profile congelado \
    --esbmc-command "$ESBMC" --bound 5 --timeout 180 \
    --output-dir "$OUT" "${resume[@]}" >> "$OUT/run.log" 2>&1
  code=$?
  echo "$(date -Is) r2 tentativa $attempt saiu com $code" >> "$OUT/status.log"
  [[ -f $OUT/v2_verify_report.json ]] && ! grep -q '"verdict": "PIPELINE_ERROR"' "$OUT/v2_verify_report.json" && break
  [[ $code -eq 3 ]] || break
  [[ -f $OUT/v2_checkpoint.json ]] && resume=(--resume)
  sleep 1800
done
echo "$(date -Is) fim" >> "$OUT/status.log"
