"""보고서 DOCX 조립 도구 (scripts/assemble_report.py 가 import 해서 쓴다).

이 파일은 서식·그림 삽입·표·검사만 맡는다. 보고서 문장은 report/chapters/ 의 장 파일에 둔다.
보고서를 쓰는 모델은 이 파일을 고치지 말고 함수만 호출한다.

    import sys
    from pathlib import Path
    ROOT = Path(__file__).resolve().parents[1]
    sys.path.insert(0, str(ROOT / "skill" / "network-analysis-report"))
    import docx_kit as kit

    doc = kit.new_document("Title", "subtitle line")
    kit.heading(doc, "1. Introduction")
    kit.para(doc, f"... {kit.read_csv('experiment/results/mie667_membership.csv').__len__()} ...")
    kit.figure(doc, "fig1")
    kit.table(doc, ["DB", "Records"], [["ChEMBL", "30,924"]], caption="...", source="data/SOURCES.md")
    kit.save_and_check(doc)
"""
from __future__ import annotations

import csv
from difflib import SequenceMatcher
from itertools import zip_longest
import json
import re
import struct
import subprocess
import sys
import zipfile
from pathlib import Path

try:
    from docx import Document
    from docx.enum.section import WD_ORIENT
    from docx.enum.table import WD_TABLE_ALIGNMENT
    from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    from docx.shared import Mm, Pt, RGBColor
except ImportError:  # 설치를 시도하고 그래도 안 되면 멈춘다 (.md 로 대신 저장 금지)
    subprocess.call([sys.executable, "-m", "pip", "install", "-q", "python-docx"])
    try:
        from docx import Document
        from docx.enum.section import WD_ORIENT
        from docx.enum.table import WD_TABLE_ALIGNMENT
        from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
        from docx.oxml import OxmlElement
        from docx.oxml.ns import qn
        from docx.shared import Mm, Pt, RGBColor
    except ImportError:
        sys.exit("STOP: python-docx 를 쓸 수도 설치할 수도 없다. .md 로 대신 저장하지 않는다.")

ROOT = Path(__file__).resolve().parents[2]
FIG_DIR = ROOT / "experiment" / "results" / "figures"
OUT = ROOT / "report" / "report.docx"

FIGURES = {
    "fig1": "fig1_db_connection_map.png",
    "fig2": "fig2_aop10_pathway.png",
    "fig3": "fig3_cross_group_pairs.png",
    "fig4": "fig4_stressor_evidence_coverage.png",
    "fig5": "fig5_shared_nodes_incb.png",
    "fig6": "fig6_bonus_analyses.png",
    "fig7": "fig7_final_pair_axes.png",
    "fig8": "fig8_disease_pathway_coverage.png",
}

BODY_PT = 11      # 본문·표·캡션 모두 11pt (과제 요건). 제목·소제목만 더 크다
TABLE_PT = 11
CAPTION_PT = 11
MIN_PT = 11
FONT = "Calibri"
MAX_FIG_W_MM = 160.0
MAX_FIG_H_MM = 105.0

# 보고서에 나오면 안 되는 말 (작성 과정·지침을 가리키는 말)
BANNED = ["SKILL.md", "skill", "Skill", "prompt", "Solar", "docx_kit", "build_report",
          "this guideline", "instruction", "as instructed"]
# 보고서에 반드시 나와야 하는 핵심 결론
REQUIRED = ["Fipronil", "antagonis", "154", "22", "AOP 10", "MIE 667",
            "ChEMBL", "CTD", "AOP-Wiki", "PubChem", "ClinPGx", "ClinicalTrials.gov",
            "References", "Limitations"]

_state = {"fig": 0, "tab": 0, "figs_used": []}


# ------------------------------------------------------------------ 자료 읽기
def path(rel: str) -> Path:
    """저장소 루트 기준 상대경로를 절대경로로."""
    return ROOT / rel


def read_csv(rel: str) -> list[dict]:
    """experiment/results 등의 CSV 를 dict 목록으로 읽는다 (BOM 처리)."""
    with open(path(rel), encoding="utf-8-sig", newline="") as fh:
        return list(csv.DictReader(fh))


def fig_captions() -> dict:
    """figures.md 표에서 파일명 → 캡션을 읽는다."""
    caps = {}
    md = path("experiment/results/figures/figures.md").read_text(encoding="utf-8")
    for line in md.splitlines():
        m = re.match(r"\|\s*`([^`]+\.png)`\s*\|\s*(.+?)\s*\|", line)
        if m:
            caps[m.group(1)] = m.group(2)
    return caps


def _num(v):
    try:
        return float(str(v).replace(",", ""))
    except (TypeError, ValueError):
        return float("-inf")


def sort_rows(rows: list[dict], key: str, descending: bool = True) -> list[dict]:
    """숫자 열로 정렬한다. CSV 값은 문자열이라 그냥 정렬하면 '9' 가 '29' 보다 커진다."""
    return sorted(rows, key=lambda r: _num(r.get(key)), reverse=descending)


