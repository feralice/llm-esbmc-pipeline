#!/bin/bash
# Detecção com várias versões do prompt nos mesmos bugs (docs/experimentos/plano_comparacao_prompts_2026-12-22.md).
# Uso: MODELO=claude-sonnet-5-5 scripts/comparar_prompts.sh CHAVE REPETICAO VERSAO...   (DRY=1 só mostra)
#   CHAVE: ensaio, triagem ou confirmacao; VERSAO: V0 a V8. Blocos de 20 bugs; a ordem das versões gira a cada bloco.
# GASTA COTA da assinatura. Para em TETO_SEMANA % da semana; com TETO_JANELA % das 5 horas, espera. Repetir o comando
# continua de onde parou. O código roda de uma cópia feita na primeira vez, para uma edição não mudar a rodada no meio.
# BACKEND=agy_cli (Antigravity) ou ollama (local) roda outro modelo nos mesmos bugs, com a sua própria cópia do código.
# CORRIGIDO=1 mostra a versão consertada das mesmas funções (alarme falso) e grava em CHAVE_corrigida.
set -u
MAIN=$(cd "$(dirname "$0")/.." && pwd); PY=$MAIN/.venv/bin/python
MODELO=${MODELO:?informe MODELO}; CHAVE=${1:?chave}; REP=${2:?repetição}; shift 2
AMOSTRA=$MAIN/docs/experimentos/amostras/comparacao_prompts_2026-12-22.json
ROOT=$MAIN/artifacts/comparacao_prompts_2026-12-22/$CHAVE
BACKEND=${BACKEND:-claude_cli}
AUX=$MODELO; [[ $BACKEND == claude_cli ]] || AUX=claude-sonnet-5-5  # não é chamado nesta etapa
PIPE=$ROOT/pipeline; [[ $BACKEND == claude_cli ]] || PIPE=$ROOT/pipeline_$BACKEND
# COPIA=nome separa o código de uma melhoria do código das versões anteriores, que fica como estava.
PIPE=$PIPE${COPIA:+_$COPIA}; PROJETOS=$HOME/.cache/llm_esbmc/projetos
VERSAO=com_bug
if [[ ${CORRIGIDO:-0} == 1 ]]; then  # mesmo código do pipeline, outra pasta de resultados, projetos no commit do conserto
  [[ -f $PIPE/COPIA_OK ]] || { echo "rode antes a versão com bug: falta $PIPE"; exit 1; }
  VERSAO=corrigida; ROOT=${ROOT}_corrigida; PROJETOS=${PROJETOS}_corrigidos
fi
TETO_SEMANA=${TETO_SEMANA:-85}; TETO_JANELA=${TETO_JANELA:-85}
mkdir -p "$ROOT"
exec 9> "$ROOT/.trava-copia"; flock 9
if [[ ! -f $PIPE/COPIA_OK ]]; then
  mkdir -p "$PIPE"
  cp -r "$MAIN/src" "$MAIN/scripts" "$PIPE/"
  git -C "$MAIN" rev-parse HEAD > "$PIPE/commit.txt"
  git -C "$MAIN" diff HEAD > "$PIPE/alteracoes.diff"
  cp "$AMOSTRA" "$PIPE/amostra.json"; touch "$PIPE/COPIA_OK"
fi
flock -u 9
ulimit -v 8000000
say() { echo "$(date -Is) [$MODELO] $*" | tee -a "$ROOT/fila.log"; }
uso() { (cd /tmp && env -u ANTHROPIC_API_KEY claude -p "/usage" --setting-sources project < /dev/null 2>/dev/null) |
  sed -nE "s/^Current $1[^:]*: ([0-9]+)% used.*/\1/p" | head -1; }
