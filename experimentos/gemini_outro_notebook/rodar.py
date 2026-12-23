#!/usr/bin/env python3
"""Roda no Gemini (Antigravity) as versões do prompt nos mesmos 100 bugs, em outro computador. Passo a passo: LEIA-ME.md.

Repetir o comando continua de onde parou. Não precisa de ESBMC: esta etapa é só a detecção pela LLM.
"""

from __future__ import annotations

import argparse
import datetime
import json
import os
import shutil
import subprocess
import sys
import threading
import time
import zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
DATA, OUT = HERE / "dados", HERE / "resultados"
# As mesmas de scripts/comparar_prompts.sh. A V6 só muda o esforço do Claude, então não existe aqui.
VERSIONS = {"V0": "A1,A2,A15", "V1": "A25,A15", "V2": "A26,A15", "V3": "A1,A2,A15,A10,A17",
            "V4": "A1,A2,A15,A10,A17,A24", "V5": "A1,A2,A15,A12"}
_LOCK = threading.Lock()


def say(text: str) -> None:
    line = f"{datetime.datetime.now().astimezone().isoformat(timespec='seconds')} {text}"
    with _LOCK:
        print(line, flush=True)
        OUT.mkdir(exist_ok=True)
        with (OUT / "fila.log").open("a", encoding="utf-8") as log:
            log.write(line + "\n")


def output_of(*command: str) -> str:
    try:
        done = subprocess.run(command, capture_output=True, text=True, timeout=60, stdin=subprocess.DEVNULL, cwd=REPO)
    except (OSError, subprocess.TimeoutExpired):
        return "não registrado"
    return (done.stdout or done.stderr).strip() or "não registrado"


def run_block(version: str, block: int, files: list[str], model: str) -> bool:
    out = OUT / f"{version}-{model}-r1" / f"b{block}"
    if (out / "TERMINOU").exists():
        return True
    out.mkdir(parents=True, exist_ok=True)
    command = [sys.executable, "-W", "ignore::SyntaxWarning", str(REPO / "src/main.py"), "--mode", "hybrid",
               "--v2-stage", "detection", "--input", *[str(DATA / "funcao_com_bug" / f) for f in files],
               "--v2-variants", VERSIONS[version], "--backend", "agy_cli", "--model", model,
               "--synth-backend", "claude_cli", "--synth-model", "claude-sonnet-5-5", "--operational-retries", "2",
               "--no-auto-lessons", "--context-sources", str(DATA / "contexto"), "--detection-cache", str(out / "cache"),
               "--bound", "5", "--timeout", "180", "--output-dir", str(out)]
    with (out / "registro.txt").open("a", encoding="utf-8") as record:
        record.write(f"data: {datetime.datetime.now().astimezone().isoformat(timespec='seconds')}\n"
                     f"pipeline: commit {output_of('git', 'rev-parse', 'HEAD')}\n"
                     f"mudancas locais: {output_of('git', 'status', '--short', '--untracked-files=no')}\n"
                     f"dados: BugsInPy, triagem, bloco {block}, {len(files)} funções\nesbmc: não usado nesta etapa\n"
                     f"versão do prompt: {version} = {VERSIONS[version]}\nmodelo: {model} (agy_cli {output_of('agy', '--version')})\n"
                     f"cota antes: {output_of('agy', 'usage')}\ncomando: {' '.join(command[1:])}\n")
    say(f"bloco {block} {version}: começou ({len(files)} funções)")
    failures = 0
    while True:
        resume = ["--resume"] if (out / "v2_checkpoint.json").exists() else []
        with (out / "run.log").open("a", encoding="utf-8") as log:
            code = subprocess.run(command + resume, stdout=log, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL,
                                  cwd=REPO, env={**os.environ, "PYTHONPATH": str(REPO / "src")}).returncode
        with (out / "registro.txt").open("a", encoding="utf-8") as record:
            record.write(f"{datetime.datetime.now().astimezone().isoformat(timespec='seconds')} saiu com {code}\n")
        if code == 0:
            (out / "TERMINOU").touch()
            say(f"bloco {block} {version}: terminou")
            return True
        if code == 3:
            say(f"bloco {block} {version}: cota esgotada, espera 30 min")
            time.sleep(1800)
        elif code == 2 and failures < 2:
            failures += 1
            say(f"bloco {block} {version}: faltaram respostas, tentativa {failures} de 2")
        else:
            say(f"bloco {block} {version}: PAROU com erro {code}; veja {out / 'run.log'}")
            return False


def pack() -> int:
    if not OUT.exists():
        print("Ainda não há resultados.")
        return 1
    print("Criado:", shutil.make_archive(str(HERE / "resultados_gemini"), "zip", OUT))
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("versoes", nargs="*", default=[], help="V0 a V5, por exemplo: V0 V2 V5")
    parser.add_argument("--modelo", default="gemini-4-neon-medium")
    parser.add_argument("--paralelo", type=int, default=3, help="versões ao mesmo tempo (padrão: 3)")
    parser.add_argument("--teste", action="store_true", help="só 1 função, para ver se tudo funciona")
    parser.add_argument("--empacotar", action="store_true", help="junta os resultados em resultados_gemini.zip")
    args = parser.parse_args()
    if args.empacotar:
        return pack()
    if os.name == "nt":
        print("No Windows, rode dentro do WSL: o prompt é maior que o limite de comando do Windows.")
        return 1
    versions = args.versoes or (["V0"] if args.teste else [])
    if not versions:
        parser.error("diga as versões, por exemplo: rodar.py V0 V2 V5")
    if unknown := [v for v in versions if v not in VERSIONS]:
        parser.error(f"versão desconhecida: {', '.join(unknown)}")
    if shutil.which("agy") is None:
        print("Não achei o comando 'agy' (Antigravity). Veja o passo 1 do LEIA-ME.md.")
        return 1
    if args.modelo not in output_of("agy", "models"):
        print(f"Esta conta não oferece {args.modelo}. Me mande a lista de 'agy models' antes de trocar de modelo.")
        return 1
    if not (DATA / "blocos.json").exists():
        with zipfile.ZipFile(HERE / "dados.zip") as archive:
            archive.extractall(DATA)
    blocks = json.loads((DATA / "blocos.json").read_text(encoding="utf-8"))
    if args.teste:
        global OUT
        OUT = HERE / "teste"
        blocks, versions = [blocks[0][:1]], versions[:1]
    ok = True
    for number, files in enumerate(blocks):  # um bloco inteiro por vez: parar no meio ainda deixa blocos comparáveis
        with ThreadPoolExecutor(max_workers=max(1, args.paralelo)) as pool:
            ok = all(list(pool.map(lambda v: run_block(v, number, files, args.modelo), versions))) and ok
        if not ok:
            return 1
    say("FIM: tudo pronto" + (" (teste)" if args.teste else ". Agora rode com --empacotar"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
