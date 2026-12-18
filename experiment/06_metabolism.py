from __future__ import annotations
import csv
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
RESULTS = ROOT / "experiment" / "results"
OUT = RESULTS / "metabolism_overlap.csv"
SUMMARY = RESULTS / "metabolism_summary.md"
EVIDENCE = RESULTS / "evidence_table.csv"
CLINPGX = RESULTS / "bonus_variability.csv"
CTD_ACTIVE = DATA / "ctd_chem_gene.csv"
CTD_STRESSORS = DATA / "stressor_ctd_chem_gene.csv"
ACTIVE_MEMBERSHIP = RESULTS / "mie667_membership.csv"
STRESSORS = DATA / "stressors_master.csv"
FINAL_PAIRS = RESULTS / "aop10_stressor_incb_cross_pairs.csv"


def read_csv(path: Path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        yield from csv.DictReader(f)


def write_csv(path: Path, fields, records):
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields, extrasaction="raise", lineterminator="\n")
        writer.writeheader()
        writer.writerows(records)


def cls(gene: str) -> str:
    if gene.startswith("CYP"):
        return "CYP"
    if gene.startswith("UGT"):
        return "UGT"
    return "other"


def main():
    active = [r for r in read_csv(ACTIVE_MEMBERSHIP) if r.get("call") == "included"]
    stressors = list(read_csv(STRESSORS))
    if len(active) != 22 or len(stressors) != 7:
        raise AssertionError(f"Expected 22 active substances and seven stressors; got {len(active)} and {len(stressors)}")

    entities = {}
    active_by_name = {}
    active_by_key = {}
    stress_by_key = {}
    for r in active:
        ent = {"group": "active_22", "name": r["substance_name"], "key": r["inchikey"],
               "enzymes": set(), "clinpgx_genes": set(), "evidence": defaultdict(list),
               "enzyme_species": defaultdict(set)}
        entities[("active_22", r["inchikey"])] = ent
        active_by_name[r["substance_name"].casefold()] = ent
        active_by_key[r["inchikey"]] = ent
    for r in stressors:
        key = r.get("inchikey", "") or "UNRESOLVED:" + r.get("ids_code", r["substance_name"])
        ent = {"group": "stressor_7", "name": r["substance_name"], "key": key,
               "enzymes": set(), "clinpgx_genes": set(), "evidence": defaultdict(list),
               "enzyme_species": defaultdict(set)}
        entities[("stressor_7", key)] = ent
        stress_by_key[r.get("inchikey", "")] = ent

    # The requested curated evidence table subset: CYP records only.
    cyp_evidence = []
    for row in read_csv(EVIDENCE):
        gene = row.get("target_id", "").removeprefix("SYMBOL:")
        if row.get("target_type") != "gene" or not gene.startswith("CYP"):
            continue
        cyp_evidence.append(row)
        ent = active_by_key.get(row.get("source_id", ""))
        if ent:
            ent["enzymes"].add(gene)
            ent["evidence"][gene].append(("evidence_table_CYP", row))
            if row.get("species", "").strip():
                ent["enzyme_species"][gene].add(row["species"].strip())
    if len(cyp_evidence) != 117 or len({r["source_id"] for r in cyp_evidence}) != 13:
        raise AssertionError(f"Expected 117 CYP evidence rows across 13 substances; got {len(cyp_evidence)} across {len({r['source_id'] for r in cyp_evidence})}")
    if any(r.get("activity_call") != "reported" for r in cyp_evidence):
        raise AssertionError("CYP rows in evidence_table.csv no longer all have activity_call=reported")

    clinpgx_rows = list(read_csv(CLINPGX))
    for row in clinpgx_rows:
        gene = row.get("gene", "").strip()
        if not gene:
            continue
        ent = active_by_name.get(row.get("substance", "").casefold())
        if not ent:
            continue
        ent["clinpgx_genes"].add(gene)
        if cls(gene) in ("CYP", "UGT"):
            ent["enzymes"].add(gene)
            ent["evidence"][gene].append(("ClinPGx", row))
    clinpgx_gene_count = len({r.get("gene", "").strip() for r in clinpgx_rows if r.get("gene", "").strip()})
    if clinpgx_gene_count != 17:
        raise AssertionError(f"Expected 17 nonblank ClinPGx genes; got {clinpgx_gene_count}")

    ctd_counts = {"CTD_active": 0, "CTD_stressor": 0}
    for path, source, key_to_entity in ((CTD_ACTIVE, "CTD_active", active_by_key),
                                        (CTD_STRESSORS, "CTD_stressor", stress_by_key)):
        for row in read_csv(path):
            gene = row.get("gene_name", "").strip()
            if cls(gene) not in ("CYP", "UGT"):
                continue
            ent = key_to_entity.get(row.get("inchikey", ""))
            if not ent:
                continue
            ent["enzymes"].add(gene)
            ent["evidence"][gene].append((source, row))
            if row.get("organism", "").strip():
                ent["enzyme_species"][gene].add(row["organism"].strip())
            ctd_counts[source] += 1

    # Final receptor-sharing pairs are read from the saved CSV, not recomputed.
    gabaa_pairs = {}
    for row in read_csv(FINAL_PAIRS):
        if int(row.get("n_shared_active_mie_uniprot", "0") or 0) > 0:
            gabaa_pairs[(row["incb_name"].casefold(), row["stressor_name"].casefold())] = row.get("shared_active_mie_uniprot", "")
    if len(gabaa_pairs) != 6:
        raise AssertionError(f"Expected six saved receptor-sharing pairs, got {len(gabaa_pairs)}")

    records = []
    for ent in entities.values():
        enzymes = sorted(ent["enzymes"])
        cyp = [g for g in enzymes if cls(g) == "CYP"]
        ugt = [g for g in enzymes if cls(g) == "UGT"]
        all_sources = sorted({source for vals in ent["evidence"].values() for source, _ in vals})
        evidence_rows = [row for vals in ent["evidence"].values() for _, row in vals]
        ctd_rows = [row for vals in ent["evidence"].values() for source, row in vals if source.startswith("CTD_")]
        relations = sorted({row.get("interaction_type", row.get("relation", "")) for row in ctd_rows
                            if row.get("interaction_type", row.get("relation", ""))})
        species = sorted({row.get("organism", row.get("species", "")).strip() for row in evidence_rows
                          if row.get("organism", row.get("species", "")).strip()})
        enzyme_species = ";".join(f"{gene}:{','.join(sorted(species_set))}"
                                   for gene, species_set in sorted(ent["enzyme_species"].items()) if species_set)
        records.append({
            "record_type": "substance_enzyme_summary", "chemical_group": ent["group"],
            "substance_a": ent["name"], "inchikey_a": ent["key"], "substance_b": "", "inchikey_b": "",
            "cyp_symbols": ";".join(cyp), "ugt_symbols": ";".join(ugt),
            "clinpgx_other_genes": ";".join(sorted(g for g in ent["clinpgx_genes"] if cls(g) == "other")),
            "enzyme_count": len(enzymes), "shared_cyp_symbols": "", "shared_ugt_symbols": "",
            "shared_enzyme_count": "", "final_gabaa_pair": "", "gabaa_shared_uniprot": "",
            "evidence_table_cyp_rows": sum(source == "evidence_table_CYP" for vals in ent["evidence"].values() for source, _ in vals),
            "clinpgx_rows": sum(source == "ClinPGx" for vals in ent["evidence"].values() for source, _ in vals),
            "ctd_cyp_ugt_rows": len(ctd_rows), "ctd_interaction_types": ";".join(relations),
            "source_types": ";".join(all_sources), "source_species": ";".join(species),
            "clinpgx_gene_symbols": ";".join(sorted(ent["clinpgx_genes"])), "enzyme_species": enzyme_species,
        })

    active_entities = [entities[("active_22", r["inchikey"])] for r in active]
    stress_entities = [entities[("stressor_7", (r.get("inchikey", "") or "UNRESOLVED:" + r.get("ids_code", r["substance_name"])))] for r in stressors]
    pair_details = []
    for a in active_entities:
        for st in stress_entities:
            shared = a["enzymes"] & st["enzymes"]
            shared_cyp = sorted(g for g in shared if cls(g) == "CYP")
            shared_ugt = sorted(g for g in shared if cls(g) == "UGT")
            shared_same_species = sorted(g for g in shared
                                         if (a["enzyme_species"].get(g, set()) & st["enzyme_species"].get(g, set())))
            final_key = (a["name"].casefold(), st["name"].casefold())
            gabaa = gabaa_pairs.get(final_key, "")
            pair_details.append({"active": a, "stressor": st, "shared": sorted(shared),
                                 "cyp": shared_cyp, "ugt": shared_ugt, "gabaa": gabaa})
            pair_details[-1]["same_species"] = shared_same_species
            records.append({
                "record_type": "cross_group_pair", "chemical_group": "active_22 x stressor_7",
                "substance_a": a["name"], "inchikey_a": a["key"], "substance_b": st["name"], "inchikey_b": st["key"],
                "cyp_symbols": "", "ugt_symbols": "", "clinpgx_other_genes": "",
                "enzyme_species": "", "enzyme_count": "", "shared_cyp_symbols": ";".join(shared_cyp),
                "shared_ugt_symbols": ";".join(shared_ugt), "shared_enzyme_count": len(shared),
                "shared_same_species_symbols": ";".join(shared_same_species),
                "shared_same_species_count": len(shared_same_species),
                "final_gabaa_pair": "yes" if gabaa else "no", "gabaa_shared_uniprot": gabaa,
                "evidence_table_cyp_rows": "", "clinpgx_rows": "", "ctd_cyp_ugt_rows": "",
                "ctd_interaction_types": "", "source_types": "", "source_species": "",
                "clinpgx_gene_symbols": "",
            })

    fields = ["record_type", "chemical_group", "substance_a", "inchikey_a", "substance_b", "inchikey_b",
              "cyp_symbols", "ugt_symbols", "clinpgx_other_genes", "enzyme_count", "shared_cyp_symbols",
              "shared_ugt_symbols", "shared_enzyme_count", "shared_same_species_symbols", "shared_same_species_count",
              "enzyme_species", "final_gabaa_pair", "gabaa_shared_uniprot",
              "evidence_table_cyp_rows", "clinpgx_rows", "ctd_cyp_ugt_rows", "ctd_interaction_types",
              "source_types", "source_species", "clinpgx_gene_symbols"]
    RESULTS.mkdir(parents=True, exist_ok=True)
    write_csv(OUT, fields, records)

    enzyme_pairs = [x for x in pair_details if x["shared"]]
    same_species_pairs = [x for x in pair_details if x["same_species"]]
    final_pair_details = [x for x in pair_details if x["gabaa"]]
    final_with_metabolism = [x for x in final_pair_details if x["shared"]]
    final_with_same_species = [x for x in final_pair_details if x["same_species"]]
    active_with = sum(bool(x["enzymes"]) for x in active_entities)
    stress_with = sum(bool(x["enzymes"]) for x in stress_entities)
    all_genes = sorted({g for ent in entities.values() for g in ent["enzymes"]})
    lines = [
        "# Existing-data metabolism overlap", "",
        "This is a record-level comparison of CYP/UGT gene-symbol associations in existing CSVs. It does not estimate exposure, concentration, clinical effect, toxicity, or interaction direction.", "",
        "## Sources and interpretation", "",
        f"- `evidence_table.csv`: {len(cyp_evidence)} CYP rows across {len({r['source_id'] for r in cyp_evidence})} active substances; all have `activity_call=reported`. These are reported CTD metabolism/enzyme relationships, not active binding calls or affinity measurements.",
        f"- `bonus_variability.csv`: {len(clinpgx_rows)} rows with {clinpgx_gene_count} distinct nonblank genes across {len({r['substance'] for r in clinpgx_rows})} substances. CYP/UGT genes enter the enzyme-symbol comparison; other genes (for example ABCB1) are retained separately as ClinPGx context.",
        f"- Existing CTD chemical-gene extracts contributed {ctd_counts['CTD_active']} CYP/UGT rows for exact-key active substances and {ctd_counts['CTD_stressor']} for stressors. CTD relation types and species are preserved in the CSV.",
        "- A row-level enzyme association means only that the listed database records a relationship involving that gene. CTD relation types include metabolism, expression, activity, reaction, and other terms; they are not reduced to a claim that every compound is a substrate or inhibitor.",
        "- Pair counts use exact CYP/UGT gene-symbol overlap. A separate count requires an explicit shared species in both source records; no orthology or species conversion is inferred.", "",
        "## Enzyme associations by substance", "",
        "| Group | Substance | CYP symbols | UGT symbols | ClinPGx genes outside CYP/UGT | CYP/UGT evidence rows (evidence table / ClinPGx / CTD) |",
        "|---|---|---|---|---|---|",
    ]
    entity_records = [r for r in records if r["record_type"] == "substance_enzyme_summary"]
    for r in sorted(entity_records, key=lambda x: (x["chemical_group"], x["substance_a"].casefold())):
        lines.append(f"| {r['chemical_group']} | {r['substance_a']} | {r['cyp_symbols'] or '—'} | {r['ugt_symbols'] or '—'} | {r['clinpgx_other_genes'] or '—'} | {r['evidence_table_cyp_rows']} / {r['clinpgx_rows']} / {r['ctd_cyp_ugt_rows']} |")
    lines += ["", "An empty enzyme field means no matching CYP/UGT record was found in these selected files; it is not evidence of no biological relationship. `ClinPGx genes outside CYP/UGT` are shown for context and are not counted as shared CYP/UGT enzymes.", "",
              "## Shared CYP/UGT symbols across active–stressor pairs", "",
              f"- Cross-group pairs evaluated: {len(pair_details)} ({len(active_entities)} active substances × {len(stress_entities)} stressors).",
              f"- Pairs with at least one shared CYP/UGT gene symbol: {len(enzyme_pairs)}; pairs with at least one shared enzyme symbol and explicit matching species: {len(same_species_pairs)}.",
              f"- Of the six saved GABA-A receptor-sharing pairs, {len(final_with_metabolism)} share a CYP/UGT gene symbol and {len(final_with_same_species)} have at least one such symbol with matching explicit species.", "",
              "| Active substance | Stressor | Shared CYP symbols | Shared UGT symbols | Same-species shared symbols | GABA-A shared UniProt |",
              "|---|---|---|---|---|---|"]
    for x in sorted((x for x in pair_details if x["shared"] or x["gabaa"]), key=lambda x: (x["stressor"]["name"].casefold(), x["active"]["name"].casefold())):
        lines.append(f"| {x['active']['name']} | {x['stressor']['name']} | {'; '.join(x['cyp']) or '—'} | {'; '.join(x['ugt']) or '—'} | {'; '.join(x['same_species']) or '—'} | {'; '.join(x['gabaa'].split(';')) or '—'} |")
    lines += ["", "## Receptor sharing versus metabolism", "",
              "GABA-A sharing is a receptor-level overlap from the saved active-target results. CYP/UGT sharing is a gene-level metabolism-record overlap from CTD/ClinPGx/evidence records. These are different mechanisms; their directions can differ, and neither overlap establishes a net interaction or toxicity outcome.", "",
              "## Limits", "",
              "The 117 CYP rows use `activity_call=reported`, not `active`. Interpret them as reported substrate/metabolism or enzyme-related relationships only, not binding affinity. Species and CTD interaction types remain source-specific. No concentrations, dose adjustments, clinical outcomes, or toxicity magnitudes are inferred.", ""]
    SUMMARY.write_text("\n".join(lines), encoding="utf-8", newline="\n")
    print({"active_with_CYP_UGT": f"{active_with}/{len(active_entities)}",
           "stressors_with_CYP_UGT": f"{stress_with}/{len(stress_entities)}",
           "cross_pairs_with_shared_enzyme": len(enzyme_pairs),
           "cross_pairs_with_same_species_enzyme": len(same_species_pairs),
           "final_GABAA_pairs": len(final_pair_details),
           "final_pairs_with_shared_enzyme": len(final_with_metabolism),
           "final_pairs_with_same_species_enzyme": len(final_with_same_species),
           "genes_in_union": all_genes,
           "rows_written": len(records)})


if __name__ == "__main__":
    main()
