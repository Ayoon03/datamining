from __future__ import annotations
import csv
import json
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
RESULTS = ROOT / "experiment" / "results"
ACTIVE_CTD = DATA / "subset" / "ctd_chem_gene.csv"
STRESSOR_CTD = DATA / "stressor_ctd_chem_gene.csv"
PAIR_INPUT = RESULTS / "aop10_stressor_incb_cross_pairs.csv"
METABOLISM_INPUT = RESULTS / "metabolism_overlap.csv"
OUT = RESULTS / "cross_pair_gene_overlap.csv"
SUMMARY = RESULTS / "cross_pair_gene_overlap_summary.md"
DIRECT_DISEASE_GENES = DATA / "disease_genes_direct.csv"
AOP10_AO_DISEASE_ID = "MESH:D012640"


def rows(path: Path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        yield from csv.DictReader(f)


def norm_name(value: str) -> str:
    return " ".join((value or "").casefold().split())


def load_index(path: Path):
    by_key: dict[str, list[dict[str, str]]] = defaultdict(list)
    by_name: dict[str, list[dict[str, str]]] = defaultdict(list)
    all_rows = list(rows(path))
    for row in all_rows:
        if row.get("inchikey", "").strip():
            by_key[row["inchikey"].strip()].append(row)
        if norm_name(row.get("chemical_name", "")):
            by_name[norm_name(row["chemical_name"])].append(row)
    return all_rows, by_key, by_name


def find_rows(key: str, name: str, by_key, by_name):
    found = by_key.get((key or "").strip()) if key else None
    if found:
        return found, "inchikey"
    found = by_name.get(norm_name(name), [])
    if found:
        return found, "chemical_name_exact"
    return [], "not_found"


def chemical_genes(key: str, name: str, by_key, by_name):
    found, method = find_rows(key, name, by_key, by_name)
    by_gene: dict[str, list[dict[str, str]]] = defaultdict(list)
    for row in found:
        gene_id = row.get("gene_id", "").strip()
        if gene_id:
            by_gene[gene_id].append(row)
    return by_gene, method, len(found)


def unique_values(records, field):
    return sorted({r.get(field, "").strip() for r in records if r.get(field, "").strip()})


def augment_existing_pairs_with_disease_genes():
    """Join direct disease labels onto the already-generated 154 pair rows only."""
    diseases_by_gene = defaultdict(set)
    symbols_by_gene = defaultdict(set)
    seizure_diseases_by_gene = defaultdict(set)
    direct_rows = list(rows(DIRECT_DISEASE_GENES))
    for row in direct_rows:
        gene_id = row.get("gene_id", "").strip()
        if not gene_id:
            continue
        symbol = row.get("gene_symbol", "").strip()
        disease_name = row.get("disease_name", "").strip()
        if symbol:
            symbols_by_gene[gene_id].add(symbol)
        if disease_name:
            diseases_by_gene[gene_id].add(disease_name)
            if row.get("disease_id", "").strip() == AOP10_AO_DISEASE_ID:
                seizure_diseases_by_gene[gene_id].add(disease_name)
    if len(diseases_by_gene) != 537:
        raise AssertionError(f"Expected 537 direct disease-associated GeneIDs; got {len(diseases_by_gene)}")

    pair_rows = list(rows(OUT))
    if len(pair_rows) != 154:
        raise AssertionError(f"Expected 154 existing pair rows; got {len(pair_rows)}")
    added_fields = [
        "shared_neuropsych_gene_count", "shared_neuropsych_gene_ids",
        "shared_neuropsych_gene_symbols", "shared_neuropsych_disease_names",
        "shared_neuropsych_gene_disease_json", "shared_aop10_ao_seizure_gene_count",
        "shared_aop10_ao_seizure_gene_ids", "shared_aop10_ao_seizure_gene_symbols",
        "shared_aop10_ao_seizure_disease_names",
    ]
    for row in pair_rows:
        shared_ids = {gene_id.strip() for gene_id in row.get("shared_gene_ids", "").split(";") if gene_id.strip()}
        disease_gene_ids = sorted(shared_ids & diseases_by_gene.keys())
        seizure_gene_ids = sorted(shared_ids & seizure_diseases_by_gene.keys())
        details = [{
            "gene_id": gene_id,
            "gene_symbols": sorted(symbols_by_gene[gene_id]),
            "disease_names": sorted(diseases_by_gene[gene_id]),
            "aop10_ao_seizure_disease_names": sorted(seizure_diseases_by_gene[gene_id]),
        } for gene_id in disease_gene_ids]
        row.update({
            "shared_neuropsych_gene_count": len(disease_gene_ids),
            "shared_neuropsych_gene_ids": ";".join(disease_gene_ids),
            "shared_neuropsych_gene_symbols": ";".join(sorted({s for gid in disease_gene_ids for s in symbols_by_gene[gid]})),
            "shared_neuropsych_disease_names": ";".join(sorted({d for gid in disease_gene_ids for d in diseases_by_gene[gid]})),
            "shared_neuropsych_gene_disease_json": json.dumps(details, ensure_ascii=False, separators=(",", ":")),
            "shared_aop10_ao_seizure_gene_count": len(seizure_gene_ids),
            "shared_aop10_ao_seizure_gene_ids": ";".join(seizure_gene_ids),
            "shared_aop10_ao_seizure_gene_symbols": ";".join(sorted({s for gid in seizure_gene_ids for s in symbols_by_gene[gid]})),
            "shared_aop10_ao_seizure_disease_names": ";".join(sorted({d for gid in seizure_gene_ids for d in seizure_diseases_by_gene[gid]})),
        })

    fields = list(pair_rows[0])
    for field in added_fields:
        if field not in fields:
            fields.append(field)
    with OUT.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(pair_rows)

    annotated = [r for r in pair_rows if int(r["shared_neuropsych_gene_count"]) > 0]
    seizure_annotated = [r for r in pair_rows if int(r["shared_aop10_ao_seizure_gene_count"]) > 0]
    disease_gene_hits = sum(int(r["shared_neuropsych_gene_count"]) for r in pair_rows)
    seizure_gene_hits = sum(int(r["shared_aop10_ao_seizure_gene_count"]) for r in pair_rows)
    summary = SUMMARY.read_text(encoding="utf-8")
    section = [
        "## Direct neuropsychiatric disease-gene overlap", "",
        "- Direct CTD disease associations come from the project's MeSH C10/F03 scope; disease names are carried from the existing direct-association CSV.",
        f"- Exact GeneID intersection with `disease_genes_direct.csv` (1,639 rows; 537 unique genes) annotates {len(annotated)} of 154 existing pairs, with {disease_gene_hits} pair–gene hits.",
        f"- AOP 10 AO seizure (`{AOP10_AO_DISEASE_ID}`, Seizures) is shown separately: {len(seizure_annotated)} pairs and {seizure_gene_hits} pair–gene hits.",
        "- The CSV lists shared IDs, symbols, disease names, and per-gene details; the seizure-specific columns identify only direct records for the AO-linked MeSH term.",
        "- A missing disease annotation is not evidence of no disease relation. Coverage is limited both by the interrupted A2M–MDK alphabetic collection span and by the CTD pathway GeneID-to-symbol crosswalk: only 537 direct genes are represented, and genes absent from that crosswalk (including BDNF) were excluded. BDNF, APOE, and CYP3A4 lie within the alphabetic span but are absent; SCN1A, SLC6A4, OPRM1, SNCA, and PSEN1 lie beyond it. Do not rank combinations by these counts.", "",
    ]
    marker = "## Direct neuropsychiatric disease-gene overlap"
    limits = "## Limits"
    if limits not in summary:
        raise ValueError("Summary has no Limits section for the disease-annotation summary")
    head = summary.split(marker, 1)[0] if marker in summary else summary.split(limits, 1)[0]
    tail = limits + summary.split(limits, 1)[1]
    summary = head.rstrip() + "\n\n" + "\n".join(section) + tail
    SUMMARY.write_text(summary, encoding="utf-8", newline="\n")
    print({"pairs": len(pair_rows), "direct_disease_genes": len(diseases_by_gene),
           "pairs_with_neuropsych_disease_gene": len(annotated), "pair_gene_hits": disease_gene_hits,
           "pairs_with_ao_seizure_gene": len(seizure_annotated), "ao_seizure_pair_gene_hits": seizure_gene_hits})


def main():
    active_rows, active_by_key, active_by_name = load_index(ACTIVE_CTD)
    stress_rows, stress_by_key, stress_by_name = load_index(STRESSOR_CTD)
    pairs = list(rows(PAIR_INPUT))
    if len(pairs) != 154:
        raise AssertionError(f"Expected 154 cross-group pairs; found {len(pairs)}")

    metabolism = {}
    for row in rows(METABOLISM_INPUT):
        if row.get("record_type") == "cross_group_pair":
            metabolism[(norm_name(row["substance_a"]), norm_name(row["substance_b"]))] = row

    active_cache = {}
    stress_cache = {}
    output = []
    for pair in pairs:
        akey, aname = pair["incb_inchikey"], pair["incb_name"]
        skey, sname = pair["stressor_inchikey"], pair["stressor_name"]
        active_cache_key = akey or "NAME:" + norm_name(aname)
        stress_cache_key = skey or "NAME:" + norm_name(sname)
        if active_cache_key not in active_cache:
            active_cache[active_cache_key] = chemical_genes(akey, aname, active_by_key, active_by_name)
        if stress_cache_key not in stress_cache:
            stress_cache[stress_cache_key] = chemical_genes(skey, sname, stress_by_key, stress_by_name)
        a_genes, a_match, a_record_count = active_cache[active_cache_key]
        s_genes, s_match, s_record_count = stress_cache[stress_cache_key]
        ag, sg = set(a_genes), set(s_genes)
        shared = sorted(ag & sg)
        union_n = len(ag | sg)

        same_species, different_species, different_species_only, species_unresolved = [], [], [], []
        details = []
        all_a_records, all_s_records = [], []
        for gene_id in shared:
            ar, sr = a_genes[gene_id], s_genes[gene_id]
            a_species, s_species = set(unique_values(ar, "organism")), set(unique_values(sr, "organism"))
            common = sorted(a_species & s_species)
            has_different_species_records = bool(a_species and s_species and (a_species - s_species or s_species - a_species))
            if has_different_species_records:
                different_species.append(gene_id)
            if common:
                same_species.append(gene_id)
                status = "same_species_recorded"
            elif a_species and s_species:
                different_species_only.append(gene_id)
                status = "different_species_only"
            else:
                species_unresolved.append(gene_id)
                status = "species_unresolved"
            all_a_records.extend(ar)
            all_s_records.extend(sr)
            details.append({
                "gene_id": gene_id,
                "gene_names_active": unique_values(ar, "gene_name"),
                "gene_names_stressor": unique_values(sr, "gene_name"),
                "organisms_active": sorted(a_species),
                "organisms_stressor": sorted(s_species),
                "shared_organisms": common,
                "species_status": status,
                "interaction_types_active": unique_values(ar, "interaction_type"),
                "interaction_types_stressor": unique_values(sr, "interaction_type"),
                "interaction_records_active": [
                    {"organism": r.get("organism", ""), "interaction_type": r.get("interaction_type", "")}
                    for r in ar
                ],
                "interaction_records_stressor": [
                    {"organism": r.get("organism", ""), "interaction_type": r.get("interaction_type", "")}
                    for r in sr
                ],
            })

        key = (norm_name(aname), norm_name(sname))
        met = metabolism.get(key, {})
        mie_symbols = sorted(set(filter(None, pair.get("shared_active_mie_uniprot", "").split(";"))))
        # Keep the input pair order and include the pre-existing MIE and metabolism axes.
        output.append({
            "stressor_name": sname,
            "stressor_inchikey": skey,
            "incb_name": aname,
            "incb_inchikey": akey,
            "active_ctd_match_method": a_match,
            "stressor_ctd_match_method": s_match,
            "active_ctd_records": a_record_count,
            "stressor_ctd_records": s_record_count,
            "active_unique_gene_ids": len(ag),
            "stressor_unique_gene_ids": len(sg),
            "shared_gene_id_count": len(shared),
            "shared_gene_ids": ";".join(shared),
            "shared_gene_names": ";".join(sorted({n for d in details for n in d["gene_names_active"] + d["gene_names_stressor"]})),
            "gene_jaccard": round(len(shared) / union_n, 4) if union_n else "",
            "jaccard_defined": "yes" if union_n else "no_both_gene_sets_empty",
            "shared_gene_ids_same_species": ";".join(same_species),
            "shared_gene_ids_different_species": ";".join(different_species),
            "shared_gene_ids_different_species_only": ";".join(different_species_only),
            "shared_gene_ids_species_unresolved": ";".join(species_unresolved),
            "shared_gene_organisms_active": ";".join(unique_values(all_a_records, "organism")),
            "shared_gene_organisms_stressor": ";".join(unique_values(all_s_records, "organism")),
            "shared_gene_interaction_types_active": ";".join(unique_values(all_a_records, "interaction_type")),
            "shared_gene_interaction_types_stressor": ";".join(unique_values(all_s_records, "interaction_type")),
            "shared_gene_details_json": json.dumps(details, ensure_ascii=False, separators=(",", ":")),
            "shared_mie_uniprot_count": len(mie_symbols),
            "shared_mie_uniprot": ";".join(mie_symbols),
            "shared_metabolism_enzyme_count": int(met.get("shared_enzyme_count") or 0),
            "shared_metabolism_cyp": met.get("shared_cyp_symbols", ""),
            "shared_metabolism_ugt": met.get("shared_ugt_symbols", ""),
            "shared_metabolism_same_species": met.get("shared_same_species_symbols", ""),
            "shared_metabolism_same_species_count": int(met.get("shared_same_species_count") or 0),
        })

    fields = list(output[0])
    with OUT.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(output)

    shared_pairs = [r for r in output if int(r["shared_gene_id_count"]) > 0]
    same_species_pairs = [r for r in output if r["shared_gene_ids_same_species"]]
    mismatch_pairs = [r for r in output if r["shared_gene_ids_different_species_only"]]
    differing_species_pairs = [r for r in output if r["shared_gene_ids_different_species"]]
    mie_pairs = [r for r in output if int(r["shared_mie_uniprot_count"]) > 0]
    metabolism_pairs = [r for r in output if int(r["shared_metabolism_enzyme_count"]) > 0]
    both_empty = sum(r["jaccard_defined"] != "yes" for r in output)
    top = sorted(shared_pairs, key=lambda r: (-int(r["shared_gene_id_count"]), r["stressor_name"], r["incb_name"]))[:10]
    stressor_gene_sizes = {}
    for pair in pairs:
        cache_key = pair["stressor_inchikey"] or "NAME:" + norm_name(pair["stressor_name"])
        genes = stress_cache[cache_key][0]
        stressor_gene_sizes[pair["stressor_name"]] = max(
            stressor_gene_sizes.get(pair["stressor_name"], 0), len(genes)
        )

    lines = [
        "# Cross-group CTD gene overlap", "",
        "This comparison uses only the existing CTD chemical-gene CSVs. A shared `gene_id` is a database-record overlap, not evidence that either chemical changes that gene in the same way or has a net joint effect.", "",
        "## Coverage and method", "",
        f"- Evaluated pairs: {len(output)} (seven stressors × 22 INCB substances). Active CTD input: {len(active_rows):,} rows; stressor CTD input: {len(stress_rows):,} rows.",
        f"- Largest stressor gene sets in the existing CTD extract: Endosulfan {stressor_gene_sizes.get('Endosulfan', 0):,}; Fipronil {stressor_gene_sizes.get('Fipronil', 0):,} unique gene IDs. These reflect database study coverage.",
        f"- Pairs with at least one shared CTD `gene_id`: {len(shared_pairs)}; with a shared gene and at least one explicit matching organism: {len(same_species_pairs)}; with at least one shared ID recorded across differing organisms: {len(differing_species_pairs)} (different organisms only: {len(mismatch_pairs)}).",
        f"- Gene Jaccard is `|shared gene_id| / |union gene_id|`, using all CTD-associated gene IDs for each chemical. For {both_empty} pairs with both gene sets empty it is left blank (undefined).",
        "- Compound matching uses exact InChIKey first, then exact case-insensitive chemical name. Match method, source row counts, and shared-gene metadata are included in the CSV.",
        "- `shared_gene_details_json` retains each shared ID's gene names and record-level CTD `organism`/`interaction_type` values separately for active and stressor records. Species lists are not collapsed into inferred orthology.", "",
        "## Three comparison axes", "",
        f"- MIE 667 active UniProt sharing: {len(mie_pairs)} pairs (existing saved cross-pair result).",
        f"- CYP/UGT metabolism-record sharing: {len(metabolism_pairs)} pairs (existing metabolism overlap result).",
        f"- Broad CTD gene-ID sharing: {len(shared_pairs)} pairs.",
        "- These are distinct measurements with different source and scope; gene counts reflect recorded study coverage, not interaction magnitude. CTD records alone do not establish interaction direction or size.", "",
        "## Largest recorded gene-ID overlaps", "",
        "The following rows are descriptive database-record counts only and must not be used to rank mixture combinations.", "",
        "| Stressor | INCB substance | Shared gene IDs | Jaccard | Same-organism shared IDs | Different-organism-only IDs | MIE proteins | CYP/UGT enzymes |",
        "|---|---|---:|---:|---:|---:|---:|---:|",
    ]
    for r in top:
        lines.append(f"| {r['stressor_name']} | {r['incb_name']} | {r['shared_gene_id_count']} | {r['gene_jaccard']} | {len(r['shared_gene_ids_same_species'].split(';')) if r['shared_gene_ids_same_species'] else 0} | {len(r['shared_gene_ids_different_species_only'].split(';')) if r['shared_gene_ids_different_species_only'] else 0} | {r['shared_mie_uniprot_count']} | {r['shared_metabolism_enzyme_count']} |")
    lines += ["", "## Limits", "", "CTD relationship records may describe expression, activity, reaction, cotreatment, or other associations. This analysis preserves recorded relation types and organisms; it does not infer causal direction, effect size, dose, concentration, clinical consequence, or toxicity. A missing shared ID means no overlap was found in these selected files, not that no biological relationship exists.", ""]
    SUMMARY.write_text("\n".join(lines), encoding="utf-8", newline="\n")
    print({
        "pairs": len(output),
        "pairs_with_shared_gene_ids": len(shared_pairs),
        "pairs_with_same_species_shared_gene": len(same_species_pairs),
        "pairs_with_different_species_only": len(mismatch_pairs),
        "csv_bytes": OUT.stat().st_size,
    })
    augment_existing_pairs_with_disease_genes()


if __name__ == "__main__":
    import sys
    if sys.argv[1:] == ["--augment-disease"]:
        augment_existing_pairs_with_disease_genes()
    else:
        main()
