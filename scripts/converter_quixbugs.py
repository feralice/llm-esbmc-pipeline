"""Converts SV-Benchmarks QuixBugs tasks (python/quixbugs) to the layout of dataset/disciplina_pgene601.

    python scripts/converter_quixbugs.py RAW_DIR OUT_DIR NAME [NAME ...]

RAW_DIR holds NAME_1.py (buggy) and NAME_2.py (fixed), as downloaded from
https://gitlab.com/sosy-lab/benchmarking/sv-benchmarks/-/tree/main/python/quixbugs (MIT; adapted from QuixBugs,
https://github.com/jkoppel/QuixBugs). For each NAME it writes arquivo_com_bug/, arquivo_corrigido/ and one item
in ground_truths.json. The program keeps only the algorithm: the SV-COMP harness (`main`, the nondeterministic
inputs, the `assert`) is cut and kept in the ground truth as `spec_sv`, because the specification is the reference
to judge a postcondition, and must not be shown to the detector. These bugs return a wrong result; none raises an
exception, so `expected_type` is empty and `failure_kind` is "valor". Written with Claude Code on 07/12/2026.
"""

from __future__ import annotations

import ast
import difflib
import json
import sys
from pathlib import Path

LICENSE = ("# Adapted from QuixBugs (https://github.com/jkoppel/QuixBugs, MIT license, James Koppel) through the\n"
           "# SV-Benchmarks collection (python/quixbugs, SPDX-FileCopyrightText 2026 Bruno Farias).\n"
           "# The SV-COMP harness was removed; see ground_truths.json.\n\n")


def split(source: str) -> tuple[str, str, list[str]]:
    """(algorithm source, harness source of main, names of the algorithm functions)."""
    tree = ast.parse(source)
    lines = source.splitlines()
    keep, harness, names, imports = [], "", [], []
    for node in tree.body:
        if isinstance(node, ast.FunctionDef) and node.name == "main":
            harness = "\n".join(lines[node.lineno - 1:node.end_lineno])
        elif isinstance(node, ast.FunctionDef):
            keep.append("\n".join(lines[node.lineno - 1:node.end_lineno]))
            names.append(node.name)
        elif isinstance(node, (ast.Import, ast.ImportFrom)):
            if not any(a.name == "_sv_verifier" for a in node.names):
                imports.append("\n".join(lines[node.lineno - 1:node.end_lineno]))
    head = "\n".join(imports) + "\n\n\n" if imports else ""
    return head + "\n\n\n".join(keep) + "\n", harness, names


def first_change(bug: str, fixed: str) -> str:
    """The line of the buggy version that the fix changes (stripped)."""
    for line in difflib.unified_diff(bug.splitlines(), fixed.splitlines(), lineterm="", n=0):
        if line.startswith("-") and not line.startswith("---"):
            return line[1:].strip()
    raise ValueError("no changed line")


def convert(raw: Path, out: Path, names: list[str]) -> list[dict]:
    for sub in ("arquivo_com_bug", "arquivo_corrigido"):
        (out / sub).mkdir(parents=True, exist_ok=True)
    items = []
    for name in names:
        bug_src, harness, functions = split((raw / f"{name}_1.py").read_text())
        fixed_src, _, _ = split((raw / f"{name}_2.py").read_text())
        expression = first_change(bug_src, fixed_src)
        line = next(i for i, text in enumerate(bug_src.splitlines(), 1) if text.strip() == expression) + len(LICENSE.splitlines())
        for sub, text in (("arquivo_com_bug", bug_src), ("arquivo_corrigido", fixed_src)):
            (out / sub / f"qb_{name}.py").write_text(LICENSE + text)
        items.append({
            "id": f"qb_{name}", "cohort": "sv_quixbugs_amostra", "file": f"qb_{name}.py", "function": functions[0],
            "expression": expression, "line": line, "categories": ["wrong_result"], "expected_type": "", "failure_kind": "valor",
            "failure_kind_source": "sv-benchmarks: assertion-safety false em _1 e true em _2",
            "provenance": {"project": "QuixBugs", "license": "MIT", "source_task": f"python/quixbugs/{name}_1 e {name}_2",
                           "repo_url": "https://gitlab.com/sosy-lab/benchmarking/sv-benchmarks"},
            "spec_sv": harness})
    (out / "ground_truths.json").write_text(json.dumps(items, indent=2, ensure_ascii=False) + "\n")
    manifest = {"evaluation_policy": {"detection_scope": "all items; the spec_sv is never shown to the detector",
                                      "patch_context_items": []},
                "description": "QuixBugs sample from SV-Benchmarks (see README.md)",
                "items": [{**{k: v for k, v in item.items() if k != "spec_sv"},
                           "detection_file": f"arquivo_com_bug/{item['file']}"} for item in items]}
    (out / "manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n")
    return items


if __name__ == "__main__":
    for item in convert(Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3:]):
        print(item["id"], item["function"], "linha", item["line"], "|", item["expression"])
