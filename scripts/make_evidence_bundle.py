# -*- coding: utf-8 -*-
"""장별 프롬프트에 실을 근거 묶음을 저장소 파일에서 만든다.

    python -X utf8 scripts/make_evidence_bundle.py

보고서를 쓰는 모델은 큰 CSV 를 직접 뒤지지 않는다. 이 스크립트가 장마다 필요한 수치만
`skill/network-analysis-report/references/evidence-bundle.json` 으로 모아 두고,
`scripts/chapter_prompt.py` 가 그 중 그 장의 몫만 잘라 프롬프트에 넣는다.

수치는 두 곳에서 온다.
- `experiment/results/` 와 `data/` 의 CSV: 여기서 직접 센다.
- `skill/network-analysis-report/SKILL.md` 3절: 수집 단계에서 확정한 핵심 수치 표.
"""
from __future__ import annotations

import csv
import json
import re
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skill" / "network-analysis-report" / "SKILL.md"
OUT = ROOT / "skill" / "network-analysis-report" / "references" / "evidence-bundle.json"


def read_csv(rel: str) -> list[dict]:
    with open(ROOT / rel, encoding="utf-8-sig", newline="") as fh:
        return list(csv.DictReader(fh))


def text(rel: str) -> str:
    p = ROOT / rel
    return p.read_text(encoding="utf-8") if p.exists() else ""


def num(v):
    try:
        return float(str(v).replace(",", ""))
    except (TypeError, ValueError):
        return float("-inf")


def skill_sections() -> dict:
    """SKILL.md 3절의 '## 소제목' 블록을 {소제목: 본문} 으로 읽는다."""
    md = text("skill/network-analysis-report/SKILL.md")
    body = md.split("# 3. 핵심 수치", 1)[-1].split("\n# 4.", 1)[0]
    out, title, buf = {}, None, []
    for line in body.splitlines():
        if line.startswith("## "):
            if title:
                out[title] = "\n".join(buf).strip()
            title, buf = line[3:].strip(), []
        elif title:
            buf.append(line)
    if title:
        out[title] = "\n".join(buf).strip()
    return out


def figure_captions() -> dict:
    caps = {}
    for line in text("experiment/results/figures/figures.md").splitlines():
        m = re.match(r"\|\s*`([^`]+\.png)`\s*\|\s*(.+?)\s*\|", line)
        if m:
            caps[m.group(1)] = m.group(2)
    return caps


def references() -> list[str]:
    lines = text("skill/network-analysis-report/references.md").splitlines()
    out = []
    current = None
    citation = []
    for line in lines:
        if line.startswith("## R"):
            if current is not None:
                out.append(f"{current}: {' '.join(citation).strip()}")
            current = line[3:].strip()
            citation = []
        elif current is not None:
            if line.startswith("**Supports:**"):
                out.append(f"{current}: {' '.join(citation).strip()}")
                current = None
                citation = []
            elif line.strip() and not line.startswith(("**Use in report:**", ">", "---")):
                citation.append(line.strip().replace("*", ""))
    if current is not None:
        out.append(f"{current}: {' '.join(citation).strip()}")
    return out


