"""Compare active/stressor/MIE protein sets with CTD C10/F03 disease genes/pathways."""
from __future__ import annotations

import csv
import hashlib
import json
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
RESULTS = ROOT / "experiment" / "results"
OUT = RESULTS / "disease_overlap.csv"
SUMMARY = RESULTS / "disease_overlap_summary.md"
AO_SEIZURE = "MESH:D012640"


def read_csv(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        yield from csv.DictReader(f)


def write_csv(path, fields, rows):
    tmp = path.with_suffix(path.suffix + ".part")
    with tmp.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields, extrasaction="raise", lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    tmp.replace(path)


def sha256(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def add_values(acc, field, value):
    for part in filter(None, value.split(";")):
        acc[field].add(part)


def pathway_key(db, pathway_id):
    pid = pathway_id.removeprefix("REACT:")
    if db == "CTD" and pid.startswith("R-HSA-"):
        db = "Reactome"
    return db, pid


def refresh_pathway_overlaps():
    """Refresh only pathway joins in existing results; do not rerun target analysis."""
    disease_paths = list(read_csv(DATA / "disease_gene_pathways.csv"))
    rows = list(read_csv(OUT))
    fields = list(rows[0]) if rows else []
    disease_pathways = {pathway_key(r["pathway_db"], r["pathway_id"]) for r in disease_paths}

    ctd_pathways = defaultdict(set)
    for row in read_csv(DATA / "pathway_ctd_gene_pathways.csv"):
        ctd_pathways[row["gene_symbol"]].add(pathway_key("CTD", row["pathway_id"]))
    wp_pathways = defaultdict(set)
    for row in read_csv(DATA / "pathway_wikipathways.csv"):
        if row.get("organism") == "Homo sapiens":
            wp_pathways[row["gene_symbol"]].add(pathway_key("WikiPathways", row["pathway_id"]))
    reactome_pathways = defaultdict(set)
    for row in read_csv(DATA / "pathway_reactome_uniprot.csv"):
        if row.get("pathway_species") == "Homo sapiens":
            reactome_pathways[row["node_id"]].add(pathway_key("Reactome", row["pathway_id"]))

    detail_types = {"active_compound_summary": "active_compound",
                    "stressor_summary": "stressor",
                    "active_22_total_summary": "active_compound",
                    "stressor_7_total_summary": "stressor",
                    "AOP10_MIE667_total_summary": "AOP10_MIE667_protein"}
    detail_by_type = defaultdict(list)
    sets_by_row = {}
    before = {}
    for index, row in enumerate(rows):
        before[(row["scope_type"], row["scope_id"], row["target_accession"])] = row.get("shared_disease_pathway_count", "")
        if row["scope_type"].endswith("_summary"):
            continue
        symbol, accession = row.get("hgnc_symbol", ""), row.get("target_accession", "")
        target_paths = set(ctd_pathways.get(symbol, ())) | set(wp_pathways.get(symbol, ()))
        target_paths |= reactome_pathways.get(accession, set())
        shared = target_paths & disease_pathways
        row["target_pathway_count"] = str(len(target_paths))
        row["shared_disease_pathway_count"] = str(len(shared))
        row["shared_disease_pathways"] = ";".join(f"{db}:{pid}" for db, pid in sorted(shared))
        row["disease_pathway_count"] = str(len(disease_pathways))
        sets_by_row[index] = (target_paths, shared)
        detail_by_type[row["scope_type"]].append((index, row))

    summary_map = {"active_compound_summary": "active_compound",
                   "stressor_summary": "stressor",
                   "active_22_total_summary": "active_compound",
                   "stressor_7_total_summary": "stressor",
                   "AOP10_MIE667_total_summary": "AOP10_MIE667_protein"}
    summary_before_after = []
    for summary in rows:
        kind = summary["scope_type"]
        if kind not in summary_map:
            continue
        detail_kind = summary_map[kind]
        candidates = detail_by_type.get(detail_kind, [])
        if kind in ("active_compound_summary", "stressor_summary"):
            candidates = [(i, r) for i, r in candidates if r["scope_id"] == summary["scope_id"]]
        target_union, shared_union = set(), set()
        for i, _ in candidates:
            target_set, shared_set = sets_by_row[i]
            target_union.update(target_set)
            shared_union.update(shared_set)
        old = summary.get("shared_disease_pathway_count", "")
        summary["target_pathway_count"] = str(len(target_union))
        summary["shared_disease_pathway_count"] = str(len(shared_union))
        summary["shared_disease_pathways"] = ";".join(f"{db}:{pid}" for db, pid in sorted(shared_union))
        summary["disease_pathway_count"] = str(len(disease_pathways))
        summary_before_after.append((summary["scope_name"], old, len(shared_union)))

    write_csv(OUT, fields, rows)

    # Update only the pathway-count cells and join-count line in the existing report.
    summary_path = SUMMARY
    lines = summary_path.read_text(encoding="utf-8").splitlines()
    summary_rows = {r["scope_name"]: r for r in rows if r["scope_type"].endswith("_summary")}
    summary_rows.update({f"UniProt {r['scope_id']}": r for r in rows if r["scope_type"] == "AOP10_MIE667_protein_summary"})
    set_header = next((i for i, line in enumerate(lines) if line.startswith("| Set | Input nodes |")), None)
    if set_header is not None:
        headers = [x.strip() for x in lines[set_header].strip("|").split("|")]
        pathway_col = headers.index("Shared pathways")
        i = set_header + 2
        while i < len(lines) and lines[i].startswith("|"):
            cells = [x.strip() for x in lines[i].strip("|").split("|")]
            data = summary_rows.get(cells[0])
            if data:
                cells[pathway_col] = data["shared_disease_pathway_count"]
                lines[i] = "| " + " | ".join(cells) + " |"
            i += 1
    mie_header = next((i for i, line in enumerate(lines) if line.startswith("| UniProt | Species |")), None)
    if mie_header is not None:
        headers = [x.strip() for x in lines[mie_header].strip("|").split("|")]
        pathway_col = headers.index("Shared pathways")
        target_map = {r["target_accession"]: r for r in rows if r["scope_type"] == "AOP10_MIE667_protein"}
        i = mie_header + 2
        while i < len(lines) and lines[i].startswith("|"):
            cells = [x.strip() for x in lines[i].strip("|").split("|")]
            accession = cells[0]
            if accession in target_map:
                cells[pathway_col] = target_map[accession]["shared_disease_pathway_count"]
                lines[i] = "| " + " | ".join(cells) + " |"
            i += 1
    join_gene_count = len({(r["gene_id"], r["gene_symbol"]) for r in disease_paths})
    for i, line in enumerate(lines):
        if line.startswith("- Disease-gene-pathway joins:"):
            lines[i] = f"- Disease-gene-pathway joins: {len(disease_paths)} rows across {join_gene_count} genes."
            break
    summary_path.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps({"join_rows": len(disease_paths), "matched_genes": join_gene_count,
                      "summary_pathway_counts_before_after": summary_before_after}, ensure_ascii=False))


def main():
    genes_path = DATA / "disease_genes_direct.csv"
    disease_paths = list(read_csv(DATA / "disease_gene_pathways.csv"))
    scope = list(read_csv(DATA / "disease_scope.csv"))
    disease_by_symbol = {}
    disease_pathways = defaultdict(dict)
    all_disease_genes = set()
    association_rows = 0
    evidence_rows = defaultdict(int)
    gene_timestamps = set()
    gene_releases = set()
    with genes_path.open(encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            gene_timestamps.update(x for x in (row.get("retrieved", ""), row.get("disease_retrieved", "")) if x)
            gene_releases.update(x for x in (row.get("release", ""), row.get("disease_release", "")) if x)
            symbol = row["gene_symbol"].strip()
            if not symbol:
                continue
            agg = disease_by_symbol.setdefault(symbol, {"disease_ids": set(), "disease_names": set(),
                "gene_ids": set(), "seizure": False, "rows": 0, "direct_rows": 0,
                "inferred_rows": 0, "direct_gene_ids": set(), "inferred_gene_ids": set()})
            agg["disease_ids"].add(row["disease_id"])
            if row["disease_name"]:
                agg["disease_names"].add(row["disease_name"])
            if row["gene_id"]:
                agg["gene_ids"].add(row["gene_id"])
            agg["seizure"] |= row["disease_id"] == AO_SEIZURE
            agg["rows"] += 1
            evidence = row.get("evidence_type", "")
            if evidence in ("direct", "inferred"):
                agg[evidence + "_rows"] += 1
                evidence_rows[evidence] += 1
                if row["gene_id"]:
                    agg[evidence + "_gene_ids"].add(row["gene_id"])
            association_rows += 1
            all_disease_genes.add(symbol)
    for row in disease_paths:
        symbol = row["gene_symbol"].strip()
        key = pathway_key(row["pathway_db"], row["pathway_id"])
        disease_pathways[symbol][key] = row
    all_disease_pathways = set().union(*(value.keys() for value in disease_pathways.values())) if disease_pathways else set()

    protein_rows = [r for r in read_csv(DATA / "aop_event_proteins.csv")
                    if r.get("mapping_status") == "mapped" and r.get("taxon_id") == "9606"
                    and r.get("uniprot") and r.get("hgnc_symbol")]
    accession_to_symbols = defaultdict(set)
    symbol_to_accessions = defaultdict(set)
    for row in protein_rows:
        accession_to_symbols[row["uniprot"]].add(row["hgnc_symbol"])
        symbol_to_accessions[row["hgnc_symbol"]].add(row["uniprot"])

    ctd_pathways = defaultdict(set)
    for row in read_csv(DATA / "pathway_ctd_gene_pathways.csv"):
        ctd_pathways[row["gene_symbol"]].add(pathway_key("CTD", row["pathway_id"]))
    wp_pathways = defaultdict(set)
    for row in read_csv(DATA / "pathway_wikipathways.csv"):
        if row.get("organism") == "Homo sapiens":
            wp_pathways[row["gene_symbol"]].add(pathway_key("WikiPathways", row["pathway_id"]))
    reactome_pathways = defaultdict(set)
    for row in read_csv(DATA / "pathway_reactome_uniprot.csv"):
        if row.get("pathway_species") == "Homo sapiens":
            reactome_pathways[row["node_id"]].add(pathway_key("Reactome", row["pathway_id"]))

    # Use only the committed 46-chemical input subset when the large local source is absent.
    chembl_path = DATA / "chembl_activities.csv"
    if not chembl_path.exists():
        chembl_path = DATA / "subset" / "chembl_activities.csv"
    active_rows = list(read_csv(RESULTS / "mie667_membership.csv"))
    active_rows = [r for r in active_rows if r.get("call") == "included"]
    active_keys = {r["inchikey"]: r["substance_name"] for r in active_rows}
    active_targets = defaultdict(set)
    active_species = defaultdict(set)
    for row in read_csv(chembl_path):
        key = row.get("inchikey", "")
        if key not in active_keys:
            continue
        for accession in filter(None, (x.strip() for x in (row.get("target_uniprot") or "").split(";"))):
            active_targets[key].add(accession)
            if row.get("species"):
                active_species[(key, accession)].add(row["species"])

    stressors = list(read_csv(DATA / "stressors_master.csv"))
    stressor_names = {r.get("inchikey") or "UNRESOLVED:" + r.get("ids_code", ""): r["substance_name"] for r in stressors}
    stressor_targets = defaultdict(set)
    stressor_species = defaultdict(set)
    for row in read_csv(DATA / "stressor_chembl_activities.csv"):
        key = row.get("inchikey", "")
        if key not in stressor_names:
            continue
        for accession in filter(None, (x.strip() for x in (row.get("target_uniprot") or "").split(";"))):
            stressor_targets[key].add(accession)
            if row.get("species"):
                stressor_species[(key, accession)].add(row["species"])

    mie = defaultdict(set)
    for row in read_csv(DATA / "aop_event_proteins.csv"):
        if row.get("ke_id") == "667" and row.get("uniprot"):
            mie[row["uniprot"]].add(row.get("species", ""))
    if len(mie) != 12:
        raise AssertionError(f"Expected 12 AOP 10 MIE 667 proteins, found {len(mie)}")

    sources = [
        "https://ctdbase.org/reports/CTD_genes_diseases.tsv.gz",
        "https://ctdbase.org/reports/CTD_diseases.tsv.gz",
        "data/aop_event_proteins.csv",
        str(chembl_path.relative_to(ROOT)).replace("\\", "/"),
        "data/stressor_chembl_activities.csv",
        "data/pathway_ctd_gene_pathways.csv", "data/pathway_wikipathways.csv", "data/pathway_reactome_uniprot.csv",
    ]
    timestamps = sorted(gene_timestamps)
    timestamps += sorted({x for row in disease_paths for x in row.get("retrieved", "").split(";") if x})
    releases = sorted(gene_releases)
    releases += sorted({x for row in disease_paths for x in row.get("release", "").split(";") if x})
    hashes = {sha256(genes_path), sha256(DATA / "disease_scope.csv"),
              sha256(DATA / "disease_gene_pathways.csv"), sha256(DATA / "aop_event_proteins.csv"),
              sha256(chembl_path), sha256(DATA / "stressor_chembl_activities.csv"),
              sha256(DATA / "stressors_master.csv"), sha256(RESULTS / "mie667_membership.csv"),
              sha256(DATA / "pathway_ctd_gene_pathways.csv"), sha256(DATA / "pathway_wikipathways.csv"),
              sha256(DATA / "pathway_reactome_uniprot.csv")}
    base_meta = {"db": "CTD;ChEMBL;AOP-Wiki;Reactome;WikiPathways",
                 "source_url": ";".join(sources), "retrieved": ";".join(timestamps),
                 "release": ";".join(releases) + ";not_versioned", "source_sha256": ";".join(sorted(hashes))}

    fields = ["scope_type", "scope_id", "scope_name", "target_accession", "target_species", "target_mapping_status",
              "hgnc_symbol", "disease_gene_status", "disease_gene_ids", "disease_ids", "disease_names",
              "disease_association_rows", "direct_association_rows", "inferred_association_rows",
              "direct_gene_count", "inferred_gene_count", "aop10_ao_seizure_associated", "target_pathway_count",
              "shared_disease_pathway_count", "shared_disease_pathways", "target_count", "mapped_target_count",
              "mapping_failed_target_count", "input_node_count", "disease_gene_count", "disease_count", "disease_pathway_count",
              "db", "source_url", "retrieved", "release", "source_sha256"]
    rows = []
    summaries = []

    def make_target(scope_type, scope_id, scope_name, accession, species):
        symbols = sorted(accession_to_symbols.get(accession, ()))
        symbol = symbols[0] if len(symbols) == 1 else ""
        mapping = "mapped" if symbol else "mapping_failed"
        related = disease_by_symbol.get(symbol, {}) if symbol else {}
        status = "mapping_failed" if not symbol else "mapped" if related else "no_results"
        dids = sorted(related.get("disease_ids", ()))
        dnames = sorted(related.get("disease_names", ()))
        geneids = sorted(related.get("gene_ids", ()))
        pathsets = set()
        if symbol:
            pathsets.update(ctd_pathways[symbol]); pathsets.update(wp_pathways[symbol])
        pathsets.update(reactome_pathways[accession])
        shared = pathsets & all_disease_pathways
        target_pathways = sorted(pathsets)
        shared = sorted(shared)
        seizure = related.get("seizure", False)
        return {"scope_type": scope_type, "scope_id": scope_id, "scope_name": scope_name,
                "target_accession": accession, "target_species": ";".join(sorted(species)),
                "target_mapping_status": mapping, "hgnc_symbol": symbol, "disease_gene_status": status,
                "disease_gene_ids": ";".join(geneids), "disease_ids": ";".join(dids),
                "disease_names": ";".join(dnames), "disease_association_rows": related.get("rows", 0),
                "direct_association_rows": related.get("direct_rows", 0),
                "inferred_association_rows": related.get("inferred_rows", 0),
                "direct_gene_count": len(related.get("direct_gene_ids", ())),
                "inferred_gene_count": len(related.get("inferred_gene_ids", ())),
                "aop10_ao_seizure_associated": "yes" if seizure else "no",
                "target_pathway_count": len(target_pathways), "shared_disease_pathway_count": len(shared),
                "shared_disease_pathways": ";".join(f"{db}:{pid}" for db, pid in shared),
                "_pathsets": pathsets, "_symbol": symbol, "_disease_ids": set(dids), "_gene_ids": set(geneids),
                "_target": accession, "_mapping_failed": not bool(symbol), "_gene_match": bool(related),
                "_seizure": seizure}

    groups = []
    all_active = sorted({a for values in active_targets.values() for a in values})
    groups.append(("active_22_total", "ALL", "22 active compounds",
                   [(a, set().union(*(active_species[(k, a)] for k in active_targets if a in active_targets[k]))) for a in all_active]))
    for key, name in sorted(active_keys.items(), key=lambda x: x[1].casefold()):
        groups.append(("active_compound", key, name,
                       [(a, active_species[(key, a)]) for a in sorted(active_targets[key])]))
    all_stressor = sorted({a for values in stressor_targets.values() for a in values})
    groups.append(("stressor_7_total", "ALL", "7 AOP 10 stressors",
                   [(a, set().union(*(stressor_species[(k, a)] for k in stressor_targets if a in stressor_targets[k]))) for a in all_stressor]))
    for key, name in sorted(stressor_names.items(), key=lambda x: x[1].casefold()):
        groups.append(("stressor", key, name, [(a, stressor_species[(key, a)]) for a in sorted(stressor_targets[key])]))
    groups.append(("AOP10_MIE667_total", "667", "AOP 10 MIE 667 (12 UniProt)",
                   [(a, species) for a, species in sorted(mie.items())]))
    groups.extend(("AOP10_MIE667_protein", a, ";".join(sorted(s for s in species if s)) or "species unavailable",
                   [(a, species)]) for a, species in sorted(mie.items()))

    for scope_type, scope_id, scope_name, targets in groups:
        target_rows = [make_target(scope_type, scope_id, scope_name, accession, species) for accession, species in targets]
        if not target_rows:
            # Empty target sets remain explicit with a zero-count summary row.
            target_rows = []
        for tr in target_rows:
            out = {k: v for k, v in tr.items() if not k.startswith("_")}
            out.update({"target_count": "", "mapped_target_count": "", "mapping_failed_target_count": "",
                        "disease_gene_count": "", "disease_count": "", "disease_pathway_count": "", **base_meta})
            rows.append(out)
        target_set = {tr["_target"] for tr in target_rows}
        mapped = {tr["_target"] for tr in target_rows if not tr["_mapping_failed"]}
        genes_hit = set().union(*(tr["_gene_ids"] for tr in target_rows)) if target_rows else set()
        disease_hit = set().union(*(tr["_disease_ids"] for tr in target_rows)) if target_rows else set()
        path_hit = set().union(*(tr["_pathsets"] for tr in target_rows)) if target_rows else set()
        disease_path_hit = all_disease_pathways
        shared_path = path_hit & disease_path_hit
        summary = {"scope_type": scope_type + "_summary", "scope_id": scope_id, "scope_name": scope_name,
                   "target_accession": "", "target_species": "", "target_mapping_status": "aggregate",
                   "hgnc_symbol": "", "disease_gene_status": "aggregate", "disease_gene_ids": "",
                   "disease_ids": ";".join(sorted(disease_hit)), "disease_names": "",
                   "disease_association_rows": sum(int(tr["disease_association_rows"]) for tr in target_rows),
                   "direct_association_rows": sum(int(tr["direct_association_rows"]) for tr in target_rows),
                   "inferred_association_rows": sum(int(tr["inferred_association_rows"]) for tr in target_rows),
                   "direct_gene_count": len(set().union(*(set().union(*(disease_by_symbol.get(sym, {}).get("direct_gene_ids", set()) for sym in accession_to_symbols.get(tr["target_accession"], ()))) for tr in target_rows))) if target_rows else 0,
                   "inferred_gene_count": len(set().union(*(set().union(*(disease_by_symbol.get(sym, {}).get("inferred_gene_ids", set()) for sym in accession_to_symbols.get(tr["target_accession"], ()))) for tr in target_rows))) if target_rows else 0,
                   "aop10_ao_seizure_associated": "yes" if any(tr["_seizure"] for tr in target_rows) else "no",
                   "target_pathway_count": len(path_hit), "shared_disease_pathway_count": len(shared_path),
                   "shared_disease_pathways": ";".join(f"{db}:{pid}" for db, pid in sorted(shared_path)),
                   "target_count": len(target_set), "mapped_target_count": len(mapped),
                   "mapping_failed_target_count": len(target_set - mapped),
                   "input_node_count": (22 if scope_type == "active_22_total" else 7 if scope_type == "stressor_7_total" else
                                        12 if scope_type == "AOP10_MIE667_total" else 1),
                   "disease_gene_count": len(genes_hit),
                   "disease_count": len(disease_hit), "disease_pathway_count": len(disease_path_hit), **base_meta}
        rows.append(summary)
        summaries.append(summary)

    write_csv(OUT, fields, rows)
    n_scope = len(scope)
    buckets = {s: sum(r.get("status") == s for r in read_csv(DATA / "disease_collection_status.csv"))
               for s in ("mapped", "mapping_failed", "no_results")}
    status_label = (f"mapped {buckets['mapped']}, mapping failed {buckets['mapping_failed']}, no results {buckets['no_results']}"
                    if sum(buckets.values()) == n_scope else "status accounting unavailable (collection status file is incomplete)")
    mie_result = [r for r in rows if r["scope_type"] == "AOP10_MIE667_protein"]
    if len(mie_result) != 12:
        raise AssertionError(f"Expected 12 per-protein disease result rows; got {len(mie_result)}")
    lines = ["# Disease-based gene and pathway overlap", "",
             "Disease scope uses CTD MeSH tree numbers under C10 and F03 only. Disease-gene evidence retains CTD direct/inferred labels. Pathway joins use only the already-collected CTD, WikiPathways, and Reactome tables. Reactome gene joins use exact HGNC symbols in the existing mapped AOP-UniProt table; no additional identifier service was queried.", "",
             f"- Scoped diseases: {n_scope} ({status_label}).",
             f"- Project-scoped disease-gene associations: {association_rows} rows; distinct genes: {len(all_disease_genes)} symbols; direct rows {evidence_rows['direct']}, inferred rows {evidence_rows['inferred']}.",
             f"- Disease-gene-pathway joins: {len(disease_paths)} rows.",
             "- AOP 10 AO is `Epileptic seizure`; the corresponding MeSH Seizures descriptor (`MESH:D012640`) is flagged separately.", "",
             "## Set-level comparison", "",
              "| Set | Input nodes | Targets | Mapped | Mapping failures | Disease genes hit | Diseases hit | Direct genes | Inferred genes | Direct rows | Inferred rows | Shared pathways | Seizure |",
              "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|"]
    for row in summaries:
        lines.append(f"| {row['scope_name']} | {row['input_node_count']} | {row['target_count']} | {row['mapped_target_count']} | {row['mapping_failed_target_count']} | {row['disease_gene_count']} | {row['disease_count']} | {row['direct_gene_count']} | {row['inferred_gene_count']} | {row['direct_association_rows']} | {row['inferred_association_rows']} | {row['shared_disease_pathway_count']} | {row['aop10_ao_seizure_associated']} |")
    lines += ["", "## AOP 10 MIE 667 UniProt results", "",
              "| UniProt | Symbol | Mapping | Disease genes | Disease names | Direct rows | Inferred rows | AO seizure | Shared disease pathways |",
              "|---|---|---|---|---|---:|---:|---|---:|"]
    for row in mie_result:
        lines.append(f"| {row['target_accession']} | {row['hgnc_symbol']} | {row['disease_gene_status']} | {row['disease_gene_ids']} | {row['disease_names']} | {row['direct_association_rows']} | {row['inferred_association_rows']} | {row['aop10_ao_seizure_associated']} | {row['shared_disease_pathway_count']} |")
    lines += ["", "Counts summarize existing database records and exact identifier joins. They do not establish that a chemical causes, prevents, or treats a disease.", ""]
    SUMMARY.write_text("\n".join(lines), encoding="utf-8", newline="\n")
    print("\n".join(lines[5:]))


if __name__ == "__main__":
    if sys.argv[1:] == ["--refresh-pathways-only"]:
        refresh_pathway_overlaps()
    else:
        main()
