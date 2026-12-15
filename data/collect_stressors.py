"""Resolve AOP 10 stressors by CAS, then collect isolated ChEMBL, CTD, and PubChem data."""
import argparse
import csv
import time
from urllib.parse import quote

import requests

from collection_common import DATA, Context, now

MASTER = DATA / "stressors_master.csv"
MASTER_FIELDS = [
    "ids_code", "list_type", "schedule", "substance_name", "cas", "pubchem_cid",
    "smiles", "inchikey", "molecular_formula", "molecular_weight",
    "source_pdf_page", "mapping_status", "note",
    "aop_stressor_id", "aop_source_inchikey", "aop_source_cas", "aop_source_url",
    "aop_source_retrieved", "cas_lookup_url", "source_url", "retrieved",
]
PUG = "https://pubchem.ncbi.nlm.nih.gov/rest/pug"
QUERY_STATUS_FIELDS = ["source", "stressor_name", "inchikey", "status", "record_count", "source_url", "retrieved", "note"]


def write_master(rows):
    temp = MASTER.with_suffix(".csv.tmp")
    with temp.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=MASTER_FIELDS, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)
    temp.replace(MASTER)


def build_master():
    with (DATA / "aop_stressors.csv").open(encoding="utf-8-sig", newline="") as stream:
        stressors = [row for row in csv.DictReader(stream) if row["aop_id"] == "10"]
    expected = {"Picrotoxin", "Lindane", "Dieldrin", "Heptachlor", "Endosulfan", "Fipronil", "RDX"}
    if len(stressors) != 7 or {row["stressor_name"] for row in stressors} != expected:
        raise ValueError("AOP 10 stressor rows do not match the expected seven substances")

    session = requests.Session()
    session.headers["User-Agent"] = "INCB-course-data-collector/1.0 (public-data educational research)"
    rows = []
    last_request = 0.0
    for source in stressors:
        cas = source["cas"].strip()
        row = dict.fromkeys(MASTER_FIELDS, "")
        row.update(ids_code=f"AOP10-{source['stressor_id']}", list_type="AOP stressor", schedule="",
                   substance_name=source["stressor_name"], cas=cas,
                   mapping_status="unresolved_missing_cas_no_pubchem_query" if not cas else "pending_pubchem_cas_lookup",
                   aop_stressor_id=source["stressor_id"], aop_source_inchikey=source["inchikey"],
                   aop_source_cas=source["cas"], aop_source_url=source["source_url"],
                   aop_source_retrieved=source["retrieved"], source_url=source["source_url"], retrieved=now())
        if cas:
            cid_url = f"{PUG}/compound/name/{quote(cas, safe='-')}/cids/JSON"
            row["cas_lookup_url"] = cid_url
            try:
                time.sleep(max(0, 1.0 - (time.monotonic() - last_request)))
                response = session.get(cid_url, timeout=(20, 60))
                last_request = time.monotonic()
                response.raise_for_status()
                cids = response.json().get("IdentifierList", {}).get("CID", [])
                if len(cids) != 1:
                    row.update(mapping_status="unresolved_pubchem_cas_not_unique", note=f"CAS query returned {len(cids)} CIDs",
                               source_url=response.url, retrieved=now())
                else:
                    cid = str(cids[0])
                    prop_url = f"{PUG}/compound/cid/{cid}/property/CanonicalSMILES,IsomericSMILES,InChIKey,MolecularFormula,MolecularWeight/JSON"
                    time.sleep(max(0, 1.0 - (time.monotonic() - last_request)))
                    detail = session.get(prop_url, timeout=(20, 60))
                    last_request = time.monotonic()
                    detail.raise_for_status()
                    properties = detail.json()["PropertyTable"]["Properties"]
                    if len(properties) != 1 or str(properties[0].get("CID")) != cid or not properties[0].get("InChIKey"):
                        raise ValueError(f"PubChem property response did not verify CID {cid} and InChIKey")
                    prop = properties[0]
                    row.update(pubchem_cid=cid, smiles=prop.get("IsomericSMILES") or prop.get("CanonicalSMILES", ""),
                               inchikey=prop["InChIKey"], molecular_formula=prop.get("MolecularFormula", ""),
                               molecular_weight=prop.get("MolecularWeight", ""),
                               mapping_status="resolved_unique_pubchem_cas", note="Unique CID returned by exact CAS query; InChIKey verified from CID properties",
                               source_url=detail.url, retrieved=now())
            except (requests.RequestException, ValueError, KeyError) as exc:
                row.update(mapping_status="unresolved_pubchem_lookup_error", note=f"{type(exc).__name__}: {exc}",
                           source_url=row["cas_lookup_url"], retrieved=now())
        else:
            row["note"] = "AOP-Wiki CAS is blank; no PubChem lookup or CID assignment was attempted"
        rows.append(row)
        write_master(rows)
        print(f"[stressors] {source['stressor_name']}: {row['mapping_status']} {row['pubchem_cid']}", flush=True)
    return rows


