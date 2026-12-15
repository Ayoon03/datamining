"""Summarize AOP 10 stressors and enumerate their 7 x 22 cross-group pairs."""
import csv
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
RESULTS = ROOT / "experiment" / "results"
CONC = {"IC50", "KI", "KD", "EC50", "AC50", "GI50", "XC50", "ED50", "CC50", "POTENCY", "KB"}
PCT = ("INH", "ACTIVITY", "EFFICACY", "CONTROL", "RESIDUAL")
DEAD = ("not active", "inactive", "inconclusive", "not determined", "no activity")


def rows(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        yield from csv.DictReader(stream)


def activity_call(row):
    if (row.get("pchembl") or "").strip():
        return "active"
    comment = ((row.get("activity_comment") or "") + " " + (row.get("data_validity_comment") or "")).lower()
    if any(term in comment for term in DEAD):
        return "inactive"
    measure = (row.get("standard_measure") or row.get("measure") or "").upper()
    relation = (row.get("standard_relation") or row.get("relation") or "").strip()
    value = row.get("standard_value") or row.get("value") or ""
    base = measure.split()[0] if measure else ""
    if base in CONC:
        if relation in (">", ">="):
            return "inactive"
        return "active" if value else "unknown"
    if any(term in measure for term in PCT):
        return "active" if value else "unknown"
    return "unknown"


def write_csv(path, fields, data):
    with path.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(data)


def main():
    RESULTS.mkdir(parents=True, exist_ok=True)
    aop = list(rows(DATA / "aop_events.csv"))
    mie = next(row for row in aop if row["aop_id"] == "10" and row["ke_id"] == "667")
    mie_proteins = {value.strip() for value in mie["uniprot"].split(";") if value.strip()}
    master = list(rows(DATA / "stressors_master.csv"))
    activities = list(rows(DATA / "stressor_chembl_activities.csv"))
    ctd_gene = list(rows(DATA / "stressor_ctd_chem_gene.csv"))
    membership = [row for row in rows(RESULTS / "mie667_membership.csv") if row["call"] == "included"]
    if len(master) != 7 or len(membership) != 22:
        raise ValueError(f"Expected 7 stressors and 22 included INCB substances, got {len(master)} and {len(membership)}")

    summary = []
    stressor_active_mie = {}
    for stressor in master:
        key = stressor["inchikey"]
        chem_rows = [row for row in activities if key and row["inchikey"] == key]
        active_rows = [row for row in chem_rows if activity_call(row) == "active"]
        matched_rows = [row for row in chem_rows
                        if set(filter(None, row["target_uniprot"].split(";"))) & mie_proteins]
        matched_proteins = sorted({accession.strip() for row in matched_rows
                                   for accession in row["target_uniprot"].split(";")
                                   if accession.strip() in mie_proteins})
        species = sorted({row["species"] for row in matched_rows if row["species"]})
        observed_species = sorted({row["species"] for row in chem_rows if row["species"]})
        stressor_active_mie[key] = {accession.strip() for row in active_rows
                                    for accession in row["target_uniprot"].split(";")
                                    if accession.strip() in mie_proteins}
        summary.append({
            "stressor_name": stressor["substance_name"], "cas": stressor["cas"],
            "pubchem_cid": stressor["pubchem_cid"], "inchikey": key,
            "mapping_status": stressor["mapping_status"], "chembl_active_rows": len(active_rows),
            "ctd_chem_gene_rows": sum(1 for row in ctd_gene if key and row["inchikey"] == key),
            "gabaa_mie_uniprot_match": "yes" if matched_proteins else "no",
            "matched_uniprot": ";".join(matched_proteins), "matched_species": ";".join(species),
            "observed_species": ";".join(observed_species),
            "source_url": stressor["source_url"], "retrieved": stressor["retrieved"],
        })

    pairs = []
    for stressor in master:
        stressor_key = stressor["inchikey"]
        for substance in membership:
            incb_proteins = {value.strip() for value in substance["active_proteins"].split(";") if value.strip()}
            shared = sorted(stressor_active_mie.get(stressor_key, set()) & incb_proteins)
            pairs.append({
                "stressor_name": stressor["substance_name"], "stressor_inchikey": stressor_key,
                "stressor_mapping_status": stressor["mapping_status"],
                "incb_name": substance["substance_name"], "incb_inchikey": substance["inchikey"],
                "stressor_active_mie_uniprot": ";".join(sorted(stressor_active_mie.get(stressor_key, set()))),
                "incb_active_mie_uniprot": substance["active_proteins"],
                "shared_active_mie_uniprot": ";".join(shared), "n_shared_active_mie_uniprot": len(shared),
                "source_url": stressor["source_url"], "retrieved": stressor["retrieved"],
            })
    if len(pairs) != 154:
        raise AssertionError(f"Expected 7 x 22 = 154 pairs, got {len(pairs)}")

    summary_fields = list(summary[0])
    pair_fields = list(pairs[0])
    write_csv(RESULTS / "stressor_summary.csv", summary_fields, summary)
    write_csv(RESULTS / "aop10_stressor_incb_cross_pairs.csv", pair_fields, pairs)
    generated = datetime.now().astimezone().isoformat(timespec="seconds")
    lines = ["# AOP 10 stressor collection summary", "", f"Generated: {generated}", "",
             "Active rows use the same activity calling rules as `02_build_network.py`.",
             "UniProt match means an observed ChEMBL activity row contains an accession listed for AOP 10 KE 667; species are from the ChEMBL activity target organism.",
             "The 154 rows enumerate all seven stressors against the 22 included INCB substances; shared accessions require active records on both sides.", "",
             "| Stressor | ChEMBL active rows | CTD chem-gene rows | GABA-A UniProt match | Matched species | Other recorded target species |",
             "|---|---:|---:|---|---|---|"]
    for row in summary:
        lines.append(f"| {row['stressor_name']} | {row['chembl_active_rows']} | {row['ctd_chem_gene_rows']} | "
                     f"{row['gabaa_mie_uniprot_match']} ({row['matched_uniprot'] or '—'}) | {row['matched_species'] or '—'} | "
                     f"{row['observed_species'] or '—'} |")
    lines += ["", "Cross-group pairs: 154 (7 × 22).", "", "Files: `stressor_summary.csv`, `aop10_stressor_incb_cross_pairs.csv`.", ""]
    (RESULTS / "stressor_summary.md").write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines[7:-4]))
    print("\nCross-group pairs:", len(pairs))


if __name__ == "__main__":
    main()
