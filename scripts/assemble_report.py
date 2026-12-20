# -*- coding: utf-8 -*-
"""장별 Markdown 을 모아 report/report.docx 를 만든다.

    python -X utf8 scripts/assemble_report.py [--allow-partial]

보고서를 쓰는 모델은 영문 Markdown 만 쓴다. 서식, 그림 삽입, 표, 쪽수·글자 크기 검사는
전부 여기와 skill/network-analysis-report/docx_kit.py 가 맡는다. 모델이 python-docx 를
직접 부르지 않으므로 그림이 여백 밖으로 나가거나 글자가 작아지는 일이 생기지 않는다.

그림은 outline.json 이 정한 대로 들어간다. 모델이 그림을 언급했는지와 무관하다.
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "skill" / "network-analysis-report"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import chapter_prompt  # noqa: E402
import docx_kit as kit  # noqa: E402

CHAPTERS = ROOT / "report" / "chapters"
TITLE = "Neurotoxic Mixture Candidates among INCB-Controlled Substances"
SUBTITLE = ("Linking ChEMBL, CTD, AOP-Wiki, PubChem, ClinPGx, ClinicalTrials.gov, "
            "Reactome and WikiPathways through AOP 10")

PROMPT_MARKERS = ("# 지금 쓸 장:", "## 이 장의 근거 (JSON)", "너는 이 보고서의 **한 장만**")


def looks_like_prompt(text: str) -> list:
    return [m for m in PROMPT_MARKERS if m in text]


def chapter_file(chapter: dict) -> Path:
    return CHAPTERS / ("ch%d-%s.md" % (chapter["id"], chapter["slug"]))


def written(chapter: dict) -> bool:
    p = chapter_file(chapter)
    if not p.exists():
        return False
    body = p.read_text(encoding="utf-8").strip()
    return len(body) >= 200 and not looks_like_prompt(body)


def _figure_number(line: str):
    m = re.match(r"#{2,4}\s*Figure\s+(\d+)", line.strip(), re.I)
    return int(m.group(1)) if m else None


def render(doc, chapter: dict, text: str):
    """한 장의 Markdown 을 문서에 붙인다. 그림은 outline 이 정한 자리에 넣는다."""
    figures = {f["number"]: f["key"] for f in (chapter.get("figures") or [])}
    placed = set()
    lines = text.splitlines()
    i = 0
    table_block: list = []
    pending_caption = None
    bullets: list = []

    def flush_bullets():
        nonlocal bullets
        if bullets:
            kit.bullets(doc, bullets)
            bullets = []

    def flush_table():
        nonlocal table_block, pending_caption
        if table_block:
            rows = []
            for line in table_block:
                cells = [c.strip() for c in line.strip().strip("|").split("|")]
                if all(re.fullmatch(r":?-{2,}:?", c or "-") for c in cells):
                    continue
                rows.append(cells)
            if rows:
                kit.table(doc, rows[0], rows[1:], pending_caption or "", "experiment/results/")
            table_block = []
            pending_caption = None

    while i < len(lines):
        raw = lines[i]
        line = raw.rstrip()
        stripped = line.strip()
        i += 1

        if stripped.startswith("|"):
            flush_bullets()
            table_block.append(stripped)
            continue
        caption_match = re.match(r"^Table caption:\s*(.*)$", stripped, re.I)
        if caption_match:
            flush_table()
            pending_caption = caption_match.group(1).strip()
            continue
        flush_table()
        if stripped and pending_caption is not None:
            pending_caption = None

        if not stripped:
            flush_bullets()
            continue
        if stripped.startswith("!["):
            continue  # 모델이 넣은 이미지 줄은 무시한다. 그림은 아래에서 넣는다.
        if re.match(r"^Source:\s", stripped, re.I):
            continue  # 출처는 표 캡션에 도구가 붙인다.

        if stripped.startswith("#"):
            flush_bullets()
            level = len(stripped) - len(stripped.lstrip("#"))
            heading_text = stripped.lstrip("#").strip()
            num = _figure_number(stripped)
            if num is not None and num in figures and num not in placed:
                kit.figure(doc, figures[num])
                placed.add(num)
                continue
            kit.heading(doc, heading_text, min(max(level, 1), 3))
            continue

        if re.match(r"^[-*]\s+", stripped):
            bullets.append(re.sub(r"^[-*]\s+", "", stripped))
            continue
        if re.match(r"^\d+[.)]\s+", stripped):
            bullets.append(stripped)
            continue

        flush_bullets()
        kit.para(doc, stripped)

    flush_bullets()
    flush_table()

    for number, key in figures.items():  # 모델이 소제목을 빠뜨렸어도 그림은 들어간다
        if number not in placed:
            kit.figure(doc, key)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--allow-partial", action="store_true",
                    help="아직 쓰지 않은 장이 있어도 지금까지 쓴 장으로 조립한다")
    args = ap.parse_args()

    outline = chapter_prompt.load_outline()
    missing = [c for c in outline["chapters"] if not written(c)]
    if missing and not args.allow_partial:
        print("STOP: 아직 쓰지 않은 장이 있다: "
              + ", ".join("%d장(%s)" % (c["id"], c["slug"]) for c in missing))
        print("      python -X utf8 scripts/report.py 를 실행해 다음 장을 받는다.")
        return 2

    doc = kit.new_document(TITLE, SUBTITLE)
    for chapter in outline["chapters"]:
        if written(chapter):
            render(doc, chapter, chapter_file(chapter).read_text(encoding="utf-8"))
        else:
            kit.heading(doc, chapter["heading"])
            kit.para(doc, "[not written yet]")
            for f in chapter.get("figures") or []:
                kit.figure(doc, f["key"])
    ok = kit.save_and_check(doc)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