uso_agy() { agy usage 2>/dev/null | sed -nE "s/^Gemini Models\t$1 Limit Remaining\t([0-9]+)%.*/\1/p" | head -1; }
espera_cota() {
  while :; do
    if [[ $BACKEND == ollama ]]; then semana=0; janela=0; return; fi
    if [[ $BACKEND == agy_cli ]]; then
      semana=$(uso_agy Weekly); janela=$(uso_agy "Five Hour"); semana=${semana:+$((100 - semana))}; janela=$((100 - ${janela:-100}))
    else
      semana=$(uso week); janela=$(uso session)
    fi
    if [[ -z $semana ]]; then say "não li a cota, espera 10 min"; sleep 600; continue; fi
    if (( semana >= TETO_SEMANA )); then say "teto da semana: $semana%. Fila parada."; exit 4; fi
    if (( ${janela:-0} < TETO_JANELA )); then return; fi
    say "janela de 5 h em $janela%, espera 15 min"; sleep 900
  done
}
versao() {
  case $1 in
    V0) VAR=A1,A2,A15; ESF=medium;;
    V1) VAR=A25,A15; ESF=medium;;
    V2) VAR=A26,A15; ESF=medium;;
    V3) VAR=A1,A2,A15,A10,A17; ESF=medium;;
    V4) VAR=A1,A2,A15,A10,A17,A24; ESF=medium;;
    V5) VAR=A1,A2,A15,A12; ESF=medium;;
    V6) VAR=A1,A2,A15; ESF=xhigh;;
    V7) VAR=A26,A15,A11; ESF=medium;;  # melhoria 1: V2 mais o arquivo em volta da função
    V8) VAR=A26,A15,A27; ESF=medium;;  # melhoria 2: V2, e a LLM pede o que quer ler do projeto
    *) say "versão desconhecida: $1"; exit 1;;
  esac
}
versoes=("$@"); [[ ${#versoes[@]} -gt 0 ]] || { say "informe as versões"; exit 1; }
total=$("$PY" -c "import json,sys; print(len(json.load(open(sys.argv[1]))[sys.argv[2]]))" "$PIPE/amostra.json" "$CHAVE")
for (( bloco = 0; bloco * 20 < total; bloco++ )); do
  mapfile -t itens < <("$PY" - "$PIPE/amostra.json" "$CHAVE" "$bloco" "$MAIN/dataset" "$VERSAO" <<'P'
import json, os, sys
sample, key, block, data, version = sys.argv[1:]
bugs = json.load(open(sample))[key][int(block) * 20:(int(block) + 1) * 20]
parts = json.load(open(f"{data}/bugsinpy_completo/partes.json"))["items"]
new = {}
for p in parts:
    new.setdefault(p["bug"], []).append(p["file"])
for b in bugs:
    for f in new.get(b, [None]):
        path = f"{data}/bugsinpy_completo/funcao_{version}/{f}" if f else f"{data}/bugs_reais/funcao_{version}/{b}.py"
        if version == "com_bug" or os.path.exists(path):  # o conserto apagou ou renomeou algumas funções
            print(path)
P
)
  for f in "${itens[@]}"; do [[ -f $f ]] || { say "falta $f"; exit 1; }; done
  # Duas pastas de contexto (dados antigos e novos): a A12 lê os chamadores de uma pasta só, então elas são juntadas.
  ctx=$ROOT/contexto; mkdir -p "$ctx"
  for f in "${itens[@]}"; do ln -sfn "${f/funcao_$VERSAO/arquivo_$([[ $VERSAO == corrigida ]] && echo corrigido || echo com_bug)}" "$ctx/$(basename "$f")"; done
  n=${#versoes[@]}
  for (( i = 0; i < n; i++ )); do
    v=${versoes[$(( (i + bloco) % n ))]}; versao "$v"
    nome=${MODELO#claude-}; out=$ROOT/$v-${nome//:/_}-r$REP/b$bloco
    [[ -f $out/TERMINOU ]] && continue
    args=(--mode hybrid --v2-stage detection --input "${itens[@]}" --v2-variants "$VAR" --backend "$BACKEND"
      --model "$MODELO" --claude-effort "$ESF" --synth-backend claude_cli --synth-model "$AUX" --profile congelado
      --context-sources "$ctx" --detection-cache "$out/cache" --esbmc-command "$HOME/esbmc-master/esbmc.sh"
      --bound 5 --timeout 180 --output-dir "$out")
    [[ $VAR == *A27* ]] && args+=(--project-sources "$PROJETOS")
    if [[ ${DRY:-0} == 1 ]]; then say "DRY bloco $bloco $v ($VAR, $ESF): ${#itens[@]} funções"; continue; fi
    espera_cota
    mkdir -p "$out"
    { echo "data: $(date -Is)"
      echo "pipeline: commit $(cat "$PIPE/commit.txt") mais $PIPE/alteracoes.diff (sha256 $(sha256sum "$PIPE/alteracoes.diff" | cut -c1-16))"
      echo "dados: BugsInPy, $CHAVE, versão $VERSAO, bloco $bloco, ${#itens[@]} funções, sha256 $(cat "${itens[@]}" | sha256sum | cut -c1-16)"
      echo "esbmc: não usado nesta etapa"
      echo "versão do prompt: $v = $VAR, esforço $ESF, repetição $REP"
      echo "modelo: $MODELO ($BACKEND); claude $(claude --version); agy $(agy --version); $(ollama --version 2>&1 | tail -1)"
      echo "cota antes: semana ${semana}%, janela ${janela}%"
      echo "comando: src/main.py ${args[*]}"; } >> "$out/registro.txt"
    say "bloco $bloco $v: começou (${#itens[@]} funções, semana ${semana}%)"
    falhas=0
    while :; do
      resume=(); [[ -f $out/v2_checkpoint.json ]] && resume=(--resume)
      (cd "$PIPE" && PYTHONPATH=src "$PY" -W ignore::SyntaxWarning src/main.py "${args[@]}" "${resume[@]}") >> "$out/run.log" 2>&1; code=$?
      echo "$(date -Is) saiu com $code" >> "$out/registro.txt"
      if [[ $code -eq 2 && $falhas -lt 2 ]]; then  # alguma chamada falhou: o --resume refaz só as que faltam
        falhas=$((falhas + 1)); say "bloco $bloco $v: detecção parcial, tentativa $falhas de 2 para completar"; continue
      fi
      [[ $code -eq 3 ]] || break
      say "bloco $bloco $v: cota esgotada, espera 30 min"; sleep 1800
    done
    "$PY" "$PIPE/scripts/custo_rodada.py" "$out" >> "$out/registro.txt" 2>&1
    say "bloco $bloco $v: saiu com $code"
    [[ $code -eq 0 ]] || { say "fila parada por erro"; exit "$code"; }
    touch "$out/TERMINOU"
  done
done
say "fim: $CHAVE r$REP ${versoes[*]}"