def rank_facts(rows: list[dict], key: str) -> dict:
    """순위 문장을 숫자로 쓰기 위한 값. 본문에 '동점', '최상위' 를 쓸 때 이 값만 쓴다.

        f = kit.rank_facts(kit.read_csv("experiment/results/pair_shared_nodes.csv"), "shared_active")
        f["top_value"] 29, f["n_tied_at_top"] 2,
        top rows Diazepam-Flunitrazepam and Diazepam-Zolpidem (29 tie),
        f["runner_up_value"] 23
    """
    srt = sort_rows(rows, key)
    top = _num(srt[0].get(key)) if srt else float("-inf")
    tied = [r for r in srt if _num(r.get(key)) == top]
    rest = [r for r in srt if _num(r.get(key)) != top]
    runner = _num(rest[0].get(key)) if rest else None
    return {"sorted": srt, "top_value": top, "top_rows": tied, "n_tied_at_top": len(tied),
            "runner_up_value": runner,
            "runner_up_rows": [r for r in rest if _num(r.get(key)) == runner] if rest else []}


def top_shared_pairs(n: int = 15, key: str = "shared_active") -> tuple[list[dict], dict]:
    """4.4절용: INCB 물질 쌍을 공유 노드 수로 정렬한 상위 n개와 순위 사실."""
    rows = read_csv("experiment/results/pair_shared_nodes.csv")
    facts = rank_facts(rows, key)
    return facts["sorted"][:n], facts


def substance_classes() -> dict:
    """data/substance_classes.csv 를 {이름(대문자): 행} 으로 읽는다. 분류는 여기서만 가져온다."""
    return {r["name"].upper(): r for r in read_csv("data/substance_classes.csv")}


def class_of(name: str, field: str = "pharmacological_class") -> str:
    """물질의 약리 분류를 분류표에서 읽는다. 기억으로 분류를 쓰지 않는다 (코카인은 오피오이드가 아니다)."""
    row = substance_classes().get(name.upper())
    if row is None:
        sys.exit(f"STOP: '{name}' 의 분류가 data/substance_classes.csv 에 없다. "
                 f"data/substance_classes_curated.csv 에 추가하고 "
                 f"python -X utf8 data/build_substance_classes.py 를 실행한다.")
    return row[field]


def fmt(n) -> str:
    """정수는 천 단위 쉼표."""
    try:
        return f"{int(n):,}"
    except (TypeError, ValueError):
        return str(n)


# ------------------------------------------------------------------ 서식
def _set_run_font(run, size, bold=None, italic=None):
    run.font.name = FONT
    run._element.get_or_add_rPr().get_or_add_rFonts().set(qn("w:eastAsia"), FONT)
    run.font.size = Pt(size)
    if bold is not None:
        run.bold = bold
    if italic is not None:
        run.italic = italic


def _spacing(p, before=2, after=4):
    pf = p.paragraph_format
    pf.line_spacing = 1.0          # 0 을 넣지 않는다 (w:line="0" 은 쪽수를 폭증시킨다)
    pf.space_before = Pt(before)
    pf.space_after = Pt(after)


def new_document(title: str, subtitle: str = "") -> "Document":
    _state.update(fig=0, tab=0, figs_used=[])
    doc = Document()
    sec = doc.sections[0]
    sec.orientation = WD_ORIENT.PORTRAIT
    sec.page_width, sec.page_height = Mm(210), Mm(297)
    for side in ("left_margin", "right_margin", "top_margin", "bottom_margin"):
        setattr(sec, side, Mm(25.4))
    normal = doc.styles["Normal"]
    normal.font.name = FONT
    normal.font.size = Pt(BODY_PT)
    normal.element.get_or_add_rPr().get_or_add_rFonts().set(qn("w:eastAsia"), FONT)
    normal.paragraph_format.line_spacing = 1.0
    normal.paragraph_format.space_before = Pt(2)
    normal.paragraph_format.space_after = Pt(4)
    for lvl, size in ((1, 14), (2, 12), (3, 11)):
        st = doc.styles[f"Heading {lvl}"]
        st.font.name = FONT
        st.font.size = Pt(size)
        st.font.color.rgb = RGBColor(0x1F, 0x3A, 0x5F)
        st.paragraph_format.space_before = Pt(10 if lvl == 1 else 6)
        st.paragraph_format.space_after = Pt(3)
        st.paragraph_format.line_spacing = 1.0
        st.paragraph_format.keep_with_next = True

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    _set_run_font(p.add_run(title), 16, bold=True)
    _spacing(p, 0, 2)
    if subtitle:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        _set_run_font(p.add_run(subtitle), BODY_PT, italic=True)
        _spacing(p, 0, 8)
    return doc


def heading(doc, text: str, level: int = 1):
    h = doc.add_heading(text, level=level)
    for r in h.runs:
        r.font.name = FONT
    return h


