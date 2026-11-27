#!/usr/bin/env bash
# Uso: LOTE=2 ESBMC=/caminho/esbmc bash scripts/scan_amazon_2026-11-22.sh pyathena|boto3|botocore|powertools|aws-sdk-pandas|aws-lambda-builders
# Sem YES=1 o scan só conta as chamadas à LLM. Com YES=1 confirma o gasto.
set -euo pipefail

repo=${1:?informe pyathena, boto3, botocore, powertools, aws-sdk-pandas ou aws-lambda-builders}
: "${ESBMC:?defina ESBMC com o caminho do binário}"
[[ -x $ESBMC ]] || { echo "ESBMC não executável: $ESBMC" >&2; exit 1; }

root=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
alvos=$HOME/alvos
backend=${BACKEND:-claude_cli}
model=${MODEL:-sonnet}
limit=${LIMIT:-40}
lote=${LOTE:-2}
skip=$(( (lote - 1) * limit ))
out=$root/artifacts/scan_amazon_2026-11-22/${repo}_lote${lote}

case $repo in
  pyathena) input=$alvos/PyAthena-upstream ;;
  boto3) input=$alvos/boto3-upstream ;;
  botocore) input=$alvos/botocore-upstream ;;
  powertools) input=$alvos/powertools ;;
  aws-sdk-pandas) input=$alvos/aws-sdk-pandas ;;
  aws-lambda-builders) input=$alvos/aws-lambda-builders ;;
  *) echo "repo desconhecido: $repo" >&2; exit 2 ;;
esac

confirm=()
[[ ${YES:-0} == 1 ]] && confirm=(--yes)
resume=()
[[ -d $out ]] && resume=(--resume)

mkdir -p "$out"
git -C "$input" rev-parse HEAD | tee "$out/commit_alvo.txt"
"$ESBMC" --version | tee "$out/esbmc_versao.txt"

cd "$root"
.venv/bin/python -u src/main.py --mode scan \
  --input "$input" --output-dir "$out" \
  --scan-rank pagerank --scan-limit "$limit" --scan-skip "$skip" \
  --scan-repository-context evidence --scan-prefilter --scan-dedupe --claude-isolated --scan-duplicates \
  --backend "$backend" --synth-backend "$backend" --model "$model" \
  --esbmc-command "$ESBMC" --bound 5 --timeout 180 \
  "${resume[@]}" "${confirm[@]}"