def write_query_status():
    master_rows = list(csv.DictReader(MASTER.open(encoding="utf-8-sig", newline="")))
    def read(name):
        path = DATA / name
        if not path.exists():
            return []
        with path.open(encoding="utf-8-sig", newline="") as stream:
            return list(csv.DictReader(stream))
    activities = read("stressor_chembl_activities.csv")
    no_chembl = read("stressor_no_chembl.csv")
    mappings = read("stressor_ctd_mapping.csv")
    genes = read("stressor_ctd_chem_gene.csv")
    diseases = read("stressor_ctd_chem_disease.csv")
    assays = read("stressor_pubchem_assays.csv")
    no_assays = read("stressor_no_pubchem_assays.csv")
    statuses = read("stressor_collection_status.csv")
    status_index = {(row["stage"], row["item"]): row for row in statuses}
    specs = [
        ("PubChem PUG REST identity", "identity", None, f"{PUG}/compound/name/{{cas}}/cids/JSON"),
        ("ChEMBL activity", "chembl", activities, "https://www.ebi.ac.uk/chembl/api/data/activity.json"),
        ("CTD chem-gene", "ctd_gene", genes, "https://ctdbase.org/reports/CTD_chem_gene_ixns.tsv.gz"),
        ("CTD chem-disease", "ctd_disease", diseases, "https://ctdbase.org/reports/CTD_chemicals_diseases.tsv.gz"),
        ("PubChem BioAssay", "pubchem", assays, f"{PUG}/compound/cid/{{cid}}/assaysummary/JSON"),
    ]
    output = []
    for compound in master_rows:
        key, cid = compound["inchikey"], compound["pubchem_cid"]
        for source, kind, data, url_template in specs:
            source_url = url_template.format(cas=compound["cas"], cid=cid)
            note = ""
            if kind == "identity":
                status = "resolved" if cid and key else "unresolved"
                count = 1 if status == "resolved" else 0
                source_url = compound["source_url"]
                note = compound["mapping_status"]
            elif not cid or not key:
                status, count = "not_queried_unresolved_mapping", 0
                source_url = compound["source_url"] or compound["aop_source_url"]
                note = compound["mapping_status"]
            elif kind == "chembl":
                count = sum(row["inchikey"] == key for row in activities)
                record = next((row for row in no_chembl if row["inchikey"] == key), None)
                query = status_index.get(("chembl", key))
                if count:
                    status = "records"
                    source_url = next(row["source_url"] for row in activities if row["inchikey"] == key)
                elif record:
                    status, source_url, note = "no_exact_key_match", record["source_url"], record["reason"]
                else:
                    status = (query or {}).get("status", "no_records")
                    source_url = (query or {}).get("source_url", source_url)
                    note = (query or {}).get("details", "")
            elif kind == "ctd_gene" or kind == "ctd_disease":
                count = sum(row["inchikey"] == key for row in data)
                accepted = any(row["inchikey"] == key and row["chemical_id"] and row["mapping_method"] != "no_accepted_identifier_match"
                               and row["mapping_status"] != "identifier_conflict_not_used" for row in mappings)
                query = next((row for row in statuses if row["stage"] == "ctd_file" and row["item"].endswith("chem_gene_ixns.tsv.gz" if kind == "ctd_gene" else "chemicals_diseases.tsv.gz")), None)
                source_url = (query or {}).get("source_url", source_url)
                if not query or query["status"] != "done":
                    status = (query or {}).get("status", "not_queried")
                    note = "CTD bulk query was not completed" if query else "CTD bulk query status is absent"
                else:
                    status = "records" if count else "no_records" if accepted else "no_accepted_identifier_mapping"
                if not count and query and query["status"] == "done":
                    note = "CTD query completed; no matching output rows" if accepted else "No accepted CTD identifier mapping"
            else:
                count = sum(row["inchikey"] == key for row in assays)
                record = next((row for row in no_assays if row["inchikey"] == key), None)
                if count:
                    status = "records"
                    source_url = next(row["source_url"] for row in assays if row["inchikey"] == key)
                elif record:
                    status, source_url, note = "no_assay_summary", record["source_url"], record["reason"]
                else:
                    query = status_index.get(("pubchem", cid))
                    status = (query or {}).get("status", "not_queried")
                    note = (query or {}).get("details", "PubChem query status is absent")
            output.append({"source": source, "stressor_name": compound["substance_name"], "inchikey": key,
                           "status": status, "record_count": count, "source_url": source_url,
                           "retrieved": now(), "note": note})
    with (DATA / "stressor_query_status.csv").open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=QUERY_STATUS_FIELDS)
        writer.writeheader()
        writer.writerows(output)
    print(f"[stressors] query status rows: {len(output)}", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stage", choices=["all", "chembl", "ctd", "pubchem"], default="all")
    parser.add_argument("--retry-failed", action="store_true")
    parser.add_argument("--rebuild-master", action="store_true")
    args = parser.parse_args()
    master_rows = []
    if MASTER.exists():
        with MASTER.open(encoding="utf-8-sig", newline="") as stream:
            master_rows = list(csv.DictReader(stream))
    if args.rebuild_master or len(master_rows) != 7:
        build_master()
    import collect_chembl
    import collect_ctd
    import collect_pubchem
    context = Context(args.retry_failed, master_path=MASTER, prefix="stressor_", include_raw=False, record_metadata=False)
    stages = [("chembl", collect_chembl), ("ctd", collect_ctd), ("pubchem", collect_pubchem)]
    try:
        for name, module in stages:
            if args.stage not in ("all", name):
                continue
            print(f"=== {now()} START stressor {name} ===", flush=True)
            module.run(context)
    finally:
        context.close()
    if args.stage == "all":
        write_query_status()


if __name__ == "__main__":
    main()
