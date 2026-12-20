"""Build the master from the supplied workbook; no network lookup or chemical correction.

Run from any directory with the project's .venv Python. All CSVs use UTF-8 BOM.
The two explicitly unresolved mappings remain candidates, including after merging.
"""
from __future__ import annotations

import csv
import hashlib
import json
import re
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

from openpyxl import load_workbook
from pypdf import PdfReader

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
SOURCE = ROOT / "source"
FIELDS = [
    "ids_code", "list_type", "schedule", "substance_name", "cas", "pubchem_cid",
    "smiles", "inchikey", "molecular_formula", "molecular_weight",
    "source_pdf_page", "mapping_status", "note",
]
HEADERS = [
    "IDS 코드", "스케줄", "약물명(일반명/INN)", "기타명(다른 일반명)",
    "CAS Number (INCB 기재)", "화학명 (INCB 원문)", "원본 PDF 페이지",
    "IUPAC명 (PubChem)", "분자식", "분자량", "SMILES (Isomeric)", "InChIKey",
    "InChI", "CID", "PubChem 링크", "조회 방법 (참고 등급)", "조회 키", "검토 사항",
]
SHEETS = {"Yellow List (마약)": "Yellow", "Green List (향정신)": "Green"}
PDFS = {"Yellow": "INCB_Yellow_List_65th_EN.pdf", "Green": "INCB_Green_List_36th_EN.pdf"}
UNRESOLVED = {("Green", "PM 017"), ("Green", "PT 002")}
CAS_FORMAT = re.compile(r"[0-9]{2,7}-[0-9]{2}-[0-9]\Z")
INCHIKEY_FORMAT = re.compile(r"[A-Z]{14}-[A-Z]{10}-[A-Z]\Z")
SCHEDULE_ORDER = {"I": 1, "II": 2, "III": 3, "IV": 4}


def cell(value):
    return "" if value is None else str(value)


def joined(values):
    return ";".join(dict.fromkeys(v for v in values if v != ""))


def dump(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))


def write_csv(path, fields, rows):
    with path.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def append_md(path, values):
    escaped = [str(v).replace("|", "&#124;").replace("\n", "<br>") for v in values]
    with path.open("a", encoding="utf-8") as stream:
        stream.write("| " + " | ".join(escaped) + " |\n")


def read_rows():
    path = SOURCE / "INCB_PubChem_대조표.xlsx"
    formulas = load_workbook(path, read_only=True, data_only=False)
    for title in SHEETS:
        for row in formulas[title]:
            for c in row:
                if c.data_type in ("f", "e"):
                    raise ValueError(f"Unexpected formula/error: {title}!{c.coordinate}")
    formulas.close()
    book = load_workbook(path, read_only=True, data_only=True)
    output = []
    for title, kind in SHEETS.items():
        sheet = book[title]
        assert list(next(sheet.iter_rows(values_only=True))) == HEADERS
        for number, values in enumerate(sheet.iter_rows(min_row=2, values_only=True), 2):
            if all(v is None for v in values):
                continue
            v = list(map(cell, values))
            assert v[0] and v[1].startswith("Schedule ") and v[2]
            schedule = v[1].removeprefix("Schedule ")
            assert schedule in SCHEDULE_ORDER
            row = dict(zip(FIELDS[:-1], [
                v[0], kind, schedule, v[2], v[4], v[13], v[10], v[11],
                v[8], v[9], v[6], v[15],
            ]))
            row.update(source_sheet=title, source_excel_row=number,
                       original_mapping_status=v[15], source_other_names=v[3],
                       source_chemical_name=v[5], source_iupac_name=v[7],
                       source_query_key=v[16], source_review=v[17],
                       source_inchi=v[12], source_pubchem_url=v[14], flags=[])
            if (kind, v[0]) in UNRESOLVED:
                row["mapping_status"] = "unresolved"
                row["flags"].append("unresolved_structure_scope")
            output.append(row)
    book.close()
    return output


