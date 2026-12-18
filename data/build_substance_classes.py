"""물질의 약리 분류표를 만든다: data/substance_classes_curated.csv + chemicals_master.csv -> data/substance_classes.csv

분류(오피오이드/벤조디아제핀/자극제 등)는 어느 DB 추출 파일에도 들어 있지 않다. 그래서 보고서를 쓰는
모델이 분류를 기억으로 붙이면 코카인을 오피오이드로 적는 것 같은 오류가 난다. 분류는 이 파일로 고정한다.

- 약리 분류·화학 분류·기전 한 줄: data/substance_classes_curated.csv (분석자 큐레이션, DB 추출 아님)
- InChIKey·INCB 목록(Yellow/Green)·스케줄: data/chemicals_master.csv (INCB Yellow/Green List)

실행: python -X utf8 data/build_substance_classes.py
분석에 쓰인 46종과 AOP 10 스트레서 7종이 모두 분류되어 있지 않으면 종료코드 1 로 멈춘다.
"""
from __future__ import annotations

import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CURATED = ROOT / "data" / "substance_classes_curated.csv"
MASTER = ROOT / "data" / "chemicals_master.csv"
MEMBERSHIP = ROOT / "experiment" / "results" / "mie667_membership.csv"
STRESSORS = ROOT / "experiment" / "results" / "stressor_summary.csv"
OUT = ROOT / "data" / "substance_classes.csv"
CURATION_SOURCE = "analyst curation reviewed against the mechanism of action; not a database extract"
INCB_SOURCE = "data/chemicals_master.csv (INCB Yellow/Green List)"


def read(p: Path) -> list[dict]:
    with open(p, encoding="utf-8-sig", newline="") as fh:
        return list(csv.DictReader(fh))


def main() -> int:
    curated = read(CURATED)
    master = {r["substance_name"]: r for r in read(MASTER)}
    rows = []
    for c in curated:
        m = master.get(c["name"], {})
        rows.append({
            "name": c["name"],
            "role": c["role"],
            "inchikey": m.get("inchikey", ""),
            "incb_list": m.get("list_type", ""),
            "incb_schedule": m.get("schedule", ""),
            "pharmacological_class": c["pharmacological_class"],
            "chemical_class": c["chemical_class"],
            "mechanism_note": c["mechanism_note"],
            "class_source": CURATION_SOURCE,
            "incb_source": INCB_SOURCE if m else "",
        })
    have = {r["name"] for r in rows}

    missing = [r["substance_name"] for r in read(MEMBERSHIP) if r["substance_name"] not in have]
    missing += [r["stressor_name"] for r in read(STRESSORS) if r["stressor_name"] not in have]
    if missing:
        print("STOP: 분류가 없는 물질:", ", ".join(missing))
        print(f"      {CURATED.relative_to(ROOT)} 에 행을 추가하고 다시 실행한다.")
        return 1

    with open(OUT, "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    no_key = [r["name"] for r in rows if not r["inchikey"] and r["role"] == "INCB substance"]
    print(f"wrote {OUT.relative_to(ROOT)}: {len(rows)} rows"
          + (f" (InChIKey 없음: {', '.join(no_key)})" if no_key else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
