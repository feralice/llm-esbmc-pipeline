"""Traz os bugs do BugsInPy que ficaram fora de dataset/bugs_reais (conserto em várias funções ou arquivos).

    python scripts/coletar_bugsinpy_completo.py            # baixa e grava dataset/bugsinpy_completo/

Cada função que o conserto oficial mudou vira uma parte do mesmo bug (campo ``bug``): o bug conta como achado quando a LLM
aponta ao menos uma parte. O que mudou fora de função fica em ``fora_de_funcao``. Quando o arquivo com bug não pode ser
baixado, ele é refeito desfazendo o patch oficial no arquivo corrigido e marcado ``refeito_pelo_patch``. Um bug sem nenhuma
parte utilizável fica em ``recusados`` com o motivo. O dataset atual não é alterado. Escrito com Claude Code.
"""

from __future__ import annotations

import ast
import io
import json
import re
import subprocess
import sys
import tempfile
import warnings
import zipfile
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "src")]

from build_v2_bugsinpy import excerpt  # noqa: E402
from collect_validated_bugs import _TEST_PATH, BUGSINPY_ZIP, _existing_bugsinpy, _get, _info, _raw, parse_unified_diff  # noqa: E402

TARGET = ROOT / "dataset" / "bugsinpy_completo"
FOLDERS = ("funcao_com_bug", "arquivo_com_bug", "arquivo_corrigido")


def changed_functions(source: str, lines: list[int]) -> tuple[dict[str, list[int]], list[int]]:
    """Changed lines per top-level function or method, and the ones outside any."""
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", SyntaxWarning)
        tree = ast.parse(source)
    spans = []
    for node in tree.body:
        members = [(m, f"{node.name}.") for m in node.body] if isinstance(node, ast.ClassDef) else [(node, "")]
        for member, prefix in members:
            if isinstance(member, (ast.FunctionDef, ast.AsyncFunctionDef)):
                first = min([member.lineno, *(d.lineno for d in member.decorator_list)])
                spans.append((first, member.end_lineno, prefix + member.name))
    text = source.splitlines()
    inside: dict[str, list[int]] = {}
    outside: list[int] = []
    for line in sorted(set(lines)):
        name = next((name for first, last, name in spans if first <= line <= last), None)
        if name:
            inside.setdefault(name, []).append(line)
        elif line <= len(text) and text[line - 1].strip():
            outside.append(line)
    return inside, outside


def undo_patch(fixed: str, patch: str, path: str) -> str | None:
    """The buggy file, by reversing the part of the official patch that touches ``path``; None unless it applies exactly."""
    parts = re.split(r"(?m)^(?=diff --git )", patch)
    part = next((p for p in parts if f" b/{path}\n" in p), None)
    if part is None:
        return None
    with tempfile.TemporaryDirectory() as folder:
        target = Path(folder) / "f.py"
        target.write_text(fixed, encoding="utf-8")
        done = subprocess.run(["patch", "-R", "-s", "-F0", str(target)], input=part, text=True, capture_output=True, check=False)
        return target.read_text(encoding="utf-8") if done.returncode == 0 else None


def collect_bug(record: dict, patch: str) -> tuple[list[dict], dict | None]:
    """The parts of one bug, or the reason it has none."""
    hunks = parse_unified_diff(patch)
    files = [p for p in hunks if p.endswith(".py") and not _TEST_PATH.search(p)]
    if not files:
        return [], {**record, "motivo": "o conserto não muda arquivo Python que não seja de teste"}
    key = f"bip_{record['project'].replace('-', '_')}_{record['bugsinpy_id']}"
    parts, outside, problems = [], {}, []
    for path in files:
        fixed = _raw(record["repo_url"], record["fixed_commit"], path)
        buggy = _raw(record["repo_url"], record["buggy_commit"], path)
        origin = "baixado"
        if buggy is None and fixed is not None:
            buggy, origin = undo_patch(fixed, patch, path), "refeito_pelo_patch"
        if buggy is None or fixed is None:
            problems.append(f"{path}: arquivo {'corrigido' if fixed is None else 'com bug'} não obtido")
            continue
        if buggy == fixed:
            problems.append(f"{path}: arquivo com bug igual ao corrigido")
            continue
        try:
            inside, rest = changed_functions(buggy, [n for h in hunks[path] for n in h.changed_old_lines])
        except SyntaxError:
            problems.append(f"{path}: não é Python 3 válido")
            continue
        if rest:
            outside[path] = rest
        for function, lines in inside.items():
            cut = excerpt(buggy, function)
            if cut is None:
                problems.append(f"{path}: {function} não recortada")
                continue
            parts.append({"bug": key, "function": function, "linhas_mudadas": lines, "arquivo_original": path,
                          "origem_do_arquivo": origin, "_text": (cut, buggy, fixed)})
    if not parts:
        return [], {**record, "id": key, "motivo": "; ".join(problems) or "o conserto só muda código fora de função",
                    "fora_de_funcao": outside}
    for number, part in enumerate(parts, 1):
        part.update(id=f"{key}__p{number}", file=f"{key}__p{number}.py", partes=len(parts), fora_de_funcao=outside,
                    problemas=problems, provenance=record)
    return parts, None


def main() -> int:
    archive = _get(BUGSINPY_ZIP, binary=True)
    if archive is None:
        sys.exit("não consegui baixar o BugsInPy")
    zf = zipfile.ZipFile(io.BytesIO(archive))
    names, have, jobs, total = set(zf.namelist()), _existing_bugsinpy(), [], 0
    for name in sorted(names):
        match = re.search(r"/projects/([^/]+)/bugs/(\d+)/bug\.info$", name)
        if not match:
            continue
        total += 1
        project, number = match.groups()
        if (project, number) in have:
            continue
        folder = name.rsplit("/", 1)[0]
        info = _info(zf.read(name).decode("utf-8", "replace"))
        about = _info(zf.read(folder.split("/bugs/")[0] + "/project.info").decode("utf-8", "replace"))
        patch = folder + "/bug_patch.txt"
        jobs.append(({"project": project, "bugsinpy_id": number, "repo_url": about.get("github_url", ""),
                      "buggy_commit": info.get("buggy_commit_id", ""), "fixed_commit": info.get("fixed_commit_id", ""),
                      "failing_test": info.get("test_file", "")},
                     zf.read(patch).decode("utf-8", "replace") if patch in names else ""))
    with ThreadPoolExecutor(8) as pool:
        found = list(pool.map(lambda job: collect_bug(*job), jobs))
    items, refused = [p for parts, _ in found for p in parts], [r for _, r in found if r]
    for folder in FOLDERS:
        (TARGET / folder).mkdir(parents=True, exist_ok=True)
    for item in items:
        for folder, text in zip(FOLDERS, item.pop("_text"), strict=True):
            (TARGET / folder / item["file"]).write_text(text, encoding="utf-8")
    (TARGET / "partes.json").write_text(json.dumps({"items": items, "recusados": refused}, indent=1, ensure_ascii=False) + "\n",
                                        encoding="utf-8")
    bugs = Counter(i["bug"] for i in items)
    print(f"BugsInPy: {total} bugs; já em bugs_reais: {total - len(jobs)}; novos: {len(bugs)} bugs em {len(items)} funções; "
          f"recusados: {len(refused)}")
    print("arquivo com bug:", dict(Counter(i["origem_do_arquivo"] for i in items)))
    print("funções por bug:", sorted(Counter(bugs.values()).items()))
    for item in refused:
        print("recusado", item["project"], item["bugsinpy_id"], item["motivo"][:160])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
