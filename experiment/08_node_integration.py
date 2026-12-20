"""Recount every shared pair after normalizing all target nodes consistently."""
import csv
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
RESULTS = ROOT / "experiment" / "results"
CROSSWALK = DATA / "uniprot_entrez_crosswalk.csv"
PAIRS = RESULTS / "pair_shared_nodes.csv"
DETAIL = RESULTS / "pair_shared_nodes_detail.csv"
OUT = PAIRS
SUMMARY = RESULTS / "node_integration_summary.md"
HUMAN_TAXID = "9606"


def read(path: Path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def rank_map(rows, field):
    ordered = sorted(rows, key=lambda r: (-int(r[field]), r["chem_a"], r["chem_b"]))
    return {(row["chem_a"], row["chem_b"]): rank for rank, row in enumerate(ordered, 1)}


def main():
    crosswalk = read(CROSSWALK)
    accession_genes = defaultdict(set)
    human_symbol_genes = defaultdict(set)
    human_accessions = set()
    mapped_accessions = set()
    all_accessions = set()
    for row in crosswalk:
        accession = row.get("uniprot_accession", "").strip()
        gene = row.get("entrez_gene_id", "").strip()
        symbol = row.get("symbol", "").strip().upper()
        taxid = row.get("organism_id", "").strip()
        if accession:
            all_accessions.add(accession)
        if accession and taxid == HUMAN_TAXID:
            human_accessions.add(accession)
            if gene:
                accession_genes[accession].add(gene)
                mapped_accessions.add(accession)
        if symbol and gene and taxid == HUMAN_TAXID:
            human_symbol_genes[symbol].add(gene)

    # CTD's chemical-gene export carries organism-scoped Entrez IDs for the
    # actual SYMBOL nodes used by the network. Use only Homo sapiens rows so
    # a same-spelled rodent gene cannot be mistaken for its human counterpart.
    for row in read(DATA / "ctd_chem_gene.csv"):
        symbol = row.get("gene_name", "").strip().upper()
        gene = row.get("gene_id", "").strip()
        if symbol and gene and row.get("organism_id", "").strip() == HUMAN_TAXID:
            human_symbol_genes[symbol].add(gene)
    # Supplement symbols absent from the chemical-gene subset with CTD's
    # human gene-pathway export, which provides the same official Gene IDs.
    for row in read(DATA / "pathway_ctd_gene_pathways.csv"):
        symbol = row.get("gene_symbol", "").strip().upper()
        gene = row.get("gene_id", "").strip()
        if symbol and gene and row.get("organism", "").strip() == "Homo sapiens":
            human_symbol_genes[symbol].add(gene)

    old = read(PAIRS)
    derived = {"shared_active_merged", "merged_node_count_delta", "n_uniprot_symbol_duplicates"}
    for row in old:
        for field in derived:
            row.pop(field, None)
    detail_by_pair = defaultdict(list)
    for row in read(DETAIL):
        detail_by_pair[(row["chem_a"], row["chem_b"])].append(row["node_id"].strip())

    output = []
    for row in old:
        key = (row["chem_a"], row["chem_b"])
        normalized_nodes = set()
        uniprot_nodes = set()
        symbol_nodes = set()
        for node_id in detail_by_pair.get(key, []):
            if node_id.startswith("UNIPROT:"):
                # Composite receptor targets are resolved to every constituent accession.
                for accession in node_id[8:].split(";"):
                    accession = accession.strip()
                    genes = accession_genes.get(accession, set())
                    if genes:
                        uniprot_nodes.update("ENTREZ:" + gene for gene in genes)
                    else:
                        # Non-human and unmapped accessions remain species/source-specific.
                        uniprot_nodes.add("UNIPROT:" + accession)
            elif node_id.startswith("SYMBOL:"):
                symbol = node_id[7:].strip().upper()
                genes = human_symbol_genes.get(symbol, set())
                if genes:
                    symbol_nodes.update("ENTREZ:" + gene for gene in genes)
                else:
                    symbol_nodes.add("SYMBOL:" + symbol)
            else:
                normalized_nodes.add(node_id)
        duplicates = uniprot_nodes & symbol_nodes
        normalized_nodes.update(uniprot_nodes)
        normalized_nodes.update(symbol_nodes)
        merged_count = len(normalized_nodes)
        row["shared_active_merged"] = str(merged_count)
        row["merged_node_count_delta"] = str(merged_count - int(row["shared_active"]))
        row["n_uniprot_symbol_duplicates"] = str(len(duplicates))
        output.append(row)

    fields = [field for field in old[0] if field not in derived] + [
        "shared_active_merged", "merged_node_count_delta", "n_uniprot_symbol_duplicates"]
    with OUT.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(output)

    before_rank = rank_map(output, "shared_active")
    after_rank = rank_map(output, "shared_active_merged")
    changes = []
    for row in output:
        key = (row["chem_a"], row["chem_b"])
        if before_rank[key] != after_rank[key]:
            changes.append((row, before_rank[key], after_rank[key]))
    changes.sort(key=lambda x: (x[1], x[0]["chem_a"], x[0]["chem_b"]))

    lines = [
        "# Node integration sensitivity analysis", "",
        "This alternative count is retained as a sensitivity analysis, not used as the primary pair-ranking measure. Human UniProt accessions and CTD symbols map to NCBI Entrez Gene IDs; composite UniProt targets are split into constituent accessions before counting. This can expand one assay target record into as many as 16 constituent nodes, which is not commensurate with one CTD gene-association record. Non-human accessions and unmapped identifiers remain distinct.", "",
        f"- Pairs analyzed: {len(output)}",
        f"- Unique UniProt accessions queried: {len(all_accessions)}",
        f"- Human UniProt accessions mapped to GeneID: {len(mapped_accessions)} / {len(human_accessions)}",
        f"- Ordinal rank changes: {len(changes)} of {len(output)} pairs" if changes else "- Rank change status: no rank changes",
        "- Species handling: rat accessions P62813 and P19969 (taxonomy 10116) remain UniProt nodes and are not merged with human symbols (taxonomy 9606).", "",
        "| Pair | Before rank | Recounted rank | Before nodes | Recounted nodes | Cross-namespace duplicates |",
        "| --- | ---: | ---: | ---: | ---: | ---: |",
    ]
    if changes:
        for row, before, after in changes:
            lines.append(f"| {row['chem_a']} / {row['chem_b']} | {before} | {after} | {row['shared_active']} | {row['shared_active_merged']} | {row['n_uniprot_symbol_duplicates']} |")
    else:
        lines.append("| No pairs changed rank | — | — | — | — | — |")
    lines += ["", "Counts use the distinct normalized node set for each pair; no namespace-specific subtraction is applied."]
    SUMMARY.write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