def exclusion(row):
    """Classify material/statistical records using workbook text, not CID presence."""
    if row["list_type"] == "Yellow":
        code, name = row["ids_code"], row["substance_name"]
        rules = {
            ("NC 001", "CANNABIS"): ("plant_material", "대마 식물의 꽃·열매 부분으로 단일 구조 아님"),
            ("NC 003", "Coca leaf"): ("plant_material", "코카 잎 식물 재료로 단일 구조 아님"),
            ("NC 008", "CANNABIS RESIN, EXTRACTS and TINCTURES"): (
                "mixture_material", "대마 수지·추출물·팅크; 기존 CID 16078은 전체 혼합물의 단일 구조를 뜻하지 않음"),
            ("NC 020", "CONCENTRATE OF POPPY STRAW"): (
                "mixture_material", "양귀비 짚 농축물 항목으로 단일 구조 아님; 같은 NC 020 통계행과 구분"),
            ("NO 001", "OPIUM3"): ("mixture_material", "양귀비의 응고 즙인 아편으로 단일 구조 아님; 각주 표기 3 보존"),
        }
        if (code, name) in rules:
            return rules[code, name]
        if name.startswith("CPS (") and "concentrate of poppy straw" in row["source_chemical_name"]:
            return "cps_statistical_code", "CPS 중량 또는 성분 함량 통계 보고 코드; 개별 화합물 아님"
        if code.startswith("NX ") and re.fullmatch(r"NC[0-9]{3}(?:\+NC[0-9]{3})+", name):
            return "cps_calculated_code", "CPS 성분 함량의 계산 조합 코드; 개별 화합물 아님"
    if not row["inchikey"] or not row["smiles"]:
        return "lookup_failed_no_structure", "제공된 조회 결과에 구조/InChIKey 없음; DB 미등록으로 해석하지 않음"
    return None


def add_flags(rows):
    connectivity = defaultdict(set)
    for row in rows:
        if row["inchikey"] and not exclusion(row):
            connectivity[row["inchikey"].split("-")[0]].add(row["inchikey"])
    for row in rows:
        text = " ".join(row[k] for k in ("substance_name", "source_other_names", "source_chemical_name"))
        if row["cas"] and not CAS_FORMAT.fullmatch(row["cas"]):
            row["flags"].append("cas_format_invalid_original_preserved")
        if row["original_mapping_status"] == "No match":
            row["flags"].append("lookup_failed_not_evidence_of_absence")
        if "." in row["smiles"] or re.search(r"hydrochloride|hydrobromide", row["source_iupac_name"], re.I):
            row["flags"].append("salt_or_multicomponent_review")
        if any(c in text for c in ("±", "\uf0b1")) or "(RS)" in text or "RACEM" in text.upper():
            row["flags"].append("racemate_scope_review")
            if "@" in row["smiles"]:
                row["flags"].append("racemate_vs_stereospecific_candidate_review")
        # Case-sensitive stereodescriptors avoid interpreting '(ester)' as '(S)'.
        stereo = re.search(r"\((?:[0-9a-z]*[RS])(?:,[0-9a-z]*[RS])*\)|\([+−–-]\)|\b(?:cis|trans)-", text)
        if stereo and row["smiles"] and not any(c in row["smiles"] for c in ("@", "/", "\\")):
            row["flags"].append("source_stereo_not_explicit_in_smiles_review")
        if re.search(r"isomers|stereochemical variants", text, re.I):
            row["flags"].append("multiple_isomer_scope_review")
        if "its esters and derivatives" in row["source_chemical_name"]:
            row["flags"].append("derivative_scope_review")
        if row["inchikey"] and len(connectivity[row["inchikey"].split("-")[0]]) > 1:
            row["flags"].append("same_connectivity_different_full_inchikey_review")


def provenance(row):
    return {key: row[key] for key in (
        "source_sheet", "source_excel_row", "ids_code", "schedule", "substance_name",
        "cas", "source_pdf_page", "original_mapping_status", "source_query_key",
        "source_chemical_name", "source_other_names", "source_review", "flags",
    )}


