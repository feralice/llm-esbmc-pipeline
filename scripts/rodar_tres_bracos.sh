#!/bin/bash
# Os três jeitos (só LLM, LLM + execução, LLM + execução + ESBMC) na versão com bug e na corrigida.
# Uso: MODELO=claude-opus-5-5 scripts/rodar_tres_bracos.sh DATASET SAIDA      (sem SIM=1 só mostra os comandos)
#   DATASET: pasta com ground_truths.json, funcao_com_bug/, funcao_corrigida/, arquivo_com_bug/, arquivo_corrigido/ e
#   projetos/{com_bug,corrigida}/<id>/ (o projeto inteiro, que a variante A27 consulta).
# GASTA COTA com SIM=1. Os dois braços leem os mesmos achados pelo --detection-cache. Repetir o comando continua de onde parou.
set -u
MAIN=$(cd "$(dirname "$0")/.." && pwd); cd "$MAIN" || exit 1
MODELO=${MODELO:?informe MODELO}; DS=$(realpath "${1:?dataset}"); OUT=$(realpath -m "${2:?saida}")
ESBMC=${ESBMC:-$HOME/esbmc-master/esbmc.sh}
[[ -f $DS/ground_truths.json ]] || { echo "falta $DS/ground_truths.json"; exit 1; }
for versao in com_bug corrigida; do
  arq=arquivo_com_bug; [[ $versao == corrigida ]] && arq=arquivo_corrigido
  for d in "$DS/funcao_$versao" "$DS/$arq" "$DS/projetos/$versao"; do [[ -d $d ]] || { echo "falta $d"; exit 1; }; done
  for braco in cpython esbmc; do
    pasta=$OUT/$braco-$versao
    args=(--mode hybrid --v2-stage end-to-end --input "$DS/funcao_$versao" --verification-sources "$DS/$arq"
      --v2-variants A26,A15,A27 --project-sources "$DS/projetos/$versao" --check-findings
      --detection-cache "$OUT/achados-$versao" --backend claude_cli --model "$MODELO" --claude-effort medium
      --synth-backend claude_cli --synth-model "$MODELO" --profile congelado --none-check --real-callee-check
      --verify-with "$braco" --esbmc-command "$ESBMC" --bound 5 --timeout 180 --output-dir "$pasta")
    if [[ ${SIM:-0} != 1 ]]; then echo "src/main.py ${args[*]}"; continue; fi
    [[ -f $pasta/TERMINOU ]] && continue
    mkdir -p "$pasta"
    { echo "data: $(date -Is)"; echo "pipeline: $(git rev-parse HEAD); mudanças locais: $(git status --porcelain -- src scripts | wc -l) arquivos"
      echo "dados: $DS, ground_truths sha256 $(sha256sum "$DS/ground_truths.json" | cut -c1-16)"
      echo "esbmc: $ESBMC, $("$ESBMC" --version 2>&1 | head -1) (não usado no braço cpython)"
      echo "modelo: $MODELO (claude_cli); claude $(claude --version)"; echo "comando: src/main.py ${args[*]}"; } >> "$pasta/registro.txt"
    resume=(); [[ -f $pasta/v2_checkpoint.json ]] && resume=(--resume)
    PYTHONPATH=src .venv/bin/python -W ignore::SyntaxWarning src/main.py "${args[@]}" "${resume[@]}" >> "$pasta/run.log" 2>&1; code=$?
    echo "$(date -Is) saiu com $code" >> "$pasta/registro.txt"
    .venv/bin/python scripts/custo_rodada.py "$pasta" >> "$pasta/registro.txt" 2>&1
    [[ $code -eq 0 ]] || { echo "$braco $versao saiu com $code; veja $pasta/run.log"; exit "$code"; }
    touch "$pasta/TERMINOU"
  done
done
[[ ${SIM:-0} == 1 ]] || exit 0
r=v2_verify_report.json
.venv/bin/python scripts/comparar_bracos.py --gabarito "$DS/ground_truths.json" --saida "$OUT/tabela.md" \
  --execucao "$OUT/cpython-com_bug/$r" "$OUT/cpython-corrigida/$r" --esbmc "$OUT/esbmc-com_bug/$r" "$OUT/esbmc-corrigida/$r"