def _add_inline(p, text: str, size: float):
    """**굵게** 만 해석한다. 나머지는 그대로 쓴다."""
    for i, chunk in enumerate(re.split(r"\*\*(.+?)\*\*", text)):
        if chunk:
            _set_run_font(p.add_run(chunk), size, bold=(i % 2 == 1))


def para(doc, text: str, size: float = BODY_PT, align_justify: bool = True):
    p = doc.add_paragraph()
    _add_inline(p, text, size)
    _spacing(p)
    if align_justify:
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    return p


def bullets(doc, items: list[str], size: float = BODY_PT):
    for it in items:
        p = doc.add_paragraph(style="List Bullet")
        _add_inline(p, it, size)
        _spacing(p, 0, 2)


def _caption(doc, label: str, text: str, source: str | None = None):
    p = doc.add_paragraph()
    _set_run_font(p.add_run(label + " "), CAPTION_PT, bold=True, italic=True)
    _set_run_font(p.add_run(text), CAPTION_PT, italic=True)
    if source:
        _set_run_font(p.add_run(f" Source: {source}."), CAPTION_PT, italic=True)
    _spacing(p, 2, 8)
    return p


def _png_size(fp: Path):
    with open(fp, "rb") as fh:
        head = fh.read(24)
    if head[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError(f"PNG 아님: {fp}")
    return struct.unpack(">II", head[16:24])


def figure(doc, key: str, caption: str | None = None, interpretation: str | None = None):
    """fig1~fig8 을 실제 PNG 바이트로 삽입한다. 캡션 기본값은 figures.md 의 문장.

    PNG 를 열어 보지 않는다. 경로만 넘긴다. 파일이 없거나 0 바이트면 멈춘다.
    """
    name = FIGURES[key]
    fp = FIG_DIR / name
    if not fp.exists() or fp.stat().st_size == 0:
        sys.exit(f"STOP: 그림 파일을 읽을 수 없다: {fp}. 캡션만 남기고 넘어가지 않는다.")
    w, h = _png_size(fp)
    width_mm = MAX_FIG_W_MM
    if width_mm * h / w > MAX_FIG_H_MM:
        width_mm = MAX_FIG_H_MM * w / h
    _state["fig"] += 1
    _state["figs_used"].append(key)
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.keep_with_next = True
    _spacing(p, 6, 0)
    p.add_run().add_picture(str(fp), width=Mm(width_mm))
    cap = caption or fig_captions().get(name, "")
    _caption(doc, f"Figure {_state['fig']}.", cap)
    if interpretation:
        para(doc, interpretation)
    return _state["fig"]


def _shade(cell, hex_fill="D9E2F3"):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), hex_fill)
    tcPr.append(shd)


def table(doc, header: list[str], rows: list[list], caption: str, source: str,
          col_widths_mm: list[float] | None = None, right_align_numbers: bool = True):
    """번호가 붙은 표. 캡션은 표 위, 출처는 캡션 끝에 붙는다. 표를 그림으로 만들지 않는다."""
    table_number = _state["tab"] + 1
    if not isinstance(caption, str) or not caption.strip():
        sys.exit(f"STOP: Table {table_number} caption is empty; pass a one-line description.")
    _state["tab"] += 1
    cap = _caption(doc, f"Table {_state['tab']}.", caption, source)
    cap.paragraph_format.keep_with_next = True
    t = doc.add_table(rows=1, cols=len(header))
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, h in enumerate(header):
        c = t.rows[0].cells[i]
        c.text = ""
        _set_run_font(c.paragraphs[0].add_run(str(h)), TABLE_PT, bold=True)
        _shade(c)
    for row in rows:
        cells = t.add_row().cells
        for i, v in enumerate(row):
            s = "" if v is None else str(v)
            cells[i].text = ""
            pp = cells[i].paragraphs[0]
            _add_inline(pp, s, TABLE_PT)
            if right_align_numbers and re.fullmatch(r"[-+]?[\d,]+(\.\d+)?%?( / [\d,]+)?", s):
                pp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    for r in t.rows:
        for c in r.cells:
            for pp in c.paragraphs:
                pp.paragraph_format.line_spacing = 1.0
                pp.paragraph_format.space_before = Pt(0)
                pp.paragraph_format.space_after = Pt(0)
    if col_widths_mm:
        for r in t.rows:
            for i, wmm in enumerate(col_widths_mm):
                r.cells[i].width = Mm(wmm)
    sp = doc.add_paragraph()
    _spacing(sp, 0, 2)
    return _state["tab"]