def pdf_checks(rows):
    readers, pages, results = {}, {}, []
    for row in rows:
        triggers = []
        if row["substance_name"].casefold() == "clonazolam":
            triggers.append("clonazolam_cas")
        if row["original_mapping_status"].casefold().replace(" ", "_") == "no_match":
            triggers.append("no_match")
        if row["cas"] and not CAS_FORMAT.fullmatch(row["cas"]):
            triggers.append("cas_format_invalid")
        if not triggers:
            continue
        kind = row["list_type"]
        number = int(row["source_pdf_page"])
        if kind not in readers:
            readers[kind] = PdfReader(SOURCE / PDFS[kind])
        if (kind, number) not in pages:
            pages[kind, number] = readers[kind].pages[number - 1].extract_text(extraction_mode="layout")
        lines = pages[kind, number].splitlines()
        compact_code = row["ids_code"].replace(" ", "")
        # A continuation such as NC051+NC064 is a formula, not an IDS row.
        pattern = re.compile(r"^\s*" + compact_code[:2] + r"\s*" + compact_code[2:] + r"(?=\s|$)")
        hits = [i for i, line in enumerate(lines) if pattern.search(line)]
        assert len(hits) == 1, (row["ids_code"], number, hits)
        start = hits[0]
        end = start + 1
        while end < len(lines) and lines[end].strip() and not re.match(r"^\s*[NP][A-Z][ -]*[0-9]{3}(?=\s|$)", lines[end]):
            end += 1
        excerpt = "\n".join(line.strip() for line in lines[start:end])
        pdf_cas_values = re.findall(r"\b[0-9]{2,7}-[0-9]{1,2}-[0-9]\b", excerpt)
        assert len(pdf_cas_values) <= 1, (row["ids_code"], pdf_cas_values)
        pdf_cas = pdf_cas_values[0] if pdf_cas_values else ""
        same = row["cas"] == pdf_cas
        result = "pdf_row_found_cas_matches" if same and pdf_cas else "pdf_row_found_cas_blank_in_both" if same else "cas_discrepancy_review"
        note = "엑셀 지정값을 PDF 물리 페이지(1부터 시작)에 적용해 IDS 행 확인. 화학적 동일성 검증 아님."
        if "cas_format_invalid" in triggers and same:
            result = "invalid_cas_matches_pdf_original"
            note += " 33887-0-4 원문 보존. 출처및방법 시트의 33887-02-4 교정 주장은 별도 검증하지 않아 적용하지 않음."
        if "no_match" in triggers:
            note += " No match 및 구조 빈칸 유지; PubChem 미등록 여부를 판단하지 않음."
        results.append(dict(
            list_type=kind, ids_code=row["ids_code"], source_sheet=row["source_sheet"],
            source_excel_row=row["source_excel_row"], substance_name=row["substance_name"],
            trigger=";".join(triggers), source_pdf=PDFS[kind], source_pdf_page=number,
            pdf_physical_page=number, excel_cas=row["cas"], pdf_cas=pdf_cas,
            check_result=result, pdf_excerpt=excerpt, note=note,
        ))
    assert results
    write_csv(DATA / "pdf_check.csv", list(results[0]), results)
    return results, pages


