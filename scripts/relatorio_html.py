"""Writes relatorio.html from the scan_report.json of a scan folder (idea B16), e.g. for scans that ran before the
page existed. Usage: python scripts/relatorio_html.py PASTA [PASTA...]"""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from research_pipeline.verify.html_report import render_html  # noqa: E402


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
        target = folder / "relatorio.html"
        target.write_text(render_html(json.loads(source.read_text(encoding="utf-8"))), encoding="utf-8")
        print(target)
    return status


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