def table_from_csv(doc, rel: str, columns: list[str], caption: str,
                   headers: list[str] | None = None, where=None, limit: int | None = None,
                   col_widths_mm: list[float] | None = None, sort_by: str | None = None,
                   descending: bool = True):
    """CSV 열을 그대로 표로 옮긴다. where 는 행(dict)을 받아 bool 을 돌려주는 함수.

    sort_by 를 주면 그 열로 **숫자 정렬**한다(문자열 정렬은 29 보다 9 를 위에 올린다).
    표 행을 손으로 타이핑하지 않는다. 자르려면 limit 을 쓰되, 같은 값이 잘리면 아래에서 경고한다.
    """
    table_number = _state["tab"] + 1
    if not isinstance(caption, str) or not caption.strip():
        sys.exit(f"STOP: Table {table_number} caption is empty; pass a one-line description.")
    data = read_csv(rel)
    if where:
        data = [r for r in data if where(r)]
    if sort_by:
        data = sort_rows(data, sort_by, descending)
    if limit and len(data) > limit and sort_by:
        edge = _num(data[limit - 1].get(sort_by))
        tied = [r for r in data[limit:] if _num(r.get(sort_by)) == edge]
        if tied:
            print(f"[WARN] {rel}: {sort_by}={edge} 인 행 {len(tied)}개가 limit={limit} 에서 잘렸다. "
                  f"limit 을 {limit + len(tied)} 로 올리거나 본문에서 동점을 설명한다.")
    if limit:
        data = data[:limit]
    rows = [[r.get(c, "") for c in columns] for r in data]
    return table(doc, headers or columns, rows, caption, f"`{rel}`".replace("`", ""), col_widths_mm)


def table_mie667_membership(doc, caption: str =
                            "Active MIE 667 substances and the species recorded for their active accessions."):
    """Add Table 2 with species labels sourced from existing active evidence rows."""
    members = read_csv("experiment/results/mie667_membership.csv")
    evidence = read_csv("experiment/results/evidence_table.csv")

    species_by_compound_accession: dict[tuple[str, str], set[str]] = {}
    for row in evidence:
        if row.get("activity_call") != "active" or row.get("target_type") != "protein":
            continue
        target_id = row.get("target_id", "")
        species = row.get("species", "").strip()
        if target_id.startswith("UNIPROT:") and species:
            accession = target_id.removeprefix("UNIPROT:")
            species_by_compound_accession.setdefault((row["source_id"], accession), set()).add(species)

    rows = []
    for member in members:
        if member.get("call") != "included":
            continue
        accessions = [value for value in member.get("active_proteins", "").split(";") if value]
        species_labels = sorted({
            species
            for accession in accessions
            for species in species_by_compound_accession.get((member["inchikey"], accession), set())
        })
        rows.append([
            member["substance_name"],
            "; ".join(accessions),
            "; ".join(species_labels) if species_labels else "Not recorded",
        ])

    return table(
        doc,
        ["INCB substance", "Active UniProt accessions", "Species"],
        rows,
        caption,
        "experiment/results/mie667_membership.csv; experiment/results/evidence_table.csv (species)",
    )


def references(doc, refs: list[str]):
    heading(doc, "References", 1)
    for r in refs:
        p = para(doc, r, size=BODY_PT, align_justify=False)
        p.paragraph_format.left_indent = Mm(6)
        p.paragraph_format.first_line_indent = Mm(-6)


# ------------------------------------------------------------------ 저장과 검사
def _doc_text(doc) -> str:
    parts = [p.text for p in doc.paragraphs]
    for t in doc.tables:
        for r in t.rows:
            for c in r.cells:
                parts.append(c.text)
    return "\n".join(parts)


def _page_count(out: Path):
    """LibreOffice 가 있으면 PDF 로 바꿔 쪽수를 센다. 없으면 None."""
    for exe in ("soffice", "libreoffice",
                r"C:\Program Files\LibreOffice\program\soffice.exe"):
        try:
            subprocess.run([exe, "--headless", "--convert-to", "pdf", "--outdir",
                            str(out.parent), str(out)], check=True, capture_output=True,
                           timeout=180)
            pdf = out.with_suffix(".pdf")
            n = len(re.findall(rb"/Type\s*/Page[^s]", pdf.read_bytes()))
            return n
        except Exception:
            continue
    try:  # Windows + MS Word
        import win32com.client  # type: ignore
        word = win32com.client.Dispatch("Word.Application")
        d = word.Documents.Open(str(out.resolve()))
        n = d.ComputeStatistics(2)
        d.Close(False)
        word.Quit()
        return int(n)
    except Exception:
        return None


def _text_width_emu(doc) -> int:
    sec = doc.sections[0]
    return int(sec.page_width - sec.left_margin - sec.right_margin)


_WP = "http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing"
_A = "http://schemas.openxmlformats.org/drawingml/2006/main"


