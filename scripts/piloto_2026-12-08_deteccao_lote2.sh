#!/usr/bin/env bash
# Piloto de 08/12/2026, parte 1, lote 2 (acrescentado depois da pesquisa de literatura da noite de 08/12):
# duas repetições do prompt de base (ruído de hoje e concordância entre rodadas, como no AutoFL, Kang et al. FSE 2024),
# nomes e docstring reais (A10+A17) e intenção primeiro (A24, Differential Prompting e nl2postcond).
# Uso: scripts/piloto_2026-12-08_deteccao_lote2.sh
set -u
cd "$(dirname "$0")/.."
PY=${PY:-.venv/bin/python}
BACKEND=${BACKEND:-claude_cli}
MODEL=${MODEL:-claude-sonnet-5-5}
base=artifacts/piloto_2026-12-08/deteccao
mkdir -p "$base"
sample=dataset/bugs_reais/amostra_deteccao.json
mapfile -t files < <("$PY" -c 'import json,sys; print("\n".join(json.load(open(sys.argv[1]))["files"]))' "$sample")
{ git rev-parse --short HEAD; "$PY" --version; claude --version; date -Is; } > "$base/commit_lote2.txt" 2>&1
# nome:variantes
for spec in base_r2:A1,A2 base_r3:A1,A2 nomes:A1,A2,A10,A17 intencao:A1,A2,A10,A17,A15,A24; do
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
  echo "$(date -Is) $name ($variants) exit $?" >> "$base/status_lote2.log"
done
