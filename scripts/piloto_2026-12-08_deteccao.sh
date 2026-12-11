#!/usr/bin/env bash
# Piloto de 08/12/2026, parte 1: comparação de variantes de prompt de DETECÇÃO, só detecção (sem ESBMC),
# na amostra fixa de detecção (dataset/bugs_reais/amostra_deteccao.json, 50 arquivos; 48 casos no gabarito).
# Pedido de Fernanda em 08/12: "comparação de prompts usando várias técnicas, com base em pesquisas".
# Cada variante roda uma vez, uma depois da outra, com retomada (até 3 tentativas).
# Uso: scripts/piloto_2026-12-08_deteccao.sh
set -u
cd "$(dirname "$0")/.."
PY=${PY:-.venv/bin/python}
BACKEND=${BACKEND:-claude_cli}
MODEL=${MODEL:-claude-sonnet-5-5}
base=artifacts/piloto_2026-12-08/deteccao
mkdir -p "$base"
sample=dataset/bugs_reais/amostra_deteccao.json
mapfile -t files < <("$PY" -c 'import json,sys; print("\n".join(json.load(open(sys.argv[1]))["files"]))' "$sample")
{ git rev-parse --short HEAD; "$PY" --version; claude --version; date -Is; } > "$base/commit.txt" 2>&1
# nome:variantes
for spec in base:A1,A2 chamadores:A1,A2,A12 chamadas:A1,A2,A19 fatias:A1,A2,A20 \
            sem_achado:A1,A2,A23 resultado_errado:A1,A2,A15; do
  name=${spec%%:*}; variants=${spec#*:}
  out=$base/$name
  for attempt in 1 2 3; do
    resume=()
    [[ -f $out/v2_checkpoint.json ]] && resume=(--resume)
    PYTHONPATH=src "$PY" src/main.py --mode hybrid --v2-stage detection \
      --input "${files[@]}" --ground-truth dataset/bugs_reais/ground_truths.json \
      --context-sources dataset/bugs_reais/arquivo_com_bug \
      --backend "$BACKEND" --model "$MODEL" --v2-variants "$variants" "${resume[@]}" \
      --output-dir "$out" >> "$out.log" 2>&1 && break
    sleep 600  # limite de uso ou rede: espera antes de retomar
  done
  echo "$(date -Is) $name ($variants) exit $?" >> "$base/status.log"
done