def fit_images(doc) -> int:
    """문서의 모든 그림(인라인·떠 있는 그림 모두)을 본문 폭과 높이 상한 안으로 줄인다. 비율 유지.

    add_picture(height=...) 처럼 높이만 정하거나, 새로 그린 넓은 그림을 넣으면 여백 밖으로 나간다.
    이 도구를 import 한 뒤의 모든 doc.save() 가 저장 직전에 자동으로 부른다. 줄인 그림 수를 돌려준다.
    """
    max_w = _text_width_emu(doc)
    max_h = int(Mm(MAX_FIG_H_MM))
    n = 0
    body = doc.element.body
    for box in list(body.iter(f"{{{_WP}}}inline")) + list(body.iter(f"{{{_WP}}}anchor")):
        ext = box.find(f"{{{_WP}}}extent")
        if ext is None:
            continue
        w, h = int(ext.get("cx", 0)), int(ext.get("cy", 0))
        if w <= 0 or h <= 0:
            continue
        scale = min(1.0, max_w / w, max_h / h)
        if box.tag.endswith("anchor"):  # 떠 있는 그림은 본문 안 인라인처럼 왼쪽 여백 기준으로 둔다
            for tag in ("positionH",):
                pos = box.find(f"{{{_WP}}}{tag}")
                if pos is not None:
                    pos.set("relativeFrom", "column")
                    for c in list(pos):
                        pos.remove(c)
                    al = OxmlElement("wp:align")
                    al.text = "center"
                    pos.append(al)
        if scale < 0.999:
            nw, nh = int(w * scale), int(h * scale)
            ext.set("cx", str(nw)); ext.set("cy", str(nh))
            for e in box.iter(f"{{{_A}}}ext"):
                if e.get("cx") is not None:
                    e.set("cx", str(nw)); e.set("cy", str(nh))
            n += 1
    return n


def fix_fonts(doc) -> int:
    """11pt 보다 작게 지정된 글자를 11pt 로 올린다 (본문·표·캡션). 제목처럼 큰 글자는 그대로 둔다."""
    doc.styles["Normal"].font.size = Pt(BODY_PT)
    n = 0
    paras = list(doc.paragraphs)
    for t in doc.tables:
        for r in t.rows:
            for c in r.cells:
                paras.extend(c.paragraphs)
    for p in paras:
        for r in p.runs:
            if r.font.size is not None and r.font.size < Pt(MIN_PT):
                r.font.size = Pt(MIN_PT)
                n += 1
    for st in doc.styles:
        try:
            if st.type == 1 and st.font.size is not None and st.font.size < Pt(MIN_PT):
                st.font.size = Pt(MIN_PT)
        except Exception:
            pass
    return n


def normalize(doc) -> tuple[int, int]:
    """저장 직전 보정: 그림을 본문 폭 안으로, 글자를 11pt 이상으로."""
    return fit_images(doc), fix_fonts(doc)


# 이 도구를 import 하면 어떤 방식으로 저장하든(doc.save) 저장 직전에 normalize 가 먼저 돈다.
import docx.document as _dd  # noqa: E402
if not getattr(_dd.Document.save, "_kit_hooked", False):
    _orig_save = _dd.Document.save

    def _save(self, path_or_stream):
        normalize(self)
        return _orig_save(self, path_or_stream)

    _save._kit_hooked = True
    _dd.Document.save = _save


_CLASS_WORDS = {
    "opioid": "opioid", "opiate": "opioid",
    "benzodiazepine": "benzodiazepine", "thienodiazepine": "benzodiazepine",
    "barbiturate": "barbiturate",
    "stimulant": "stimulant", "amphetamine-type": "stimulant",
    "cannabinoid": "cannabinoid", "hallucinogen": "hallucinogen",
    "antidepressant": "antidepressant", "muscle relaxant": "muscle relaxant",
    "dissociative": "dissociative", "insecticide": "insecticide",
}


# 분류어 뒤에 보통명사가 오면 수식어다 ("opioid receptor", "opioid trials"): 분류로 보지 않는다.
_HEAD_AFTER = r"(?:$|[^a-z]*$|[\s,.;:)]+(?:that|which|and|or|but|in|on|at|by|with|for|from|than|as|to|of|while|whereas|the|a|an|is|are|was|were|do|does|did)\b|[,.;:)])"


def _used_as_class(low: str, word: str) -> bool:
    return bool(re.search(rf"\b{re.escape(word)}s?\b{_HEAD_AFTER}", low))


def _own_class_words(row: dict) -> set:
    blob = f"{row['pharmacological_class']} {row['chemical_class']}".lower()
    return {v for k, v in _CLASS_WORDS.items() if k in blob}


def _classified_as(low: str, name: str, word: str) -> bool:
    """'X is an opioid' 처럼 그 물질을 그 분류로 부르는 꼴일 때만 참.

    같은 문장에 분류어가 있다는 것만으로는 오류가 아니다("벤조디아제핀과 같은 UniProt에 걸린다").
    """
    pat = rf"\b{re.escape(name)}\b[^.;:]{{0,60}}?\b(?:is|are|was|were|be|as)\s+(?:an?\s+|the\s+)?{re.escape(word)}s?\b"
    return bool(re.search(pat, low))


