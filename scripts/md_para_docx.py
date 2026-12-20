#!/usr/bin/env python3
"""Converte um arquivo Markdown estruturado em um .docx limpo (OOXML, sem dependências externas).

Suporta títulos (#, ##, ###), citações (>), listas (-, 1.), tabelas Markdown,
negrito (**...**), itálico (*...*), código inline (`...`) e separadores (---).
Ideal para subir direto no Google Docs mantendo hierarquia, tabelas e legibilidade.

Uso:
    python3 scripts/md_para_docx.py docs/projeto/RESUMO_PARA_ORIENTADOR_2026-12-20.md
"""

from __future__ import annotations

import re
import sys
import zipfile
from pathlib import Path
from xml.sax.saxutils import escape

_W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
_INLINE = re.compile(r"(\*\*[^*]+\*\*|`[^`]+`|\*[^*\n]+\*)")
_ORDERED = re.compile(r"^(\d+)\.\s+(.*)$")


def _runs_xml(text: str, *, bold: bool = False, italic: bool = False, color: str | None = None,
              size_half_pt: int | None = None) -> str:
    parts: list[str] = []
    pos = 0
    for match in _INLINE.finditer(text):
        if match.start() > pos:
            parts.append(_run(text[pos:match.start()], bold=bold, italic=italic, color=color, size_half_pt=size_half_pt))
        token = match.group(0)
        if token.startswith("**") and token.endswith("**"):
            parts.append(_run(token[2:-2], bold=True, italic=italic, color=color, size_half_pt=size_half_pt))
        elif token.startswith("`") and token.endswith("`"):
            parts.append(_run(token[1:-1], bold=bold, italic=False, color=color or "1F2937",
                              size_half_pt=(size_half_pt - 2) if size_half_pt else 19, font="Consolas",
                              shading="F3F4F6"))
        elif token.startswith("*") and token.endswith("*"):
            parts.append(_run(token[1:-1], bold=bold, italic=True, color=color, size_half_pt=size_half_pt))
        pos = match.end()
    if pos < len(text):
        parts.append(_run(text[pos:], bold=bold, italic=italic, color=color, size_half_pt=size_half_pt))
    return "".join(parts)


def _run(text: str, *, bold: bool = False, italic: bool = False, color: str | None = None,
         size_half_pt: int | None = None, font: str | None = None, shading: str | None = None) -> str:
    rpr: list[str] = []
    if font:
        rpr.append(f'<w:rFonts w:ascii="{font}" w:hAnsi="{font}" w:cs="{font}"/>')
    if bold:
        rpr.append("<w:b/>")
    if italic:
        rpr.append("<w:i/>")
    if color:
        rpr.append(f'<w:color w:val="{color}"/>')
    if size_half_pt:
        rpr.append(f'<w:sz w:val="{size_half_pt}"/><w:szCs w:val="{size_half_pt}"/>')
    if shading:
        rpr.append(f'<w:shd w:val="clear" w:color="auto" w:fill="{shading}"/>')
    props = f"<w:rPr>{''.join(rpr)}</w:rPr>" if rpr else ""
    return f'<w:r>{props}<w:t xml:space="preserve">{escape(text)}</w:t></w:r>'


def _paragraph(text: str, *, style: str | None = None, space_before: int = 0, space_after: int = 120,
               indent_left: int = 0, border_left: str | None = None, shading: str | None = None,
               bold: bool = False, italic: bool = False, color: str | None = None,
               size_half_pt: int | None = None) -> str:
    ppr: list[str] = []
    if style:
        ppr.append(f'<w:pStyle w:val="{style}"/>')
    ppr.append(f'<w:spacing w:before="{space_before}" w:after="{space_after}" w:line="276" w:lineRule="auto"/>')
    if indent_left:
        ppr.append(f'<w:ind w:left="{indent_left}"/>')
    if border_left:
        ppr.append(f'<w:pBdr><w:left w:val="single" w:sz="18" w:space="8" w:color="{border_left}"/></w:pBdr>')
    if shading:
        ppr.append(f'<w:shd w:val="clear" w:color="auto" w:fill="{shading}"/>')
    return f"<w:p><w:pPr>{''.join(ppr)}</w:pPr>{_runs_xml(text, bold=bold, italic=italic, color=color, size_half_pt=size_half_pt)}</w:p>"


