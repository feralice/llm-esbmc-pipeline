#!/bin/bash
# Base do BugsInPy com o ESBMC mais novo, para depois mudar uma coisa por vez na parte da LLM.
# Mesma configuração de base_bugsinpy_2026-12-13.sh (perfil congelado, A1,A2, Sonnet 5.5); só o ESBMC muda.
# Uso: scripts/base_bugsinpy_2026-12-22.sh CONJUNTO REPETICAO [VARIANTES]
#   CONJUNTO: pilot (10 bugs), rest (18) ou eligible (28), de docs/experimentos/amostras/bugsinpy_2026-12-08.json
#   VARIANTES: padrão A1,A2; qualquer outra vai para uma pasta própria
# GASTA COTA da assinatura. DRY=1 só mostra a configuração. Cota esgotada (código 3): espera 30 min e retoma.
set -u
cd "$(dirname "$0")/.." || exit 1
ulimit -v 8000000
SET=${1:?informe o conjunto: pilot, rest ou eligible}
REP=${2:?informe a repetição: 1, 2, 3...}
VARIANTS=${3:-A1,A2}
PY=${PY:-.venv/bin/python}
ESBMC=${LLM_ESBMC:-$HOME/esbmc-master/esbmc.sh}
D=dataset/bugs_reais
OUT=artifacts/bugsinpy_2026-12-22/${SET}-${VARIANTS//,/+}-r$REP
mapfile -t files < <("$PY" -c 'import json,sys; print("\n".join(f"dataset/bugs_reais/funcao_com_bug/{i}.py" for i in json.load(open("docs/experimentos/amostras/bugsinpy_2026-12-08.json"))[sys.argv[1]]))' "$SET")
[[ ${#files[@]} -gt 0 && -f ${files[0]} ]] || { echo "conjunto vazio: $SET" >&2; exit 1; }
args=(--mode hybrid --v2-stage end-to-end --input "${files[@]}" --ground-truth $D/ground_truths.json
  --verification-sources $D/arquivo_com_bug --fixed-sources $D/arquivo_corrigido
  --v2-variants "$VARIANTS" --backend claude_cli --model claude-sonnet-5-5
  --synth-backend claude_cli --synth-model claude-sonnet-5-5 --profile congelado
  --esbmc-command "$ESBMC" --bound 5 --timeout 180 --output-dir "$OUT")
record() {
  echo "data: $(date -Is)"
  echo "pipeline: $(git rev-parse HEAD) alterado=$([[ -n $(git status --porcelain) ]] && echo sim || echo nao)"
  echo "esbmc: $("$ESBMC" --version | head -1) | $ESBMC | checkout $(git -C "$(dirname "$ESBMC")" rev-parse HEAD 2>/dev/null || echo 'não registrado')"
  echo "modelo: claude-sonnet-5-5 (claude_cli) na detecção e na síntese; claude $(claude --version)"
  echo "conjunto: $SET (${#files[@]} bugs), repetição $REP, variantes $VARIANTS"
  echo "comando: src/main.py ${args[*]}"
}
[[ ${DRY:-0} == 1 ]] && { record; exit 0; }
mkdir -p "$OUT"
record | tee -a "$OUT/registro.txt"
for attempt in $(seq 1 20); do
  resume=()
  [[ -f $OUT/v2_checkpoint.json ]] && resume=(--resume)
  PYTHONPATH=src "$PY" -W ignore::SyntaxWarning src/main.py "${args[@]}" "${resume[@]}" >> "$OUT/run.log" 2>&1
  code=$?
  echo "$(date -Is) tentativa $attempt saiu com $code" | tee -a "$OUT/registro.txt"
  [[ $code -eq 3 ]] || break
  sleep 1800
done
echo "fim: $(date -Is)" >> "$OUT/registro.txt"
"$PY" scripts/custo_rodada.py "$OUT" >> "$OUT/registro.txt" 2>&1
exit "$code"