def _wrong_class_sentences(text: str) -> list:
    """물질 이름과 그 물질의 분류가 아닌 분류어가 같은 문장에 있고, 맞는 분류어는 없는 경우를 찾는다.

    코카인을 오피오이드로 적는 식의 오류를 잡는다. 분류는 data/substance_classes.csv 가 정한다.
    """
    try:
        rows = substance_classes()
    except Exception:
        return []
    bad = []
    for sent in re.split(r"(?<=[.;:])\s+|\n", text):
        low = sent.lower()
        present = {v for k, v in _CLASS_WORDS.items() if _used_as_class(low, k)}
        if not present:
            continue
        for name, row in rows.items():
            if not re.search(rf"\b{re.escape(name.lower())}\b", low):
                continue
            own = _own_class_words(row)
            wrong = {w for w in present - own if _classified_as(low, name.lower(), w)}
            if wrong and not (own & present):
                bad.append(f"{name.title()} ({row['pharmacological_class']}) <-> "
                           f"{'/'.join(sorted(wrong))}: {sent.strip()[:120]}")
    return bad[:8]


def _substance_spelling_issues(text: str) -> list:
    """Flag body tokens that look like misspellings of curated substance names."""
    try:
        names = list(substance_classes())
    except Exception:
        return []
    normalized = {re.sub(r"[^a-z0-9]", "", n.casefold()): n for n in names}
    issues = []
    # Compare equal-length token windows, which catches e.g. DIHYDROCODINE while
    # avoiding unrelated sentence words and requiring the canonical spelling.
    words = re.findall(r"[A-Za-z0-9]+", text)
    for name in names:
        parts = re.findall(r"[A-Za-z0-9]+", name)
        width = len(parts)
        for i in range(max(0, len(words) - width + 1)):
            candidate = " ".join(words[i:i + width])
            norm = re.sub(r"[^a-z0-9]", "", candidate.casefold())
            if norm == re.sub(r"[^a-z0-9]", "", name.casefold()):
                continue
            ratio = SequenceMatcher(None, norm, re.sub(r"[^a-z0-9]", "", name.casefold())).ratio()
            if ratio >= 0.88 and len(norm) >= 8:
                issues.append(f"{candidate} (expected {name})")
    return sorted(set(issues))[:12]


def _figure_caption_repeats(doc) -> list:
    """Return failures when the sentence after a figure caption repeats its content."""
    paras = [p.text.strip() for p in doc.paragraphs]
    warnings = []
    for i, caption in enumerate(paras[:-1]):
        if not re.match(r"Figure \d+\.", caption):
            continue
        body = paras[i + 1]
        if not body:
            continue
        cap_words = set(re.findall(r"[a-z0-9]+", caption.casefold()))
        body_words = set(re.findall(r"[a-z0-9]+", body.casefold()))
        overlap = len(cap_words & body_words) / max(1, len(body_words))
        similarity = SequenceMatcher(None, caption.casefold(), body.casefold()).ratio()
        cap_numbers = set(re.findall(r"\b\d+(?:\.\d+)?\b", caption))
        body_numbers = set(re.findall(r"\b\d+(?:\.\d+)?\b", body))
        repeats_caption_value = bool(cap_numbers & body_numbers)
        if overlap >= 0.65 or similarity >= 0.62 or (repeats_caption_value and overlap >= 0.35):
            warnings.append(f"Figure caption/body repeats wording: {caption[:70]}")
    return warnings


def _numbering_issues(doc) -> tuple[list[str], list[str]]:
    """Check exact caption sequences and ensure prose references point to real captions."""
    captions = {"Figure": [], "Table": []}
    refs = []
    chapter = "document start"
    for paragraph in doc.paragraphs:
        value = paragraph.text.strip()
        if paragraph.style.name.startswith("Heading"):
            chapter = value or chapter
        caption_match = re.match(r"^(Figure|Table) (\d+)\.", value)
        if caption_match:
            captions[caption_match.group(1)].append(int(caption_match.group(2)))
            continue
        for match in re.finditer(r"\b(Figure|Table)\s+(\d+)\b", value):
            refs.append((chapter, match.group(1), int(match.group(2))))

    issues = []
    for label, expected in (("Figure", 8), ("Table", 6)):
        actual = captions[label]
        if actual != list(range(1, expected + 1)):
            issues.append(f"{label} captions are {actual}; expected 1..{expected}")
    if len(doc.tables) != 6:
        issues.append(f"Table count is {len(doc.tables)}; expected 6")

    ref_issues = []
    for chapter, label, number in refs:
        upper = 8 if label == "Figure" else 6
        if number < 1 or number > upper:
            ref_issues.append(f"{chapter}: {label} {number} is outside 1..{upper}")
    return issues, ref_issues


