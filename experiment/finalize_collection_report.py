"""Summarize verified collection counts and keep this run's Markdown logs as tables."""
import csv
import json
import re
from collections import Counter
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    validation = json.loads((ROOT / "data/collection/collection_validation.json").read_text(encoding="utf-8"))
    resume = json.loads((ROOT / "data/collection/collection_resume_validation.json").read_text(encoding="utf-8"))
    preparation = json.loads((ROOT / "data/collection/preparation_summary.json").read_text(encoding="utf-8"))
    assert validation["status"] == resume["status"] == "PASS"
    with (ROOT / "data/aop_event_proteins.csv").open(encoding="utf-8-sig", newline="") as f:
        proteins = list(csv.DictReader(f))
    protein_status = Counter(row["mapping_status"] for row in proteins)
    counts = validation["rows"]
    report = [
        "# 수집 결과\n",
        f"검증 시각: {validation['checked_at']}\n",
        "## 입력\n",
        f"원본 {preparation['original_rows']}행 → 단일 구조 없는 {preparation['non_single_structure_or_unavailable_rows']}행 제외 → "
        f"중복 InChIKey {preparation['duplicate_rows_merged']}행 병합 → 고유 InChIKey {preparation['final_unique_inchikeys_including_unresolved']}개. "
        f"excluded.csv는 제외·중복 합계 {preparation['excluded_csv_rows']}행이다. "
        f"master에는 unresolved 후보 {preparation['unresolved_master_rows']}개가 포함되며 수집 결과에도 원본 상태를 유지했다.\n",
        "## 저장 레코드\n",
        "| 파일 | 행 수 |\n| --- | ---: |",
    ]
    for name in ["chembl_activities.csv", "no_chembl.csv", "ctd_chem_gene.csv", "ctd_chem_disease.csv",
                 "aops.csv", "aop_events.csv", "aop_kers.csv", "aop_stressors.csv", "aop_event_proteins.csv",
                 "pubchem_assays.csv", "no_pubchem_assays.csv"]:
        report.append(f"| [{name}](../data/{name}) | {counts[name]:,} |")
    report.extend([
        "\nChEMBL: 320개 중 활동 있음 197개, 분자 매핑은 있으나 활동 없음 54개, 정확한 InChIKey 매핑 없음 69개. "
        "CTD: 결과 있음 147개, 매핑은 있으나 결과 없음 41개, 채택 가능한 매핑 없음 132개. "
        "PubChem: summary 있음 214개, 반환된 summary 없음 106개. 무결과를 DB 전체 미등록으로 해석하지 않는다.\n",
        "## AOP 범위와 미해결 값\n",
        f"공식 XML의 전체 AOP {validation['unique_aops']}개를 수집했다. "
        f"고유 KE {validation['unique_aop_entities']['key-event']:,}개, "
        f"KER {validation['unique_aop_entities']['key-event-relationship']:,}개, "
        f"stressor {validation['unique_aop_entities']['stressor']:,}개다. CSV 행 수는 AOP별 연결·역할·화학물질별 행 수이므로 고유 개수와 다르다.\n",
        "[공식 handbook](https://aopwiki.org/handbooks/)에서 Author status가 폐지되고 라이선스로 대체됨을 확인했다. "
        "현재 덤프의 604개 AOP 모두 해당 필드가 없어 author_status=not_provided_current_schema, do_not_cite=unknown으로 기록했다. "
        "wiki_license와 oecd_status를 원문대로 보존했으며 과거 Do not cite 여부를 추정하지 않았다. "
        "[공식 XML 설명](https://aopwiki.org/info_pages/5)에 따라 AOP에 연결되지 않은 독립 KE/KER는 덤프에 없을 수 있다.\n",
        f"단백질 연결 {len(proteins)}행 중 UniProt 레코드로 확인된 매핑 {protein_status['mapped']}행, "
        f"명시적 연결 근거가 부족한 객체 {protein_status['unresolved_protein_object']}행이다. "
        f"HGNC가 연결된 행은 {sum(bool(row['hgnc_id']) for row in proteins)}행이다. "
        "PRO의 is_a/exact 관계 및 원래 종을 보존했으며 일반 단백질군·복합체를 특정 단백질로 추정하지 않았다.\n",
        "## 검증 및 재실행\n",
        f"수집 CSV {len(resume['after'])}개의 완료 후 재실행 SHA-256·바이트 수가 동일했다. "
        "모든 행의 source_url·retrieved, 중복 record_id 없음, CSV와 체크포인트 행 수, CTD 전체 벌크 행 수, "
        "원래 측정값·outcome·interaction 및 AOP ID/역할 집합을 검증했다. 최종 failed/partial 항목은 0건이다.\n",
        "원본 raw 파일과 상태 SQLite·CSV를 함께 보관한다. 동일 실행 명령으로 완료 항목을 건너뛰고 재개한다.\n",
        "```powershell\n& .venv/Scripts/python.exe -u -X utf8 data/collect_all.py\n```\n",
        "자세한 스키마·재시도 정책: [collection_README.md](collection_README.md). "
        "검증 근거: [collection_validation.json](collection_validation.json), "
        "[collection_resume_validation.json](collection_resume_validation.json).\n",
    ])
    (ROOT / "data/collection/collection_summary.md").write_text("\n".join(report), encoding="utf-8")
    # Other workflows may append notes to these shared logs. Add a table header
    # at the start of this collector's rows without changing their content.
    heading = "### ChEMBL · CTD · AOP-Wiki · PubChem 수집"
    for path, pattern, header in [
        (ROOT / "data/SOURCES.md", r"^\| chembl \|", "| DB | 던진 질문 | 접근방법 | 레코드수 | 접근일 | 파일 |\n| --- | --- | --- | ---: | --- | --- |\n"),
        (ROOT / "experiment/attempt_log.md", r"^\| [^|]+ chembl \|", "| 시도 | 결과 | 배운점 | 개선 | 상태 |\n| --- | --- | --- | --- | --- |\n"),
    ]:
        content = path.read_text(encoding="utf-8")
        if heading not in content:
            match = re.search(pattern, content, flags=re.MULTILINE)
            assert match, str(path)
            content = content[:match.start()] + "\n" + heading + "\n\n" + header + content[match.start():]
            path.write_text(content, encoding="utf-8")
    with (ROOT / "experiment/attempt_log.md").open("a", encoding="utf-8") as f:
        f.write(f"| {datetime.now().astimezone().isoformat()} 수집 결과 정리 | 검증된 개수·무결과·AOP 상태 미제공·미해결 단백질을 data/collection/collection_summary.md에 기록 | 행 수와 고유 개수, unknown과 false를 구별해야 함 | 출처·시도 기록의 표 헤더 보완; 공유 로그 내용 보존 | 완료 |\n")
    print(json.dumps({"collection_summary": "data/collection/collection_summary.md", "protein_mapping_status": dict(protein_status), "validation": "PASS"}, ensure_ascii=False))


if __name__ == "__main__":
    main()
