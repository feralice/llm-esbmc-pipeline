#!/usr/bin/env bash
# Prepares everything the /verify command needs, on Linux x86_64:
#   1. the pipeline's Python environment ($LLM_ESBMC_HOME/.venv);
#   2. the official ESBMC v8.8 release, checked by its sha256, behind the same wrapper every run of the project
#      uses (--no-pointer-check --no-align-check), in ~/esbmc-oficial-v8.8 (used when ~/esbmc-master does not exist).
# What already exists is kept. Usage: bash extension/instalar.sh
set -euo pipefail

home_p=${LLM_ESBMC_HOME:-$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)}
esbmc_dir=${ESBMC_DIR:-$HOME/esbmc-oficial-v8.8}
url=https://github.com/esbmc/esbmc/releases/download/v8.8/esbmc-linux.zip
sha=6ca6ea531ce680924145fd3058fc3a22a8485153dea0ccd7e4a213cf59da230a

if [[ $(uname -s) != Linux || $(uname -m) != x86_64 ]]; then
  echo "A release do ESBMC usada aqui é só para Linux x86_64 (no Windows, use o WSL)." >&2
  exit 1
fi
command -v python3 >/dev/null || { echo "Falta o python3 (3.11 ou mais novo)." >&2; exit 1; }
python3 -c 'import sys; sys.exit(sys.version_info < (3, 11))' || { echo "O pipeline pede Python 3.11 ou mais novo." >&2; exit 1; }

if [[ ! -x $home_p/.venv/bin/python ]]; then
  echo "Criando o ambiente Python em $home_p/.venv"
  python3 -m venv "$home_p/.venv"
fi
"$home_p/.venv/bin/python" -m pip install --quiet -r "$home_p/requirements.txt"
"$home_p/.venv/bin/python" -m pip install --quiet -e "$home_p"

if [[ -x $esbmc_dir/esbmc.sh ]]; then
  echo "ESBMC já instalado: $esbmc_dir/esbmc.sh"
else
  command -v unzip >/dev/null || { echo "Falta o unzip." >&2; exit 1; }
  mkdir -p "$esbmc_dir"
  echo "Baixando o ESBMC v8.8 (cerca de 300 MB)"
  curl -fL --retry 3 -o "$esbmc_dir/esbmc-linux.zip" "$url"
  echo "$sha  $esbmc_dir/esbmc-linux.zip" | sha256sum -c -
  unzip -q -o "$esbmc_dir/esbmc-linux.zip" -d "$esbmc_dir/extraido"
  chmod +x "$esbmc_dir/extraido/release/bin/esbmc"
  cat > "$esbmc_dir/esbmc.sh" <<EOF
#!/bin/sh
# ESBMC official release v8.8 with the flags of every earlier run of the project.
exec "$esbmc_dir/extraido/release/bin/esbmc" --no-pointer-check --no-align-check "\$@"
EOF
  chmod +x "$esbmc_dir/esbmc.sh"
fi
"$esbmc_dir/esbmc.sh" --version

if [[ $esbmc_dir != "$HOME/esbmc-oficial-v8.8" ]]; then
  echo "ESBMC fora do lugar padrão: exporte LLM_ESBMC=$esbmc_dir/esbmc.sh"
fi
for cli in claude codex; do
  command -v "$cli" >/dev/null && echo "Encontrado: $cli" || echo "Não encontrado: $cli (só precisa do backend que for usar)"
done
echo
echo "Pronto. Para usar a extensão:"
echo "  export LLM_ESBMC_HOME=$home_p"
echo "  claude --plugin-dir \"\$LLM_ESBMC_HOME/extension\""
