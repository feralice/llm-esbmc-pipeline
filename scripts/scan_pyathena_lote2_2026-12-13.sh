#!/usr/bin/env bash
# Lote 2 do PyAthena (funções 41 a 80 do ranking), duas rodadas que mudam só a variante A24.
# Uso: bash scripts/scan_pyathena_lote2_2026-12-13.sh base|a24   (YES=1 confirma o gasto)
set -euo pipefail
arm=${1:?informe base ou a24}
ESBMC=${ESBMC:-$HOME/esbmc-oficial-v8.8/esbmc.sh}
root=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
input=$HOME/alvos/PyAthena-upstream
out=$root/artifacts/scan_pyathena_lote2_2026-12-13/$arm
case $arm in
  base) variants=A1,A2,A12 ;;
  a24) variants=A1,A2,A12,A24 ;;
  *) echo "braço desconhecido: $arm" >&2; exit 2 ;;
esac
confirm=(); [[ ${YES:-0} == 1 ]] && confirm=(--yes)
resume=(); [[ -d $out ]] && resume=(--resume)
mkdir -p "$out"
git -C "$input" rev-parse HEAD | tee "$out/commit_alvo.txt"
"$ESBMC" --version | tee "$out/esbmc_versao.txt"
cd "$root"
.venv/bin/python -u src/main.py --mode scan \
  --input "$input" --output-dir "$out" \
  --scan-rank pagerank --scan-skip 40 --scan-limit 40 \
  --scan-repository-context evidence --scan-prefilter --scan-dedupe --claude-isolated \
  --v2-variants "$variants" \
  --backend claude_cli --synth-backend claude_cli --model sonnet \
  --esbmc-command "$ESBMC" --bound 5 --timeout 180 \
  "${resume[@]}" "${confirm[@]}"
