"""Offline validation against original payloads, snapshot IDs, and durable row ledgers."""
import csv
import gzip
import json
import sqlite3
import sys
import xml.etree.ElementTree as ET
from collections import Counter
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
csv.field_size_limit(20 * 1024 * 1024)


def rows(name):
    with (DATA / name).open(encoding="utf-8-sig", newline="") as f:
        yield from csv.DictReader(f)


def plain(value):
    return "" if value is None else str(value)


def main():
    db = sqlite3.connect(DATA / "collection_state.sqlite")
    totals = {}
    for name, columns, offset in db.execute("SELECT name,columns,offset FROM outputs"):
        assert (DATA / name).stat().st_size == offset, (name, "uncommitted bytes")
        expected = db.execute("SELECT count(*) FROM emitted WHERE name=?", (name,)).fetchone()[0]
        found = set()
        for row in rows(name):
            assert list(row) == json.loads(columns), name
            assert row["source_url"] and row["retrieved"] and row["record_id"], name
            assert row["record_id"] not in found, (name, "duplicate")
            found.add(row["record_id"])
        assert expected == len(found), name
        totals[name] = expected
    master = {r["inchikey"]: r for r in rows("chemicals_master.csv")}
    for row in rows("chembl_activities.csv"):
        raw = json.loads(row["raw_activity_json"])
        for output, source in [("measure", "type"), ("value", "value"), ("unit", "units"), ("relation", "relation"),
                               ("assay_type", "assay_type"), ("pchembl", "pchembl_value"), ("activity_id", "activity_id"),
                               ("standard_value", "standard_value"), ("standard_unit", "standard_units")]:
            assert row[output] == plain(raw.get(source)), ("chembl", row["record_id"], output)
        assert row["cid"] == master[row["inchikey"]]["pubchem_cid"]
        assert row["mapping_status"] == master[row["inchikey"]]["mapping_status"]
    for filename, kind in [("ctd_chem_gene.csv", "gene"), ("ctd_chem_disease.csv", "disease")]:
        for row in rows(filename):
            raw = json.loads(row["raw_ctd_json"])
            assert row["chemical_id"] == raw["ChemicalID"]
            assert row["pmid"] == raw.get("PubMedIDs", "")
            assert row["interaction_type"] == raw.get("InteractionActions" if kind == "gene" else "DirectEvidence", "")
            assert row["organism"] == raw.get("Organism" if kind == "gene" else "OrganismTerms", "")
            assert row["inchikey"] in master
            if kind == "disease" and row["evidence_type"] == "inferred":
                assert not row["interaction_type"] and row["inference_gene_symbol"]
    expected_bulk = json.loads((ROOT / "data/collection/ctd_bulk_expected_counts.json").read_text(encoding="utf-8"))
    for filename in ("CTD_chem_gene_ixns.tsv.gz", "CTD_chemicals_diseases.tsv.gz"):
        status, details = db.execute("SELECT status,details FROM tasks WHERE stage='ctd_file' AND item=?", (filename,)).fetchone()
        assert status == "done" and json.loads(details)["scanned"] == expected_bulk[filename]
    for row in rows("pubchem_assays.csv"):
        raw = json.loads(row["raw_summary_json"])
        assert row["value"] == plain(raw.get(row["value_field"], ""))
        outcome = {k: v for k, v in raw.items() if k.replace(" ", "").lower() == "activityoutcome"}
        assert len(outcome) <= 1
        assert row["outcome"] == plain(next(iter(outcome.values()), ""))
    snapshot = ET.parse(gzip.open(DATA / "raw/aop-wiki-xml.gz")).getroot()
    ns = {"x": "http://www.aopkb.org/aop-xml"}
    ids = {n.attrib["id"]: n.attrib["aop-wiki-id"] for n in snapshot.find("x:vendor-specific", ns)}
    aop_expected = {ids[n.attrib["id"]]: n for n in snapshot.findall("x:aop", ns)}
    actual_aops = {r["aop_id"]: r for r in rows("aops.csv")}
    assert set(actual_aops) == set(aop_expected)
    expected_roles, expected_kers, expected_stressors = set(), set(), set()
    for aop_id, source in aop_expected.items():
        original = source.findtext("x:status/x:author-status", namespaces=ns) or ""
        assert actual_aops[aop_id]["author_status"] == (original or "not_provided_current_schema")
        if not original:
            assert actual_aops[aop_id]["do_not_cite"] == "unknown"
        assert actual_aops[aop_id]["wiki_license"] == source.findtext("x:status/x:wiki-license", default="", namespaces=ns)
        for path, role in [("x:molecular-initiating-event", "MIE"), ("x:key-events/x:key-event", "KE"), ("x:adverse-outcome", "AO")]:
            expected_roles.update((aop_id, ids[n.attrib["key-event-id"]], role) for n in source.findall(path, ns))
        expected_kers.update((aop_id, ids[n.attrib["id"]]) for n in source.findall("x:key-event-relationships/x:relationship", ns))
        expected_stressors.update((aop_id, ids[n.attrib["stressor-id"]]) for n in source.findall("x:aop-stressors/x:aop-stressor", ns))
    assert expected_roles == {(r["aop_id"], r["ke_id"], r["role"]) for r in rows("aop_events.csv") if r["aop_id"]}
    assert expected_kers == {(r["aop_id"], r["ker_id"]) for r in rows("aop_kers.csv") if r["aop_id"]}
    assert expected_stressors == {(r["aop_id"], r["stressor_id"]) for r in rows("aop_stressors.csv") if r["aop_id"]}
    unique_entities = {}
    for filename, column, tag in [("aop_events.csv", "ke_id", "key-event"), ("aop_kers.csv", "ker_id", "key-event-relationship"),
                                  ("aop_stressors.csv", "stressor_id", "stressor")]:
        expected = {ids[n.attrib["id"]] for n in snapshot.findall("x:" + tag, ns)}
        found = {r[column] for r in rows(filename)}
        assert expected == found, (filename, "missing snapshot entities", expected - found)
        unique_entities[tag] = len(found)
    status_counts = {}
    for stage in ("chembl", "ctd", "aop", "pubchem"):
        records = list(db.execute("SELECT item,status,details FROM tasks WHERE stage=?", (stage,)))
        status_counts[stage] = dict(Counter(status for _, status, _ in records))
        assert not any(status in ("failed", "partial") for _, status, _ in records), (stage, "incomplete items")
        if stage in ("chembl", "ctd", "pubchem"):
            assert len(records) == len(master), (stage, "missing compound statuses")
    chembl_sum = sum(json.loads(details).get("activities", 0) for status, details in db.execute("SELECT status,details FROM tasks WHERE stage='chembl'"))
    pubchem_sum = sum(json.loads(details).get("records", 0) for status, details in db.execute("SELECT status,details FROM tasks WHERE stage='pubchem'"))
    assert chembl_sum == totals["chembl_activities.csv"]
    assert pubchem_sum == totals["pubchem_assays.csv"]
    result = dict(status="PASS", checked_at=datetime.now().astimezone().isoformat(), rows=totals,
                  item_statuses=status_counts, unique_aops=len(actual_aops), unique_aop_entities=unique_entities,
                  original_measurements_and_outcomes_preserved=True, duplicate_record_ids=0,
                  unavailable_author_status=sum(r["author_status"] == "not_provided_current_schema" for r in actual_aops.values()))
    (ROOT / "data/collection/collection_validation.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    with (ROOT / "experiment/attempt_log.md").open("a", encoding="utf-8") as f:
        f.write(f"| {result['checked_at']} 수집 결과 최종 검증 | 모든 CSV 행 수·체크포인트·원문 측정값·AOP ID 집합 대조 PASS | 빈 결과와 미제공 author_status를 성공 매핑으로 해석하지 않음 | experiment/validate_collection.py로 오프라인 재검증 | 완료 |\n")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