def _table(rows: list[list[str]]) -> str:
    if not rows:
        return ""
    ncols = max(len(r) for r in rows)
    total_twips = 9360  # ~16.5 cm (A4 with 2.2 cm margins)
    col_width = max(total_twips // max(ncols, 1), 800)
    grid = "".join(f'<w:gridCol w:w="{col_width}"/>' for _ in range(ncols))
    tr_xml: list[str] = []
    for row_idx, row in enumerate(rows):
        padded = row + [""] * (ncols - len(row))
        is_header = row_idx == 0
        fill = "1E3A5F" if is_header else ("F8FAFC" if row_idx % 2 == 0 else "FFFFFF")
        text_color = "FFFFFF" if is_header else "111827"
        cells: list[str] = []
        for cell in padded:
            tc_pr = (
                f'<w:tcPr><w:tcW w:w="{col_width}" w:type="dxa"/>'
                f'<w:shd w:val="clear" w:color="auto" w:fill="{fill}"/>'
                '<w:tcMar><w:top w:w="90" w:type="dxa"/><w:bottom w:w="90" w:type="dxa"/>'
                '<w:left w:w="110" w:type="dxa"/><w:right w:w="110" w:type="dxa"/></w:tcMar></w:tcPr>'
            )
            p = _paragraph(cell.strip(), space_before=0, space_after=0, bold=is_header,
                           color=text_color, size_half_pt=19)
            cells.append(f"<w:tc>{tc_pr}{p}</w:tc>")
        tr_pr = "<w:trPr><w:tblHeader/><w:cantSplit/></w:trPr>" if is_header else "<w:trPr><w:cantSplit/></w:trPr>"
        tr_xml.append(f"<w:tr>{tr_pr}{''.join(cells)}</w:tr>")
    tbl_pr = (
        '<w:tblPr><w:tblW w:w="9360" w:type="dxa"/>'
        '<w:tblBorders>'
        '<w:top w:val="single" w:sz="4" w:space="0" w:color="CBD5E1"/>'
        '<w:bottom w:val="single" w:sz="6" w:space="0" w:color="94A3B8"/>'
        '<w:insideH w:val="single" w:sz="4" w:space="0" w:color="E2E8F0"/>'
        '<w:left w:val="none"/><w:right w:val="none"/><w:insideV w:val="none"/>'
        '</w:tblBorders></w:tblPr>'
    )
    return f"<w:tbl>{tbl_pr}<w:tblGrid>{grid}</w:tblGrid>{''.join(tr_xml)}</w:tbl><w:p><w:pPr><w:spacing w:after=\"120\"/></w:pPr></w:p>"


def _parse_table_row(line: str) -> list[str]:
    stripped = line.strip()
    if stripped.startswith("|"):
        stripped = stripped[1:]
    if stripped.endswith("|"):
        stripped = stripped[:-1]
    return [cell.strip() for cell in stripped.split("|")]


def _is_table_separator(line: str) -> bool:
    cells = _parse_table_row(line)
    return bool(cells) and all(re.fullmatch(r":?-{3,}:?", c) for c in cells)


def markdown_to_document_xml(markdown: str) -> str:
    lines = markdown.splitlines()
    blocks: list[str] = []
    i = 0
    while i < len(lines):
        raw = lines[i]
        stripped = raw.strip()
        if not stripped or stripped == "---":
            i += 1
            continue
        if stripped.startswith("# "):
            blocks.append(_paragraph(stripped[2:].strip(), style="Heading1", space_before=60, space_after=180,
                                     bold=True, color="1E3A5F", size_half_pt=34))
            i += 1
            continue
        if stripped.startswith("## "):
            blocks.append(_paragraph(stripped[3:].strip(), style="Heading2", space_before=240, space_after=120,
                                     bold=True, color="1E3A5F", size_half_pt=26))
            i += 1
            continue
        if stripped.startswith("### "):
            blocks.append(_paragraph(stripped[4:].strip(), style="Heading3", space_before=180, space_after=80,
                                     bold=True, color="334155", size_half_pt=23))
            i += 1
            continue
        if stripped.startswith("> "):
            quote_lines: list[str] = []
            while i < len(lines) and lines[i].strip().startswith(">"):
                quote_lines.append(lines[i].strip().lstrip(">").strip())
                i += 1
            blocks.append(_paragraph(" ".join(quote_lines), space_before=80, space_after=140,
                                     indent_left=260, border_left="1E3A5F", shading="F1F5F9",
                                     color="334155", size_half_pt=20))
            continue
        if stripped.startswith("|") and i + 1 < len(lines) and _is_table_separator(lines[i + 1]):
            rows = [_parse_table_row(stripped)]
            i += 2
            while i < len(lines) and lines[i].strip().startswith("|"):
                rows.append(_parse_table_row(lines[i]))
                i += 1
            blocks.append(_table(rows))
            continue
        if stripped.startswith("- "):
            item_lines = [stripped[2:].strip()]
            i += 1
            while i < len(lines) and lines[i].startswith("  ") and not lines[i].strip().startswith(("-", "|", ">")):
                item_lines.append(lines[i].strip())
                i += 1
            blocks.append(_paragraph("•  " + " ".join(item_lines), space_before=20, space_after=80,
                                     indent_left=360, size_half_pt=21))
            continue
        ordered = _ORDERED.match(stripped)
        if ordered:
            num, first = ordered.group(1), ordered.group(2).strip()
            item_lines = [first]
            i += 1
            while i < len(lines) and lines[i].startswith("  ") and not lines[i].strip().startswith(("-", "|", ">")):
                item_lines.append(lines[i].strip())
                i += 1
            blocks.append(_paragraph(f"{num}.  " + " ".join(item_lines), space_before=20, space_after=90,
                                     indent_left=360, size_half_pt=21))
            continue
        para_lines = [stripped]
        i += 1
        while (
            i < len(lines)
            and lines[i].strip()
            and not lines[i].strip().startswith(("#", ">", "- ", "|", "---"))
            and not _ORDERED.match(lines[i].strip())
        ):
            para_lines.append(lines[i].strip())
            i += 1
        blocks.append(_paragraph(" ".join(para_lines), space_before=0, space_after=120, size_half_pt=21))

    sect_pr = (
        '<w:sectPr>'
        '<w:pgSz w:w="11906" w:h="16838"/>'
        '<w:pgMar w:top="1247" w:right="1247" w:bottom="1247" w:left="1247" '
        'w:header="708" w:footer="708" w:gutter="0"/>'
        '</w:sectPr>'
    )
    return (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        f'<w:document xmlns:w="{_W_NS}"><w:body>{"".join(blocks)}{sect_pr}</w:body></w:document>'
    )


_CONTENT_TYPES = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
  <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
  <Default Extension="xml" ContentType="application/xml"/>
  <Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>
  <Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/>
</Types>
"""

_ROOT_RELS = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>
</Relationships>
"""

_DOC_RELS = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>
</Relationships>
"""

_STYLES = f"""<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:styles xmlns:w="{_W_NS}">
  <w:docDefaults>
    <w:rPrDefault>
      <w:rPr>
        <w:rFonts w:ascii="Calibri" w:hAnsi="Calibri" w:cs="Calibri"/>
        <w:color w:val="111827"/>
        <w:sz w:val="21"/><w:szCs w:val="21"/>
      </w:rPr>
    </w:rPrDefault>
  </w:docDefaults>
  <w:style w:type="paragraph" w:default="1" w:styleId="Normal">
    <w:name w:val="Normal"/>
  </w:style>
  <w:style w:type="paragraph" w:styleId="Heading1">
    <w:name w:val="heading 1"/><w:basedOn w:val="Normal"/><w:next w:val="Normal"/>
    <w:pPr><w:keepNext/><w:outlineLvl w:val="0"/></w:pPr>
  </w:style>
  <w:style w:type="paragraph" w:styleId="Heading2">
    <w:name w:val="heading 2"/><w:basedOn w:val="Normal"/><w:next w:val="Normal"/>
    <w:pPr><w:keepNext/><w:outlineLvl w:val="1"/></w:pPr>
  </w:style>
  <w:style w:type="paragraph" w:styleId="Heading3">
    <w:name w:val="heading 3"/><w:basedOn w:val="Normal"/><w:next w:val="Normal"/>
    <w:pPr><w:keepNext/><w:outlineLvl w:val="2"/></w:pPr>
  </w:style>
</w:styles>
"""


def convert(md_path: Path, docx_path: Path) -> Path:
    doc_xml = markdown_to_document_xml(md_path.read_text(encoding="utf-8"))
    with zipfile.ZipFile(docx_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("[Content_Types].xml", _CONTENT_TYPES)
        zf.writestr("_rels/.rels", _ROOT_RELS)
        zf.writestr("word/_rels/document.xml.rels", _DOC_RELS)
        zf.writestr("word/styles.xml", _STYLES)
        zf.writestr("word/document.xml", doc_xml)
    return docx_path


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if not args:
        print("Uso: python3 scripts/md_para_docx.py <entrada.md> [saida.docx]", file=sys.stderr)
        return 1
    src = Path(args[0])
    dst = Path(args[1]) if len(args) > 1 else src.with_suffix(".docx")
    convert(src, dst)
    print(f"Gerado: {dst}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
