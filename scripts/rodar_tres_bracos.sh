#!/bin/bash
# Os três jeitos (só LLM, LLM + execução, LLM + execução + ESBMC) na versão com bug e na corrigida.
# Uso: MODELO=claude-opus-5-5 scripts/rodar_tres_bracos.sh DATASET SAIDA      (sem SIM=1 só mostra os comandos)
#   BACKEND=codex MODELO=gpt-6.2-sol usa o plano do Codex, sem ferramentas (--codex-lean). O padrão é claude_cli.
#   DATASET: pasta com ground_truths.json, funcao_com_bug/, funcao_corrigida/, arquivo_com_bug/, arquivo_corrigido/ e
#   projetos/{com_bug,corrigida}/<id>/ (o projeto inteiro, que a variante A27 consulta).
# GASTA COTA com SIM=1. Os dois braços leem os mesmos achados pelo --detection-cache. Repetir o comando continua de onde parou.
# Para quando a semana chega a TETO_SEMANA % (lida antes de cada braço e a cada 3 min). O código roda de uma cópia em SAIDA/pipeline.
set -u
MAIN=$(cd "$(dirname "$0")/.." && pwd); cd "$MAIN" || exit 1
MODELO=${MODELO:?informe MODELO}; DS=$(realpath "${1:?dataset}"); OUT=$(realpath -m "${2:?saida}")
ESBMC=${ESBMC:-$HOME/esbmc-master/esbmc.sh}; PY=$MAIN/.venv/bin/python; PIPE=$OUT/pipeline; TETO_SEMANA=${TETO_SEMANA:-85}
BACKEND=${BACKEND:-claude_cli}; TETO_JANELA=${TETO_JANELA:-85}
[[ $BACKEND == claude_cli || $BACKEND == codex ]] || { echo "BACKEND: claude_cli ou codex"; exit 1; }
# Imprime "semana janela", em % usada. Ler a cota não gasta tokens.
cota() {
  if [[ $BACKEND == codex ]]; then
    { printf '%s\n' '{"id":1,"method":"initialize","params":{"clientInfo":{"name":"llm_esbmc","version":"1"}}}' \
        '{"method":"initialized"}' '{"id":2,"method":"account/rateLimits/read"}'; sleep 8; } | timeout 15 codex app-server 2>/dev/null |
      "$PY" -c 'import json, sys
for line in sys.stdin:
    data = json.loads(line)
    if data.get("id") == 2:
        limits = data["result"]["rateLimits"]
        print(int(limits["secondary"]["usedPercent"]), int(limits["primary"]["usedPercent"]))'
  else
    (cd /tmp && env -u ANTHROPIC_API_KEY claude -p "/usage" --setting-sources project < /dev/null 2>/dev/null) |
      sed -nE "s/^Current (week|session)[^:]*: ([0-9]+)% used.*/\1 \2/p" | awk '$1=="week" && w=="" {w=$2} $1=="session" {s=$2} END {if (w!="") print w, s+0}'
  fi
}
espera_cota() {
  while :; do
    read -r semana janela < <(cota) || { echo "$(date -Is) não li a cota, espera 10 min"; sleep 600; continue; }
    (( semana < TETO_SEMANA )) || { echo "$(date -Is) semana em $semana%: parado no teto de $TETO_SEMANA%"; exit 4; }
    (( janela >= TETO_JANELA )) || return 0
    echo "$(date -Is) janela de 5 h em $janela%, espera 15 min"; sleep 900
  done
}
if [[ ${SIM:-0} == 1 && ! -f $PIPE/COPIA_OK ]]; then
  mkdir -p "$PIPE"; cp -r "$MAIN/src" "$MAIN/scripts" "$PIPE/"
  git rev-parse HEAD > "$PIPE/commit.txt"; git diff HEAD > "$PIPE/alteracoes.diff"; touch "$PIPE/COPIA_OK"
