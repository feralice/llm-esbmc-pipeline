#!/usr/bin/env bash
# Scans de repositórios Python da Amazon com o Codex (assinatura ChatGPT), no modo econômico.
# Uso: bash scripts/scan_amazon_codex_2026-12-15.sh boto3|botocore|aws-lambda-builders|aws-sdk-pandas|powertools|
#      aws-cli|sagemaker|chalice|aws-sam-cli|todos
# Sem YES=1 só simula (não chama a LLM). LIMIT muda o número de funções por repositório (padrão 20).
# LEAN=1 liga --codex-lean (contexto fixo do Codex de ~15 mil para ~6,3 mil tokens por chamada). O boto3 rodou sem.
# Configuração: motor de regras com a escada (B3), marca de stub (B4) e entrada pública (B5); no máximo 2 suspeitas
# por função vão ao ESBMC (B21), pré-filtro e funções idênticas verificadas uma vez.
# A partir de 17/12 (repositórios que começam depois do botocore): --profile completo, que soma o caminho de
# resultado errado (--scan-value-held), 2 novas tentativas em timeout do Codex e a marca de stub para objetos
# inventados em atributos de self.
set -euo pipefail
repo=${1:?informe boto3, botocore, aws-lambda-builders, aws-sdk-pandas, powertools ou todos}
ESBMC=${ESBMC:-$HOME/esbmc-oficial-v8.8/esbmc.sh}
root=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
limit=${LIMIT:-20}
if [[ $repo == todos ]]; then
  for r in boto3 botocore aws-lambda-builders aws-sdk-pandas powertools; do bash "$0" "$r" || echo "falhou: $r"; done
  exit 0
fi
case $repo in
  boto3) input=$HOME/alvos/boto3-upstream ;;
  botocore) input=$HOME/alvos/botocore-upstream ;;
  aws-lambda-builders) input=$HOME/alvos/aws-lambda-builders ;;
  aws-sdk-pandas) input=$HOME/alvos/aws-sdk-pandas ;;
  powertools) input=$HOME/alvos/powertools ;;
  aws-cli) input=$HOME/alvos/aws-cli ;;
  sagemaker) input=$HOME/alvos/sagemaker-python-sdk ;;
  chalice) input=$HOME/alvos/chalice ;;
  aws-sam-cli) input=$HOME/alvos/aws-sam-cli ;;
  *) echo "repo desconhecido: $repo" >&2; exit 2 ;;
esac
out=$root/artifacts/scan_amazon_codex_2026-12-15/$repo
confirm=(); [[ ${YES:-0} == 1 ]] && confirm=(--yes)
resume=(); [[ -f $out/scan_checkpoint.json ]] && resume=(--resume)
lean=(); [[ ${LEAN:-0} == 1 ]] && lean=(--codex-lean)
# Segundo lote (Fernanda, 17/12): foco em segurança, só nestes 4. Entra no prompt de detecção como preferência.
focus=()
case $repo in
  aws-cli|sagemaker|chalice|aws-sam-cli)
    focus=(--scan-focus "segurança: priorize funções que processam entrada externa (respostas HTTP ou de serviços, \
arquivos, configuração, variáveis de ambiente, argumentos de linha de comando) e exceções não tratadas que quem \
controla essa entrada consiga provocar (negação de serviço); aponte também injeção, caminho de arquivo e \
desserialização insegura, mesmo que o ESBMC não verifique") ;;
esac
mkdir -p "$out"
git -C "$input" rev-parse HEAD | tee "$out/commit_alvo.txt"
git -C "$root" rev-parse HEAD > "$out/commit_pipeline.txt"
"$ESBMC" --version | tee "$out/esbmc_versao.txt"
cd "$root"
.venv/bin/python -u src/main.py --mode scan --profile completo \
  --input "$input" --output-dir "$out" \
  --scan-rank pagerank --scan-limit "$limit" \
  --scan-prefilter --scan-dedupe --max-hypotheses-per-function 2 \
  --backend codex --synth-backend codex "${lean[@]}" "${focus[@]}" \
  --scan-verify engine --ladder --real-callee-check --public-entry-check \
  --esbmc-command "$ESBMC" --bound 5 --timeout 180 \
  "${resume[@]}" "${confirm[@]}" 2>&1 | tee -a "$out/run.log"
