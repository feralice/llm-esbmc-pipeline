"""Monta dataset/bugs_novos_2026-11-17/ a partir dos PRs de correção listados em
docs/experimentos/rotulagem_bugs_novos_2026-11-17.md (17 casos menos o #7 pendente).

Mesmo layout de dataset/disciplina_pgene601/. Função, expressão e tipo esperado vêm
do diff e dos títulos dos PRs; a categoria segue uma regra fixa por tipo de correção
(ver CATEGORY_RULE). Nada aqui é lido da saída do pipeline.
"""

from __future__ import annotations

import ast
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

from build_disciplina_pgene601 import _excerpt, _grounded, _patch_touch
from fetch_v2_full_sources import _download, _raw_url

TARGET = ROOT / "dataset" / "bugs_novos_2026-11-17"
COHORT = "bugs_novos_2026-11-17"
FOLDERS = ("funcao_com_bug", "arquivo_com_bug", "arquivo_corrigido", "patches")

SPECS = [
    {"id": "bn_ddt4all_1722", "repo": "cedricp/ddt4all", "pr": 1722,
     "source_file": "src/ddt4all/core/elm/elm.py", "function": "request / send_can",
     "expression": "errorval(negrsp, rsp[6:8])", "expected_type": "TypeError",
     "category": "type_mismatch", "note": "errorval() recebe 2 argumentos e a correção passa 1"},
    {"id": "bn_ddt4all_1389", "repo": "cedricp/ddt4all", "pr": 1389,
     "source_file": "ecu.py", "function": "setValue",
     "expression": 'int("0b" + requestasbin, 2)', "expected_type": "ValueError",
     "category": "type_mismatch", "note": "int() recebe string com caractere não binário"},
    {"id": "bn_miio_1138", "repo": "rytilahti/python-miio", "pr": 1138,
     "source_file": "miio/gateway/devices/subdevice.py", "function": "get_property_exp",
     "expression": '"Got an exception while fetching properties %s: %s" % (properties)',
     "expected_type": "TypeError", "category": "type_mismatch",
     "note": "format com dois %s e um argumento"},
    {"id": "bn_pyxcp_288", "repo": "christoph2/pyxcp", "pr": 288,
     "source_file": "pyxcp/master/master.py", "function": "flash_program",
     "expression": (
         "self._generalized_downloader(address=address, data=data, "
         "maxCto=self.slaveProperties.pgmProcessor.maxCtoPgm, "
         "maxBs=self.slaveProperties.pgmProcessor.maxBsPgm, "
         "minSt=self.slaveProperties.pgmProcessor.minStPgm, "
         "master_block_mode=self.slaveProperties.pgmProcessor.masterBlockMode, "
         "dl_func=self.program, dl_next_func=self.programNext, callback=callback)"
     ), "expected_type": "TypeError", "category": "type_mismatch",
     "note": "address_ext é obrigatório em _generalized_downloader e a chamada não passa"},
    {"id": "bn_solis_448", "repo": "Pho3niX90/solis_modbus", "pr": 448,
     "source_file": "custom_components/solis_modbus/sensors/solis_base_sensor.py",
     "function": "get_step / dynamic_adjustments",
     "expression": "min(self.step, 0.1)", "expected_type": "TypeError",
     "category": "none_misuse", "note": "step None para sensores em ampères"},
    {"id": "bn_solarman_929", "repo": "davidrapan/ha-solarman", "pr": 929,
     "source_file": "custom_components/solarman/select.py", "function": "current_option",
     "expression": 'self._attr_extra_state_attributes["endpoints"]',
     "expected_type": "KeyError", "category": "invalid_precondition",
     "note": "chave ausente quando não há endpoints"},
    {"id": "bn_venus_434", "repo": "mr-manuel/venus-os_dbus-serialbattery", "pr": 434,
     "source_file": "dbus-serialbattery/dbushelper.py", "function": "publish_dbus",
     "expression": "self.battery.get_max_cell_voltage() - self.battery.get_min_cell_voltage()",
     "expected_type": "TypeError", "category": "none_misuse",
     "note": "subtração com None quando todas as tensões de célula são None"},
    {"id": "bn_venus_458", "repo": "mr-manuel/venus-os_dbus-serialbattery", "pr": 458,
     "source_file": "dbus-serialbattery/dbushelper.py", "function": "publish_battery",
     "expression": "(self.battery.temperature_1 * utils.TEMPERATURE_1_ADJUST[1]) + utils.TEMPERATURE_1_ADJUST[0]",
     "expected_type": "TypeError", "category": "none_misuse",
     "note": "multiplicação com temperatura None; o PR move a lógica para _adjust_temperature"},
    {"id": "bn_pai_651", "repo": "ParadoxAlarmInterface/pai", "pr": 651,
     "source_file": "paradox/paradox.py", "function": "handle_event_message",
     "expression": 'len(evt.change) > 0 and element', "expected_type": "KeyError",
     "category": "invalid_precondition",
     "note": "elemento criado por load_definitions() ainda sem 'key' antes do carregamento dos rótulos"},
    {"id": "bn_bambu_2066", "repo": "greghesp/ha-bambulab", "pr": 2066,
     "source_file": "custom_components/bambu_lab/pybambu/models.py", "function": "print_update",
     "expression": 'data.get("ipcam", {}).get("timelapse", self.timelapse)',
     "expected_type": "AttributeError", "category": "none_misuse",
     "note": "valor explícito null em ipcam"},
    {"id": "bn_bambu_2019", "repo": "greghesp/ha-bambulab", "pr": 2019,
     "source_file": "custom_components/bambu_lab/coordinator.py", "function": "_update_printer_error",
     "expression": "hadevice.id", "expected_type": "AttributeError",
     "category": "none_misuse", "note": "hadevice None durante a conexão inicial"},
    {"id": "bn_pymavlink_1245", "repo": "ArduPilot/pymavlink", "pr": 1245,
     "source_file": "mavutil.py", "function": "mavchildexec.close",
     "expression": "self.child.close()", "expected_type": "AttributeError",
     "category": "type_mismatch", "note": "Popen não tem close()"},
    {"id": "bn_bleak_1809", "repo": "hbldh/bleak", "pr": 1809,
     "source_file": "bleak/backends/p4android/client.py", "function": "is_connected",
     "expression": "self.__callbacks is not None", "expected_type": "AttributeError",
     "category": "variable_misuse",
     "note": "__callbacks não inicializado no __init__ antes da conexão"},
    {"id": "bn_thingsboard_2221", "repo": "thingsboard/thingsboard-gateway", "pr": 2221,
     "source_file": "thingsboard_gateway/gateway/tb_gateway_service.py",
     "function": "_load_connectors",
     "expression": (
         "TBModuleLoader.import_module(connector_type, self._default_connectors.get("
         "connector_type, connector_config_from_main.get('class')))"
     ), "expected_type": "TypeError", "category": "none_misuse",
     "note": "concatenação com module_name None em tb_loader.py l. 53"},
]