fi
[[ -f $DS/ground_truths.json ]] || { echo "falta $DS/ground_truths.json"; exit 1; }
for versao in com_bug corrigida; do
  arq=arquivo_com_bug; [[ $versao == corrigida ]] && arq=arquivo_corrigido
  for d in "$DS/funcao_$versao" "$DS/$arq" "$DS/projetos/$versao"; do [[ -d $d ]] || { echo "falta $d"; exit 1; }; done
  for braco in cpython esbmc; do
    pasta=$OUT/$braco-$versao
    args=(--mode hybrid --v2-stage end-to-end --input "$DS/funcao_$versao" --verification-sources "$DS/$arq"
      --v2-variants A26,A15,A27 --project-sources "$DS/projetos/$versao" --check-findings
      --detection-cache "$OUT/achados-$versao" --backend "$BACKEND" --model "$MODELO" --claude-effort medium
      --synth-backend "$BACKEND" --synth-model "$MODELO" --profile congelado --none-check --real-callee-check --project-callees
      --verify-with "$braco" --esbmc-command "$ESBMC" --bound 5 --timeout 180 --output-dir "$pasta" --workers 2)
    [[ $versao == com_bug ]] && args+=(--fixed-sources "$DS/arquivo_corrigido")  # só depois da LLM, para resultado errado
    [[ $BACKEND == codex ]] && args+=(--codex-lean)
    if [[ ${SIM:-0} != 1 ]]; then echo "src/main.py ${args[*]}"; continue; fi
    [[ -f $pasta/TERMINOU ]] && continue
    espera_cota
    mkdir -p "$pasta"; echo "$(date -Is) $braco $versao: começou (semana $semana%, janela $janela%)"
    { echo "data: $(date -Is)"; echo "pipeline: commit $(cat "$PIPE/commit.txt") mais $PIPE/alteracoes.diff; cota antes: semana $semana%, janela $janela%"
      echo "dados: $DS, ground_truths sha256 $(sha256sum "$DS/ground_truths.json" | cut -c1-16)"
      echo "esbmc: $ESBMC, $("$ESBMC" --version 2>&1 | head -1) (não usado no braço cpython)"
      echo "modelo: $MODELO ($BACKEND); $($([[ $BACKEND == codex ]] && echo codex || echo claude) --version)"; echo "comando: src/main.py ${args[*]}"; } >> "$pasta/registro.txt"
    falhas=0
    while :; do
      resume=(); [[ -f $pasta/v2_checkpoint.json ]] && resume=(--resume)
      (cd "$PIPE" && PYTHONPATH=src exec setsid "$PY" -W ignore::SyntaxWarning src/main.py "${args[@]}" "${resume[@]}") >> "$pasta/run.log" 2>&1 &
      pid=$!; volta=0
      while kill -0 "$pid" 2>/dev/null; do
        sleep 5; volta=$((volta + 1)); (( volta % 36 == 0 )) || continue
        read -r semana janela < <(cota) || continue
        if (( semana >= TETO_SEMANA )); then
          echo "$(date -Is) parado no teto: semana $semana%" | tee -a "$pasta/registro.txt"; kill -TERM -- "-$pid"; wait "$pid"; exit 4
        fi
      done
      wait "$pid"; code=$?
      echo "$(date -Is) saiu com $code" >> "$pasta/registro.txt"
      if [[ $code -eq 2 && $falhas -lt 2 ]]; then falhas=$((falhas + 1)); continue; fi  # o --resume refaz só o que faltou
      [[ $code -eq 3 ]] || break
      echo "$(date -Is) cota esgotada, espera 30 min"; sleep 1800; espera_cota
    done
    echo "cota depois: $(cota) (semana janela)" >> "$pasta/registro.txt"
    "$PY" "$PIPE/scripts/custo_rodada.py" "$pasta" >> "$pasta/registro.txt" 2>&1
    [[ $code -eq 0 ]] || { echo "$braco $versao saiu com $code; veja $pasta/run.log"; exit "$code"; }
    touch "$pasta/TERMINOU"
  done
done
[[ ${SIM:-0} == 1 ]] || exit 0
r=v2_verify_report.json
"$PY" "$PIPE/scripts/comparar_bracos.py" --gabarito "$DS/ground_truths.json" --saida "$OUT/tabela.md" \
  --execucao "$OUT/cpython-com_bug/$r" "$OUT/cpython-corrigida/$r" --esbmc "$OUT/esbmc-com_bug/$r" "$OUT/esbmc-corrigida/$r"
