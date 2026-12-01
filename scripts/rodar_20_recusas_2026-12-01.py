"""Roda de novo, com um ESBMC dado, os programas de teste dos 20 defeitos que o ESBMC recusou em 16/11.

Escrito pela IA (Claude Code) a pedido de Fernanda, em 01/12/2026.

Uso: python -I scripts/rodar_20_recusas_2026-12-01.py ESBMC SAIDA.json
Lê `v2_verify_report.json` da rodada de 16/11, pega o programa de teste gravado de cada hipótese dos 20
casos e roda o ESBMC com as flags da rodada (--unwind 5, --multi-property, sem checagem de ponteiro e
de alinhamento, 180 s). Grava a resposta resumida de cada um. Não chama a LLM e não muda o programa.
"""
import json
import re
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
RELATORIO = RAIZ / "artifacts/pgene601/congelado-2026-11-16-r1/v2_verify_report.json"
CASOS = ("pymavlink_1259 opcua_1131 opcua_1955 pythoncan_1811 cantools_595 pythoncan_1599 pythoncan_1293 "
         "pyserial_820 pymavlink_1217 opcua_1826 udsoncan_198 pythoncan_713 ros2cli_646 minimqtt_5 umqtt_1149 "
         "pymavlink_1058 pymodbus_2977 udsoncan_291 mavproxy_989 mavproxy_741").split()
FLAGS = ["--no-pointer-check", "--no-align-check", "--unwind", "5", "--multi-property"]


def resumo(saida: str) -> str:
    for padrao in (r"ERROR: [^\n]+", r"uncaught exception[^\n]*", r"Violated property:[^\n]*\n[^\n]*\n[^\n]*",
                   r"VERIFICATION (?:SUCCESSFUL|FAILED)", r"Segmentation fault|Aborted|terminate called[^\n]*"):
        achado = re.search(padrao, saida)
        if achado:
            return achado.group(0).replace("\n", " | ")[:300]
    return saida.strip().splitlines()[-1][:300] if saida.strip() else "(sem saída)"


def main(esbmc: str, destino: str) -> None:
    relatorio = json.loads(RELATORIO.read_text())
    linhas = []
    for r in relatorio["results"]:
        h = r["hypothesis"]
        achado = re.search(r"cps_(\w+)\.py", h["file"])
        if not achado or achado.group(1) not in CASOS:
            continue
        programa = r.get("program_path") or ""
        linha = {"caso": achado.group(1), "funcao": h["function"], "veredito_16_11": r["verdict"],
                 "programa": programa}
        if not programa or not (RAIZ / programa).exists():
            linha["agora"] = "sem programa gravado"
        else:
            try:
                p = subprocess.run(["timeout", "180", esbmc, *FLAGS, str(RAIZ / programa)],
                                   capture_output=True, text=True, errors="replace")
                linha["codigo"] = p.returncode
                linha["agora"] = resumo(p.stdout + p.stderr)
            except OSError as erro:
                linha["agora"] = f"falha ao rodar: {erro}"
        linhas.append(linha)
        print(linha["caso"], "|", linha["funcao"], "|", linha["agora"], flush=True)
    Path(destino).write_text(json.dumps(linhas, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