def build() -> dict:
    members = read_csv("experiment/results/mie667_membership.csv")
    active = [r for r in members if r["call"] == "included"]
    excluded = [r for r in members if r["call"] != "included"]
    cross = read_csv("experiment/results/aop10_stressor_incb_cross_pairs.csv")
    shared = [r for r in cross if int(r["n_shared_active_mie_uniprot"]) > 0]
    pairs = sorted(read_csv("experiment/results/pair_shared_nodes.csv"),
                   key=lambda r: -num(r.get("shared_active")))
    top_value = num(pairs[0]["shared_active"]) if pairs else None
    tied = [p for p in pairs if num(p["shared_active"]) == top_value]
    rest = [p for p in pairs if num(p["shared_active"]) != top_value]
    classes = read_csv("data/substance_classes.csv")
    sections = skill_sections()

    def pair_row(r):
        return {"a": r["chem_a"], "b": r["chem_b"], "shared_active": int(r["shared_active"]),
                "shared_uniprot": int(r["shared_uniprot"]), "shared_symbol": int(r["shared_symbol"]),
                "shared_any_record": int(r["shared_any_record"])}

    return {
        "what_this_is": "보고서 장별 프롬프트에 넣는 근거. 여기 없는 수치는 보고서에 쓰지 않는다.",
        "databases": sections.get("데이터베이스 8종", ""),
        "substances": sections.get("대상 물질", ""),
        "pathway": sections.get("선택한 경로", ""),
        "activity_rule": sections.get("활성 판정", ""),
        "pathway_layer": sections.get("Pathway layer", ""),
        "disease_layer": sections.get("Disease layer", ""),
        "bonus": sections.get("가산점", ""),
        "cross_pairs_summary": sections.get("교차쌍 — 최종 결과", ""),
        "same_pairs_summary": sections.get("INCB 물질끼리의 쌍 (같은 방향)", ""),
        "membership": {
            "n_with_chembl_records": len(members),
            "n_active": len(active),
            "n_excluded": len(excluded),
            "active_names": [r["substance_name"] for r in active],
            "excluded_names": [r["substance_name"] for r in excluded],
            "source": "experiment/results/mie667_membership.csv",
        },
        "cross_pairs": {
            "n_pairs": len(cross),
            "n_with_shared_active_target": len(shared),
            "rows": [{"stressor": r["stressor_name"], "incb": r["incb_name"],
                      "shared_uniprot": r["shared_active_mie_uniprot"]} for r in shared],
            "source": "experiment/results/aop10_stressor_incb_cross_pairs.csv",
        },
        "same_group_pairs": {
            "n_pairs": len(pairs),
            "top_value": top_value,
            "n_tied_at_top": len(tied),
            "top_rows": [pair_row(r) for r in tied],
            "runner_up": pair_row(rest[0]) if rest else None,
            "top15": [pair_row(r) for r in pairs[:15]],
            "note": "최상위가 동점이면 동점 쌍을 모두 쓴다. 표도 같은 정렬로 만든다.",
            "source": "experiment/results/pair_shared_nodes.csv",
        },
        "stressors": {
            "rows": read_csv("experiment/results/stressor_summary.csv"),
            "source": "experiment/results/stressor_summary.csv",
        },
        "substance_classes": {
            "rows": ["%s (%s) — %s; %s" % (r["name"], r["role"], r["pharmacological_class"],
                                           r["chemical_class"]) for r in classes],
            "mechanism_notes": {r["name"]: r["mechanism_note"] for r in classes
                                if r["role"] == "AOP 10 stressor" or "GABA" in r["mechanism_note"]},
            "rule": "약리 분류는 이 표에서만 쓴다. 코카인은 오피오이드가 아니라 자극제·국소마취제다.",
            "source": "data/substance_classes.csv",
        },
        "metabolism_summary": text("experiment/results/metabolism_summary.md"),
        "metabolism_overlap": {
            "rows": read_csv("experiment/results/metabolism_overlap.csv"),
            "source": "experiment/results/metabolism_overlap.csv",
        },
        "pathway_overlap_summary": text("experiment/results/overlap_summary.md"),
        "disease_overlap_summary": text("experiment/results/disease_overlap_summary.md"),
        "cross_pair_gene_overlap_summary": text("experiment/results/cross_pair_gene_overlap_summary.md"),
        "bonus_summary": text("experiment/results/bonus_summary.md"),
        "network_summary": text("experiment/results/network_summary.md"),
        "caveats": text("experiment/results/caveats.md"),
        "attempt_log": text("experiment/attempt_log.md"),
        "references": references(),
        "figure_captions": figure_captions(),
        "data_sources_md": text("data/SOURCES.md")[:12000],
    }


def main() -> int:
    OUT.parent.mkdir(parents=True, exist_ok=True)
    bundle = build()
    OUT.write_text(json.dumps(bundle, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"wrote {OUT.relative_to(ROOT)} ({OUT.stat().st_size:,} bytes, {len(bundle)} keys)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