def _chapter_heading_issues(doc) -> list[str]:
    """Require the full configured H1/H2 sequence, including chapter titles, verbatim."""
    outline = json.loads(path("skill/network-analysis-report/references/outline.json").read_text(
        encoding="utf-8"))
    expected = [title for chapter in outline["chapters"]
                for title in chapter.get("document_headings", [chapter["heading"]])]
    actual = [p.text.strip() for p in doc.paragraphs
              if p.style.name in ("Heading 1", "Heading 2")]
    if actual == expected:
        return []
    differences = [f"heading {index}: expected={wanted!r}; found={got!r}"
                   for index, (wanted, got) in enumerate(
                       zip_longest(expected, actual, fillvalue="<missing>"), start=1)
                   if wanted != got]
    return ["outline H1/H2 heading sequence mismatch", *differences,
            f"expected titles: {expected}", f"document titles: {actual}"]


def _table_inventory_issues(doc) -> list[str]:
    """Check each numbered table's header against outline.table_inventory."""
    outline = json.loads(path("skill/network-analysis-report/references/outline.json").read_text(
        encoding="utf-8"))
    specs = outline["table_inventory"]["tables"]
    issues = []
    if len(doc.tables) != len(specs):
        issues.append(f"table inventory expects {len(specs)} tables; document has {len(doc.tables)}")
    for number, spec in enumerate(specs, start=1):
        if number > len(doc.tables):
            issues.append(f"Table {number} is missing; expected columns: {spec['columns']}")
            continue
        expected = [column.strip() for column in spec["columns"].split("|")]
        actual = [cell.text.strip() for cell in doc.tables[number - 1].rows[0].cells]
        if actual != expected:
            issues.append(f"Table {number} headers mismatch: expected {expected}; found {actual}")
    return issues


def _missing_top_pairs(text: str) -> list:
    """공유 노드 수가 최상위로 같은 쌍이 모두 문서에 있는지 본다.

    동점 쌍 중 하나가 표에서 빠지면 '최상위는 한 쌍' 처럼 본문과 표가 어긋난다.
    """
    try:
        _, facts = top_shared_pairs()
    except Exception:
        return []
    low = text.lower()
    missing = []
    for r in facts["top_rows"]:
        a, b = r.get("chem_a", "").lower(), r.get("chem_b", "").lower()
        if not (a in low and b in low):
            missing.append(f"{r.get('chem_a')}-{r.get('chem_b')} ({facts['top_value']:.0f})")
    return missing