PENDING = [
    {"id": "bn_deye_272", "repo": "kbialek/deye-inverter-mqtt", "pr": 272,
     "motivo": "o registro diz __on_connect, mas o laço com self.__command_handlers (o diff altera) fica em "
               "__resubscribe_command_handlers, chamada por __on_connect. Decidir se a função rotulada é a que faz a chamada."},
    {"id": "bn_pycyphal_390", "repo": "OpenCyphal/pycyphal", "pr": 390,
     "motivo": "o registro diz callback, mas self._serial_port.close() (linha 455 do arquivo de origem, "
               "no bloco except) fica em _reader_thread_func, fora do callback aninhado. Merge por rebase: "
               "a versão com bug seria o pai de 48da0e5. Não entra no manifesto até confirmar a função."},
    {"id": "bn_deye_283", "repo": "kbialek/deye-inverter-mqtt", "pr": 283,
     "motivo": "o registro diz get_description, mas o trecho alterado está em initialize; "
               "o atributo sem valor é lido em handle_command (linha 73 do arquivo de origem). "
               "Não entra no manifesto até confirmar a função."},
]


def sh(*args: str) -> str:
    return subprocess.run(args, check=True, capture_output=True, text=True).stdout.strip()


def merge_and_parent(spec: dict) -> tuple[str, str]:
    repo = spec["repo"]
    merge = sh("gh", "pr", "view", str(spec["pr"]), "--repo", repo, "--json", "mergeCommit", "-q", ".mergeCommit.oid")
    parent = sh("gh", "api", f"repos/{repo}/commits/{merge}", "-q", ".parents[0].sha")
    return merge, parent


