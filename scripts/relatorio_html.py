"""Writes relatorio.html and relatorio.md from the scan_report.json of a scan folder (idea B16), e.g. for scans
that ran before them. The old relatorio.md, if any, is kept as relatorio_detalhado.md when that file does not exist.
Usage: python scripts/relatorio_html.py PASTA [PASTA...]"""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from research_pipeline.verify.html_report import render_html  # noqa: E402
from research_pipeline.verify.md_report import render_markdown  # noqa: E402


def main(folders: list[str]) -> int:
    if not folders:
        print(__doc__, file=sys.stderr)
        return 2
    status = 0
    for folder in map(Path, folders):
        source = folder / "scan_report.json"
        if not source.is_file():
            print(f"{folder}: sem scan_report.json", file=sys.stderr)
            status = 1
            continue
        report = json.loads(source.read_text(encoding="utf-8"))
        old, detailed = folder / "relatorio.md", folder / "relatorio_detalhado.md"
        if old.exists() and not detailed.exists():
            old.rename(detailed)
        (folder / "relatorio.html").write_text(render_html(report), encoding="utf-8")
        old.write_text(render_markdown(report), encoding="utf-8")
        print(folder / "relatorio.md", folder / "relatorio.html")
    return status


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
