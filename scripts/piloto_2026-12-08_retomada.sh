#!/usr/bin/env bash
# Retomada do piloto de 08/12 depois que o limite de uso da assinatura acabou na madrugada de 09/12.
# Roda UMA coisa por vez (para não esgotar a cota de novo): primeiro as rodadas de detecção, pela ordem de
# prioridade, cada uma retomando do checkpoint; depois a parte 2 (motor retoma da hipótese 9; depois o agente).
# Se o limite acabar de novo, espera 30 minutos e tenta outra vez (até 12 vezes por rodada).
# O status registra o código de saída real do main.py (no script antigo, "exit 0" era o do laço, não o da rodada).
set -u
cd "$(dirname "$0")/.."
PY=${PY:-.venv/bin/python}
base=artifacts/piloto_2026-12-08/deteccao
log=$base/status_retomada.log
sample=dataset/bugs_reais/amostra_deteccao.json
mapfile -t files < <("$PY" -c 'import json,sys; print("\n".join(json.load(open(sys.argv[1]))["files"]))' "$sample")
{ git rev-parse --short HEAD; "$PY" --version; claude --version; date -Is; } > "$base/commit_retomada.txt" 2>&1
# 09/12 11h: base_r2, base_r3 e intencao já completas; a sessão caiu durante "nomes".
# 09/12 14h: nomes e resultado_errado completos; parado em sem_achado (45/50). Acrescentadas 2 repetições de A15,
# a única acima de 26 numa rodada.
run_round() {  # $1 = nome:variantes
  spec=$1; name=${spec%%:*}; variants=${spec#*:}; out=$base/$name
  for attempt in $(seq 1 12); do
    resume=(); [[ -f $out/v2_checkpoint.json ]] && resume=(--resume)
    PYTHONPATH=src "$PY" -W ignore::SyntaxWarning src/main.py --mode hybrid --v2-stage detection \
      --input "${files[@]}" --ground-truth dataset/bugs_reais/ground_truths.json \
      --context-sources dataset/bugs_reais/arquivo_com_bug \
      --backend "${BACKEND:-claude_cli}" --model "${MODEL:-claude-sonnet-5-5}" --v2-variants "$variants" "${resume[@]}" \
      --output-dir "$out" >> "$out.log" 2>&1
    code=$?
    echo "$(date -Is) $name ($variants) tentativa $attempt saiu com $code" >> "$log"
    [[ $code -eq 0 ]] && break
    sleep 1800
  done
}
# 09/12 noite: ordem mudada a pedido de Fernanda (cota dela). Primeiro o que falta da detecção, depois a parte 2,
# e só no fim as 2 repetições extras de A15 (resultado_errado), que são as mais baratas de adiar.
for spec in sem_achado:A1,A2,A23 chamadores:A1,A2,A12 chamadas:A1,A2,A19 fatias:A1,A2,A20; do
  run_round "$spec"
done
echo "$(date -Is) detecção terminada; começa a parte 2" >> "$log"
scripts/piloto_2026-12-08_passagem.sh
for spec in resultado_errado_r2:A1,A2,A15 resultado_errado_r3:A1,A2,A15; do
  run_round "$spec"
done
echo "$(date -Is) fim da retomada" >> "$log"
