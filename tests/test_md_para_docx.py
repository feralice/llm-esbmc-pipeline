"""Tests for the zero-dependency Markdown to DOCX converter."""

from __future__ import annotations

import importlib.util
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path

_SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "md_para_docx.py"
_SPEC = importlib.util.spec_from_file_location("md_para_docx", _SCRIPT)
assert _SPEC and _SPEC.loader
_MOD = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(_MOD)


def test_markdown_to_docx_produces_valid_ooxml_with_tables_lists_and_inline_styles(tmp_path: Path):
    md = tmp_path / "sample.md"
    md.write_text(
        "# Titulo principal\n\n"
        "> Nota em **destaque** com `codigo`.\n\n"
        "## Secao 1\n\n"
        "Texto normal com *italico* e **negrito**.\n\n"
        "- Item um\n"
        "  continuacao\n"
        "- Item dois\n\n"
        "1. Passo um\n"
        "2. Passo dois\n\n"
        "| Col A | Col B |\n"
        "|---|---|\n"
        "| `x` | **ok** |\n",
        encoding="utf-8",
    )
    out = _MOD.convert(md, tmp_path / "sample.docx")
    assert out.exists()
    with zipfile.ZipFile(out) as zf:
        assert zf.testzip() is None
        for name in zf.namelist():
            ET.fromstring(zf.read(name))
        doc = ET.fromstring(zf.read("word/document.xml"))
    ns = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
    assert len(doc.findall(".//w:tbl", ns)) == 1
    text = "".join(t.text or "" for t in doc.findall(".//w:t", ns))
    assert "Titulo principal" in text
    assert "Item um continuacao" in text
    assert "**" not in text
    assert "`" not in text
