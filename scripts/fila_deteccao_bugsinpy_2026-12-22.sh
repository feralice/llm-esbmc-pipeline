#!/bin/bash
# Só a detecção (LLM) no BugsInPy completo, nos dois modelos, com A1,A2,A15 e perfil congelado. O ESBMC fica para depois:
# as respostas vão para um cache, e a verificação com o mesmo --detection-cache reaproveita os achados sem nova chamada.
# Os blocos novos vêm intercalados com os antigos e o modelo que começa alterna; os bugs muito espalhados ficam no fim.
# Uso: PIPE=<cópia congelada do pipeline> scripts/fila_deteccao_bugsinpy_2026-12-22.sh [BLOCO...]   (DRY=1 só mostra)
# GASTA COTA da assinatura. Cota esgotada (código 3): espera 30 min e retoma. O mesmo comando pula o que terminou.
set -u
MAIN=$(cd "$(dirname "$0")/.." && pwd)
PIPE=${PIPE:?informe PIPE}; PY=$MAIN/.venv/bin/python
SAMPLES=$MAIN/docs/experimentos/amostras/bugsinpy_completo_blocos_2026-12-22.json
ROOT=$MAIN/artifacts/bugsinpy_deteccao_2026-12-22
cd "$PIPE" || exit 1
ulimit -v 8000000
mkdir -p "$ROOT/cache"
cp "$0" "$SAMPLES" "$ROOT/"
say() { echo "$(date -Is) $*" | tee -a "$ROOT/fila.log"; }
blocks=("$@")
if [[ ${#blocks[@]} -eq 0 ]]; then
  for n in $(seq -w 0 13); do
    blocks+=("bloco_$n")
    (( 10#$n <= 10 )) && blocks+=("novo_$n")
  done
  blocks+=(espalhado)
fi
say "início: pipeline $(git rev-parse HEAD), ${#blocks[@]} blocos"
turn=0
for block in "${blocks[@]}"; do
  mapfile -t files < <("$PY" - "$SAMPLES" "$block" "$MAIN" <<'P'
import json, sys
samples, block, main = sys.argv[1:]
bugs = json.load(open(samples))[block]
if block.startswith("bloco"):
    print("\n".join(f"{main}/dataset/bugs_reais/funcao_com_bug/{b}.py" for b in bugs))
else:
    folder = f"{main}/dataset/bugsinpy_completo"
    parts = json.load(open(f"{folder}/partes.json"))["items"]
    print("\n".join(f"{folder}/funcao_com_bug/{p['file']}" for b in bugs for p in parts if p["bug"] == b))
P
)
  [[ ${#files[@]} -gt 0 && -f ${files[0]} ]] || { say "bloco vazio: $block"; exit 1; }
  models=(claude-sonnet-5-5 claude-opus-5-5)
  (( turn++ % 2 )) && models=(claude-opus-5-5 claude-sonnet-5-5)
  for model in "${models[@]}"; do
    out=$ROOT/$block-${model#claude-}
    [[ -f $out/TERMINOU ]] && continue
    args=(--mode hybrid --v2-stage detection --input "${files[@]}" --v2-variants A1,A2,A15 --backend claude_cli
      --model "$model" --synth-backend claude_cli --synth-model "$model" --profile congelado
      --detection-cache "$ROOT/cache/$model" --esbmc-command "$HOME/esbmc-master/esbmc.sh" --bound 5 --timeout 180 --output-dir "$out")
    [[ ${DRY:-0} == 1 ]] && { say "DRY $block $model: ${#files[@]} funções"; continue; }
    mkdir -p "$out"
    { echo "data: $(date -Is)"
      echo "pipeline: $(git rev-parse HEAD) alterado=$([[ -n $(git status --porcelain) ]] && echo sim || echo nao)"
      echo "fila: sha256 $(sha256sum "$ROOT/$(basename "$0")" | cut -c1-16) (cópia em $ROOT)"
      echo "dados: $(cat "${files[@]}" | sha256sum | cut -c1-16) (funções concatenadas)"
      echo "esbmc: não usado nesta etapa"
      echo "modelo: $model (claude_cli) na detecção; $(claude --version)"
      echo "bloco: $block, ${#files[@]} funções, variantes A1,A2,A15, perfil congelado"
      echo "comando: src/main.py ${args[*]}"; } >> "$out/registro.txt"
    say "$block $model: começou (${#files[@]} funções)"
    while :; do
      resume=(); [[ -f $out/v2_checkpoint.json ]] && resume=(--resume)
      PYTHONPATH=src "$PY" -W ignore::SyntaxWarning src/main.py "${args[@]}" "${resume[@]}" >> "$out/run.log" 2>&1; code=$?
      echo "$(date -Is) saiu com $code" >> "$out/registro.txt"
      [[ $code -eq 3 ]] || break
      say "$block $model: cota esgotada, espera 30 min"; sleep 1800
    done
    "$PY" scripts/custo_rodada.py "$out" >> "$out/registro.txt" 2>&1
    say "$block $model: saiu com $code"
    [[ $code -eq 0 ]] || { say "fila parada por erro"; exit "$code"; }
    touch "$out/TERMINOU"
  done
done
say "fim da fila"
