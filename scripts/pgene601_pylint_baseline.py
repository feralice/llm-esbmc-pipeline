"""pylint baseline for the PGENE601 corpus, same hit rule as pgene601_mypy_baseline.py.

Uso: pylint_baseline.py PASTA_DO_DATASET SAIDA.json   (rodar com o python que tem pylint instalado)
"""

import json
import subprocess
import sys
from pathlib import Path

root = Path(sys.argv[1])
out = Path(sys.argv[2])
items = json.loads((root / "ground_truths.json").read_text())["items"]
UNRESOLVED_IMPORTS = "import-error,no-name-in-module"


def bug_lines(src: str, item) -> set[int]:
    lines = {item["line"]}
    rows = src.splitlines()
    for expr in item.get("crash_expressions") or []:
        key = expr.strip().splitlines()[0][:60]
        lines |= {i + 1 for i, r in enumerate(rows) if key in r}
    return lines


def pylint(path: Path, errors_only: bool) -> dict[int, list[str]]:
    cmd = [sys.executable, "-m", "pylint", "--output-format=json", "--score=n", f"--disable={UNRESOLVED_IMPORTS}"]
    if errors_only:
        cmd.append("-E")
    res = subprocess.run([*cmd, str(path)], capture_output=True, text=True, timeout=300, check=False)
    found: dict[int, list[str]] = {}
    for message in json.loads(res.stdout or "[]"):
        found.setdefault(message["line"], []).append(f'{message["symbol"]}: {message["message"]}')
    return found


rows = []
for item in items:
    buggy = root / "arquivo_com_bug" / item["file"]
    fixed = root / "arquivo_corrigido" / item["file"]
    targets = bug_lines(buggy.read_text(), item)
    row = {"id": item["id"], "exc": item["expected_type"], "lines": sorted(targets)}
    for key, errors_only in (("default", False), ("errors", True)):
        found = pylint(buggy, errors_only)
        hit = {line: found[line] for line in targets if line in found}
        row[key] = hit
        row[key + "_total"] = sum(len(v) for v in found.values())
        if hit:
            kept = {m for v in pylint(fixed, errors_only).values() for m in v}
            row[key + "_fixed_same_msg"] = any(m in kept for v in hit.values() for m in v)
    rows.append(row)
    print(item["id"], "default" if row["default"] else "-", "errors" if row["errors"] else "-", flush=True)
out.write_text(json.dumps(rows, indent=1, ensure_ascii=False))
