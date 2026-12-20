"""Reopen deliverables and reconcile every output/provenance row with original cells."""
import csv
import hashlib
import importlib
import importlib.metadata
import json
import re
import subprocess
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path

from openpyxl import load_workbook

ROOT = Path(__file__).resolve().parents[1]


def read_csv(name):
    with (ROOT / "data" / name).open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def text(value):
    return "" if value is None else str(value)


def validate():
    master = read_csv("chemicals_master.csv")
    excluded = read_csv("excluded.csv")
    pdf = read_csv("pdf_check.csv")
    assert list(master[0]) == [
        "ids_code", "list_type", "schedule", "substance_name", "cas", "pubchem_cid",
        "smiles", "inchikey", "molecular_formula", "molecular_weight",
        "source_pdf_page", "mapping_status", "note",
    ]
    book = load_workbook(ROOT / "source/INCB_PubChem_대조표.xlsx", data_only=True, read_only=True)
    original = {}
    for sheet in book.worksheets[:2]:
        for number, row in enumerate(sheet.iter_rows(min_row=2, values_only=True), 2):
            if any(v is not None for v in row):
                original[sheet.title, number] = list(map(text, row))
    book.close()
    original_field = {
        "ids_code": 0, "substance_name": 2, "cas": 4, "source_pdf_page": 6,
        "molecular_formula": 8, "molecular_weight": 9, "smiles": 10,
        "inchikey": 11, "pubchem_cid": 13,
    }
    seen = Counter()
    representatives, merged_members = set(), set()
    keys = set()
    for row in master:
        assert row["inchikey"] and row["inchikey"] not in keys
        keys.add(row["inchikey"])
        members = json.loads(row["note"])["source_rows"]
        schedules = []
        for index, member in enumerate(members):
            identity = (member["source_sheet"], member["source_excel_row"])
            seen[identity] += 1
            raw = original[identity]
            (representatives if index == 0 else merged_members).add(identity)
            for field in ("smiles", "inchikey", "pubchem_cid", "molecular_formula", "molecular_weight"):
                assert row[field] == raw[original_field[field]], (identity, field)
            for field in ("ids_code", "substance_name", "cas", "source_pdf_page"):
                assert member[field] == raw[original_field[field]], (identity, field)
            assert member["original_mapping_status"] == raw[15]
            assert member["source_review"] == raw[17]
            schedules.append(raw[1].removeprefix("Schedule "))
            if member["ids_code"] in ("PM 017", "PT 002") and member["source_sheet"].startswith("Green"):
                assert row["mapping_status"] == "unresolved"
        assert row["schedule"].split(";") == sorted(set(schedules), key={"I": 1, "II": 2, "III": 3, "IV": 4}.get)
    assert all(count == 1 for count in seen.values())
    excluded_ids, structural_ids, duplicate_ids = set(), set(), set()
    for row in excluded:
        identity = (row["source_sheet"], int(row["source_excel_row"]))
        assert identity not in excluded_ids
        excluded_ids.add(identity)
        raw = original[identity]
        for field, column in original_field.items():
            assert row[field] == raw[column], (identity, field)
        assert row["original_mapping_status"] == raw[15]
        assert row["exclusion_reason"]
        if row["exclusion_type"] == "duplicate_inchikey":
            duplicate_ids.add(identity)
            assert row["retained_inchikey"] in keys
        else:
            structural_ids.add(identity)
            assert identity not in seen
        if raw[15] == "No match":
            assert row["mapping_status"] == "No match"
    assert duplicate_ids == merged_members
    assert set(original) == set(seen) | structural_ids
    assert set(original) == representatives | excluded_ids
    assert not representatives & excluded_ids
    assert len(original) == len(master) + len(excluded)
    expected_checks = {
        identity for identity, raw in original.items()
        if raw[15] == "No match" or raw[2].lower() == "clonazolam"
        or (raw[4] and not re.fullmatch(r"[0-9]{2,7}-[0-9]{2}-[0-9]", raw[4]))
    }
    actual_checks = {(r["source_sheet"], int(r["source_excel_row"])) for r in pdf}
    assert expected_checks == actual_checks and len(pdf) == len(actual_checks)
    for row in pdf:
        raw = original[row["source_sheet"], int(row["source_excel_row"])]
        assert row["excel_cas"] == raw[4] == row["pdf_cas"]
        assert row["source_pdf_page"] == row["pdf_physical_page"] == raw[6]
        assert row["pdf_excerpt"].strip() and "discrepancy" not in row["check_result"]
    for entry in json.loads((ROOT / "data/collection/source_manifest.json").read_text(encoding="utf-8-sig")):
        assert hashlib.sha256((ROOT / "source" / entry["file"]).read_bytes()).hexdigest().upper() == entry["sha256"].upper()
    versions = {}
    for distribution, module in {
        "pandas": "pandas", "requests": "requests", "matplotlib": "matplotlib",
        "openpyxl": "openpyxl", "beautifulsoup4": "bs4", "python-docx": "docx",
        "chembl_webresource_client": "chembl_webresource_client", "pypdf": "pypdf",
    }.items():
        importlib.import_module(module)
        versions[distribution] = importlib.metadata.version(distribution)
    check = subprocess.run([sys.executable, "-m", "pip", "check"], capture_output=True, text=True, check=True)
    stamp = datetime.now().astimezone().isoformat(timespec="seconds")
    result = dict(status="PASS", checked_at=stamp, original_rows=len(original),
                  excluded_rows=len(excluded), material_or_statistical_rows=len(structural_ids),
                  duplicate_rows=len(duplicate_ids), unique_inchikeys=len(keys),
                  unresolved_rows=sum(r["mapping_status"] == "unresolved" for r in master),
                  pdf_checked_rows=len(pdf), all_source_rows_accounted_for=True,
                  source_hashes_unchanged=True, original_values_preserved=True,
                  python=sys.version, executable=sys.executable, package_versions=versions,
                  pip_check=check.stdout.strip())
    (ROOT / "data/collection/validation.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    with (ROOT / "experiment/attempt_log.md").open("a", encoding="utf-8") as stream:
        stream.write(f"| {stamp} 출력 재읽기·원본 독립 대조 | PASS: 원본 {len(original)}행 전부 추적, 제외 {len(excluded)}행, master {len(master)}행, PDF {len(pdf)}행; 패키지 import 및 pip check 통과 | 원본 해시·수치·구조·빈칸·미확정 상태 보존 확인 | experiment/validate_preparation.py로 재검증 가능 | 완료 |\n")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    validate()
