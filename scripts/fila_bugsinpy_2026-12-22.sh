#!/bin/bash
# Fila do BugsInPy completo: blocos 01 a 13, cada um inteiro no Sonnet 5.5 e no Opus 5.5, com exceção e resultado
# errado (A1,A2,A15). O modelo que começa alterna a cada bloco. Rodar de uma cópia congelada do projeto.
# Uso: OUT_ROOT=<artifacts da pasta principal> PY=<python> scripts/fila_bugsinpy_2026-12-22.sh [bloco inicial] [final]
# GASTA COTA da assinatura. Rodar de novo o mesmo comando pula o que terminou e retoma o que parou no meio.
set -u
cd "$(dirname "$0")/.." || exit 1
root=${OUT_ROOT:?informe OUT_ROOT}/bugsinpy_2026-12-22
mkdir -p "$root"
log=$root/fila.log
say() { echo "$(date -Is) $*" | tee -a "$log"; }
while systemctl --user is-active -q bugsinpy-bloco00; do sleep 30; done
say "início: pipeline $(git rev-parse HEAD)"
for n in $(seq "${1:-1}" "${2:-13}"); do
  block=$(printf 'bloco_%02d' "$n")
  models=(claude-sonnet-5-5 claude-opus-5-5)
  (( n % 2 == 0 )) && models=(claude-opus-5-5 claude-sonnet-5-5)
  for model in "${models[@]}"; do
    out=$root/$block-${model#claude-}-A1+A2+A15-r1
    [[ -f $out/TERMINOU ]] && continue
    say "$block $model: começou"
    while :; do
      bash scripts/base_bugsinpy_2026-12-22.sh "$block" 1 "$model" A1,A2,A15; code=$?
      [[ $code -eq 3 ]] || break   # 3: cota esgotada; continua esperando e retomando
    done
    say "$block $model: saiu com $code"
    # Any other failure is a defect to look at, not something to repeat over the remaining blocks.
    [[ $code -eq 0 ]] || { say "fila parada por erro"; exit "$code"; }
    touch "$out/TERMINOU"
  done
done
say "fim da fila"