def build():
    stamp = datetime.now().astimezone().isoformat(timespec="seconds")
    manifest = json.loads((ROOT / "data/collection/source_manifest.json").read_text(encoding="utf-8-sig"))
    for entry in manifest:
        content = (SOURCE / entry["file"]).read_bytes()
        assert len(content) == entry["bytes"]
        assert hashlib.sha256(content).hexdigest().upper() == entry["sha256"].upper()
    rows = read_rows()
    add_flags(rows)
    pdf_result, pages = pdf_checks(rows)
    excluded, groups = [], defaultdict(list)
    for row in rows:
        why = exclusion(row)
        if why:
            excluded.append(dict(row, note=dump({"source_rows": [provenance(row)]}),
                                 exclusion_type=why[0], exclusion_reason=why[1],
                                 retained_inchikey="", retained_ids_code=""))
        else:
            assert INCHIKEY_FORMAT.fullmatch(row["inchikey"])
            groups[row["inchikey"]].append(row)
    nonstructural = len(excluded)
    master = []
    for key, members in groups.items():
        # Exact full InChIKey only; no salt removal, stereoisomer collapse, or CID lookup.
        for field in ("smiles", "pubchem_cid", "molecular_formula", "molecular_weight"):
            assert len({r[field] for r in members}) == 1, (key, field)
        merged = {field: joined(r[field] for r in members) for field in FIELDS if field != "note"}
        merged["schedule"] = ";".join(sorted({r["schedule"] for r in members}, key=SCHEDULE_ORDER.get))
        if any(r["mapping_status"] == "unresolved" for r in members):
            merged["mapping_status"] = "unresolved"
        merged["note"] = dump({
            "flags": list(dict.fromkeys(flag for r in members for flag in r["flags"])),
            "source_rows": [provenance(r) for r in members],
            "merge_basis": "exact_full_inchikey" if len(members) > 1 else "single_source_row",
            "mapping_caveat": "기존 조회 결과이며 화학적 동일성 검증 완료를 뜻하지 않음",
        })
        master.append(merged)
        for row in members[1:]:
            reason = "동일 전체 InChIKey의 중복 행; Schedule과 출처를 master에 병합"
            if any(r["mapping_status"] == "unresolved" for r in members):
                reason += "; 동일 후보 키의 병합이며 INCB 항목 간 동일성 확정 아님, unresolved 유지"
            excluded.append(dict(row, note=dump({"source_rows": [provenance(row)]}),
                                 exclusion_type="duplicate_inchikey", exclusion_reason=reason,
                                 retained_inchikey=key, retained_ids_code=merged["ids_code"]))
    duplicate_count = len(excluded) - nonstructural
    excluded.sort(key=lambda r: (list(SHEETS.values()).index(r["list_type"]), r["source_excel_row"]))
    assert len(rows) == len(excluded) + len(master)
    assert len(master) == len({r["inchikey"] for r in master})
    original_ids = {(r["source_sheet"], r["source_excel_row"]) for r in rows}
    excluded_ids = {(r["source_sheet"], r["source_excel_row"]) for r in excluded}
    representative_ids = {(g[0]["source_sheet"], g[0]["source_excel_row"]) for g in groups.values()}
    assert not excluded_ids & representative_ids
    assert original_ids == excluded_ids | representative_ids
    for kind, code in UNRESOLVED:
        target = [r for r in master if kind in r["list_type"].split(";") and code in r["ids_code"].split(";")]
        assert len(target) == 1 and target[0]["mapping_status"] == "unresolved"
    write_csv(DATA / "chemicals_master.csv", FIELDS, master)
    write_csv(DATA / "excluded.csv", FIELDS + [
        "source_sheet", "source_excel_row", "original_mapping_status", "source_chemical_name",
        "source_other_names", "source_query_key", "exclusion_type", "exclusion_reason",
        "retained_inchikey", "retained_ids_code",
    ], excluded)
    summary = {
        "generated_at": stamp, "original_rows": len(rows),
        "original_rows_by_list": dict(Counter(r["list_type"] for r in rows)),
        "non_single_structure_or_unavailable_rows": nonstructural,
        "rows_before_deduplication": len(rows) - nonstructural,
        "duplicate_rows_merged": duplicate_count, "excluded_csv_rows": len(excluded),
        "exclusions_by_reason": dict(Counter(r["exclusion_type"] for r in excluded)),
        "final_unique_inchikeys_including_unresolved": len(master),
        "unresolved_master_rows": sum(r["mapping_status"] == "unresolved" for r in master),
        "other_master_rows_not_identity_validated": sum(r["mapping_status"] != "unresolved" for r in master),
        "final_rows_by_list": dict(Counter(r["list_type"] for r in master)),
        "pdf_checked_rows": len(pdf_result),
        "pdf_check_results": dict(Counter(r["check_result"] for r in pdf_result)),
        "pdf_pages_read": {kind: sorted(n for k, n in pages if k == kind) for kind in PDFS},
        "no_match_original_rows": sum(r["original_mapping_status"] == "No match" for r in rows),
        "no_match_preserved_in_excluded": sum(r["original_mapping_status"] == "No match" for r in excluded),
        "flags_in_master": dict(Counter(flag for r in master for flag in json.loads(r["note"])["flags"])),
        "source_hashes_verified": True,
        "count_definition": "전체 InChIKey의 고유 개수; unresolved 후보 포함, 검증된 화학적 동일성 개수 아님",
    }
    (ROOT / "data/collection/preparation_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    append_md(DATA / "SOURCES.md", [
        "INCB / PubChem 제공 대조표", "제공 목록에서 단일 구조 후보의 고유 InChIKey는 몇 개인가?",
        "로컬 XLSX 읽기·수업안내 적용; DB 신규 조회 없음; 원자료 작성일 2026-10-31",
        f"입력 {len(rows)}행 → master {len(master)}키 / excluded {len(excluded)}행", stamp,
        "source/INCB_PubChem_대조표.xlsx; source/INCB_수업안내.md; data/chemicals_master.csv; data/excluded.csv; data/build_chemicals_master.py",
    ])
    for kind in PDFS:
        checks = [r for r in pdf_result if r["list_type"] == kind]
        append_md(DATA / "SOURCES.md", [
            f"INCB {kind} List (제공 PDF)", "지정 의심 행과 CAS 표기는 원문과 일치하는가?",
            "로컬 pypdf, 해당 행의 지정 물리 페이지만 확인; DB 조회 아님",
            f"{len(checks)}행 / {len(summary['pdf_pages_read'][kind])}페이지", stamp,
            f"source/{PDFS[kind]}; data/pdf_check.csv; data/build_chemicals_master.py",
        ])
    append_md(ROOT / "experiment/attempt_log.md", [
        f"{stamp} master 생성·PDF 대조·합계 검증",
        f"{len(rows)} → 단일 구조 없는 행 {nonstructural} 제외 → 중복 {duplicate_count} 병합 → {len(master)} 고유 키; PDF {len(pdf_result)}행",
        "CID 존재와 단일 구조 여부는 별개; PT 002/PD 010 후보 키 병합에도 unresolved 유지",
        "전체 InChIKey 사용, 원본 행별 근거·빈칸·조회 상태 보존, 스크립트 재실행 시 로그 추가",
        "완료",
    ])
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    build()