def _check(doc, out: Path, max_pages: int) -> bool:
    ok = True
    with zipfile.ZipFile(out) as z:
        media = [n for n in z.namelist() if n.startswith("word/media/")]
        xml = z.read("word/document.xml").decode("utf-8")
    n_media = len(media)
    good = n_media == len(FIGURES)
    if _state["figs_used"]:
        good &= sorted(set(_state["figs_used"])) == sorted(FIGURES)
    print(f"[{'OK' if good else 'FAIL'}] 삽입된 그림 {n_media}개 (기대 {len(FIGURES)}: {', '.join(FIGURES)})")
    ok &= good

    max_w = _text_width_emu(doc)
    exts = [int(e.get("cx", 0)) for e in doc.element.body.iter(f"{{{_WP}}}extent")]
    wide = [i + 1 for i, cx in enumerate(exts) if cx > max_w + 635]
    print(f"[{'FAIL' if wide else 'OK'}] 그림 폭이 본문 폭({max_w / 36000:.0f}mm) 이내 {wide or ''}")
    ok &= not wide

    texts = [p.text.strip() for p in doc.paragraphs]
    for label in ("Figure", "Table"):
        nums = [int(m.group(1)) for t in texts if (m := re.match(rf"{label} (\d+)\.", t))]
        seq = nums == list(range(1, len(nums) + 1))
        print(f"[{'OK' if seq else 'FAIL'}] {label} 번호가 1부터 차례대로: {nums}")
        ok &= seq

    numbering_issues, reference_issues = _numbering_issues(doc)
    print(f"[{'FAIL' if numbering_issues else 'OK'}] 캡션 번호 범위 및 표 6개"
          + ("\n        - " + "\n        - ".join(numbering_issues) if numbering_issues else ""))
    ok &= not numbering_issues
    print(f"[{'FAIL' if reference_issues else 'OK'}] 본문 Figure/Table 참조가 실제 캡션 범위 안에 있음"
          + ("\n        - " + "\n        - ".join(reference_issues) if reference_issues else ""))
    ok &= not reference_issues

    heading_issues = _chapter_heading_issues(doc)
    print(f"[{'FAIL' if heading_issues else 'OK'}] outline 장 제목 순서"
          + ("\n        - " + "\n        - ".join(heading_issues) if heading_issues else ""))
    ok &= not heading_issues

    table_issues = _table_inventory_issues(doc)
    print(f"[{'FAIL' if table_issues else 'OK'}] 표 inventory별 열 이름과 순서"
          + ("\n        - " + "\n        - ".join(table_issues) if table_issues else ""))
    ok &= not table_issues

    miss_pair = _missing_top_pairs(_doc_text(doc))
    print(f"[{'FAIL' if miss_pair else 'OK'}] 공유 노드 최상위 쌍이 본문·표에 모두 있음"
          + (f" 빠진 쌍: {miss_pair}" if miss_pair else ""))
    ok &= not miss_pair

    bad_class = _wrong_class_sentences(_doc_text(doc))
    print(f"[{'FAIL' if bad_class else 'OK'}] 물질 분류 오류 없음"
          + ("".join(f"\n        - {t}" for t in bad_class) if bad_class else ""))
    ok &= not bad_class

    substance_issues = _substance_spelling_issues(_doc_text(doc))
    print(f"[{'WARN' if substance_issues else 'OK'}] body substance spelling follows data/substance_classes.csv"
          + ("\n        - " + "\n        - ".join(substance_issues) if substance_issues else ""))

    caption_repeats = _figure_caption_repeats(doc)
    print(f"[{'FAIL' if caption_repeats else 'OK'}] figure interpretation does not repeat caption wording"
          + ("\n        - " + "\n        - ".join(caption_repeats) if caption_repeats else ""))
    ok &= not caption_repeats

    small = sorted({sz for sz in re.findall(r'<w:sz w:val="(\d+)"', xml) if int(sz) < MIN_PT * 2})
    print(f"[{'FAIL' if small else 'OK'}] {MIN_PT}pt 보다 작은 글자 없음 {[int(x) / 2 for x in small] or ''}")
    ok &= not small

    bad_line = 'w:line="0"' in xml
    print(f"[{'FAIL' if bad_line else 'OK'}] 줄간격 0 없음")
    ok &= not bad_line

    text = _doc_text(doc)
    hits = [w for w in BANNED if w in text]
    print(f"[{'FAIL' if hits else 'OK'}] 금지어: {hits or '없음'}")
    ok &= not hits

    missing = [w for w in REQUIRED if w not in text]
    print(f"[{'FAIL' if missing else 'OK'}] 필수 단어 누락: {missing or '없음'}")
    ok &= not missing

    hangul = re.findall(r"[가-힣]+", text)
    print(f"[{'FAIL' if hangul else 'OK'}] 한글 없음 (영문 보고서) {hangul[:5] if hangul else ''}")
    ok &= not hangul

    n_fig = len(doc.inline_shapes)
    n_tab = len(doc.tables)
    body_chars = sum(len(p.text) for p in doc.paragraphs)
    print(f"[INFO] 본문 글자 수(표 제외) {body_chars:,}, 표 {n_tab}개, 그림 {n_fig}개")

    pages = _page_count(out)
    if pages is None:
        est = body_chars / 3000 + n_fig * 0.45 + n_tab * 0.3
        print(f"[INFO] 쪽수 측정 도구 없음. 추정 {est:.1f}쪽 (본문 3,000자/쪽 + 그림·표)")
        if est > max_pages - 2:
            print(f"[FAIL] 추정 쪽수가 {max_pages - 2}쪽을 넘는다. 문장을 줄이고 다시 만든다.")
            ok = False
    else:
        print(f"[{'OK' if pages <= max_pages else 'FAIL'}] 쪽수 {pages} (상한 {max_pages})")
        ok &= pages <= max_pages
    return ok


def save_and_check(doc, out: Path = OUT, max_pages: int = 16) -> bool:
    """그림 크기를 본문 폭에 맞춘 뒤 report/report.docx 로 저장하고 점검한다. 실패하면 종료코드 1."""
    out.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(out))  # 저장 직전에 normalize 가 그림 폭·글자 크기를 맞춘다
    print(f"saved: {out}")
    ok = _check(doc, out, max_pages)
    print("RESULT:", "PASS" if ok else "FAIL — 위 FAIL 항목을 고쳐 다시 실행한다")
    if not ok:
        sys.exit(1)
    return ok


def check_file(out: Path = OUT, max_pages: int = 16) -> bool:
    """이미 저장된 DOCX 를 다시 점검한다. 넘치는 그림은 줄여서 같은 파일에 다시 저장한다.

        python -X utf8 skill/network-analysis-report/docx_kit.py report/report.docx
    """
    out = Path(out)
    doc = Document(str(out))
    n_fit, n_font = normalize(doc)
    if n_fit or n_font:
        doc.save(str(out))
        print(f"[INFO] 그림 {n_fit}개를 본문 폭 안으로 줄이고, 글자 {n_font}곳을 {MIN_PT}pt 로 올려 다시 저장했다: {out}")
    ok = _check(doc, out, max_pages)
    print("RESULT:", "PASS" if ok else "FAIL — 위 FAIL 항목을 고쳐 다시 실행한다")
    return ok


if __name__ == "__main__":
    target = Path(sys.argv[1]) if len(sys.argv) > 1 else OUT
    sys.exit(0 if check_file(target) else 1)