def resolve(source: str, name: str, expression: str) -> str:
    if "." in name:
        return name
    tree = ast.parse(source)
    found: list[str] = []

    def walk(node: ast.AST, chain: list[str]) -> None:
        for child in ast.iter_child_nodes(node):
            if isinstance(child, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
                path = [*chain, child.name]
                if child.name == name and isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    found.append(".".join(path))
                walk(child, path)
            else:
                walk(child, chain)

    walk(tree, [])
    if len(found) == 1:
        return found[0]
    holding = [f for f in found if _grounded(source, f, expression)]
    if len(holding) != 1:
        raise SystemExit(f"{name}: candidatos {found}, com a expressão {holding}")
    return holding[0]


def build_item(spec: dict) -> tuple[dict, str, str]:
    repo_url = f"https://github.com/{spec['repo']}"
    merge, buggy_sha = merge_and_parent(spec)
    buggy = _download(_raw_url(repo_url, buggy_sha, spec["source_file"]))
    fixed = _download(_raw_url(repo_url, merge, spec["source_file"]))
    if buggy is None or fixed is None:
        raise SystemExit(f"{spec['id']}: arquivo não baixado")
    qualified = " / ".join(resolve(buggy, n.strip(), spec["expression"]) for n in spec["function"].split(" / "))
    nodes = _grounded(buggy, qualified, spec["expression"])
    if not nodes:
        raise SystemExit(f"{spec['id']}: expressão {spec['expression']!r} não está em {qualified}")
    cut = _excerpt(buggy, qualified)
    if not _grounded(cut, qualified, spec["expression"]):
        raise SystemExit(f"{spec['id']}: expressão sumiu no recorte")
    _, touch_line = _patch_touch(buggy, fixed, nodes)
    name = f"{spec['id']}.py"
    (TARGET / "funcao_com_bug" / name).write_text(cut, encoding="utf-8")
    (TARGET / "arquivo_com_bug" / name).write_text(buggy, encoding="utf-8")
    (TARGET / "arquivo_corrigido" / name).write_text(fixed, encoding="utf-8")
    item = {
        "id": spec["id"],
        "cohort": COHORT,
        "function": qualified,
        "expression": spec["expression"],
        "categories": [],
        "line": min(n.lineno for n in nodes),
        "label_sources": {"expression": "linha_do_diff", "category": "removido_sem_validacao_humana"},
        "review": "patch_lido",
        "provenance": {
            "project": spec["repo"].split("/")[1],
            "repo_url": repo_url,
            "pr_url": f"{repo_url}/pull/{spec['pr']}",
            "source_file": spec["source_file"],
            "source_function": qualified,
            "buggy_commit": buggy_sha,
            "fixed_commit": merge,
            "buggy_commit_rule": "primeiro pai do merge",
        },
        "expected_type": spec["expected_type"],
    }
    return item, f"{spec['id']}: {qualified} linha={item['line']} patch_toca_linha={touch_line}", name


def main() -> None:
    for sub in FOLDERS:
        (TARGET / sub).mkdir(parents=True, exist_ok=True)
    items, lines = [], []
    for spec in SPECS:
        item, report, name = build_item(spec)
        items.append({**item, "file": name})
        lines.append(report)
        print(report, flush=True)
    policy = {"detection_scope": "only items not requiring patch context", "patch_context_items": []}
    description = (
        f"Bugs novos ({len(items)} casos) de PRs de correção integrados em projetos Python ciber-físicos. "
        "Congelados em 17/11/2026. Separado de dataset/disciplina_pgene601."
    )
    documents = {
        "ground_truths.json": items,
        "manifest.json": [{**i, "detection_file": f"funcao_com_bug/{i['file']}"} for i in items],
        "manifest_full.json": [{**i, "detection_file": f"arquivo_com_bug/{i['file']}"} for i in items],
    }
    for filename, docs in documents.items():
        payload = {"evaluation_policy": policy, "description": description, "items": docs}
        (TARGET / filename).write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    (TARGET / "pendentes.json").write_text(json.dumps(PENDING, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
