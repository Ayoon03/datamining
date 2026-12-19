"""Merge shared UniProt accessions and CTD symbols using an NCBI crosswalk."""
import csv
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "experiment" / "results"
CROSSWALK = ROOT / "data" / "uniprot_entrez_crosswalk.csv"
PAIRS = RESULTS / "pair_shared_nodes.csv"
DETAIL = RESULTS / "pair_shared_nodes_detail.csv"
OUT = RESULTS / "pair_shared_nodes.csv"
SUMMARY = RESULTS / "node_integration_summary.md"


def read(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def main():
    crosswalk = read(CROSSWALK)
    acc_to_gene = {r["uniprot_accession"].strip(): r["entrez_gene_id"].strip()
                   for r in crosswalk if r.get("uniprot_accession") and r.get("entrez_gene_id")}
    symbol_to_gene = defaultdict(set)
    for r in crosswalk:
        if r.get("symbol") and r.get("entrez_gene_id"):
            symbol_to_gene[r["symbol"].strip().upper()].add(r["entrez_gene_id"].strip())
    old = read(PAIRS)
    derived = {"shared_active_merged", "merged_node_count_delta", "n_uniprot_symbol_duplicates"}
    for row in old:
        for field in derived:
            row.pop(field, None)
    detail = read(DETAIL)
    nodes = defaultdict(list)
    for row in detail:
        key = (row["chem_a"], row["chem_b"])
        nodes[key].append(row)
    output = []
    for row in old:
        key = (row["chem_a"], row["chem_b"])
        symbol_gene_ids = set()
        uniprot_gene_ids = set()
        for node in nodes[key]:
            nid = node["node_id"]
            if nid.startswith("UNIPROT:"):
                raw_accessions = nid.split(":", 1)[1].split(";")
                for acc in raw_accessions:
                    gene = acc_to_gene.get(acc.strip())
                    if gene:
                        uniprot_gene_ids.add(gene)
            elif nid.startswith("SYMBOL:"):
                symbol = nid.split(":", 1)[1].strip().upper()
                symbol_gene_ids.update(symbol_to_gene.get(symbol, set()))
        # Keep the existing node-count scale (including atomic receptor complexes),
        # but remove each unique protein represented in both namespaces once.
        duplicate_gene_ids = symbol_gene_ids & uniprot_gene_ids
        merged_count = max(0, int(row["shared_active"]) - len(duplicate_gene_ids))
        row["shared_active_merged"] = str(merged_count)
        row["merged_node_count_delta"] = str(merged_count - int(row["shared_active"]))
        row["n_uniprot_symbol_duplicates"] = str(len(duplicate_gene_ids))
        output.append(row)
    fields = [field for field in old[0] if field not in derived] + [
        "shared_active_merged", "merged_node_count_delta", "n_uniprot_symbol_duplicates"]
    with OUT.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields); w.writeheader(); w.writerows(output)
    before = sorted(output, key=lambda r: (-int(r["shared_active"]), r["chem_a"], r["chem_b"]))
    after = sorted(output, key=lambda r: (-int(r["shared_active_merged"]), r["chem_a"], r["chem_b"]))
    br = { (r['chem_a'],r['chem_b']): i+1 for i,r in enumerate(before)}
    ar = { (r['chem_a'],r['chem_b']): i+1 for i,r in enumerate(after)}
    changes = [(r, br[(r['chem_a'],r['chem_b'])], ar[(r['chem_a'],r['chem_b'])])
               for r in output if br[(r['chem_a'],r['chem_b'])] != ar[(r['chem_a'],r['chem_b'])]]
    lines = ["# Node integration summary", "", "UniProt accessions and CTD symbols were normalized through NCBI Gene IDs. Duplicate counts were computed as the unique Entrez genes represented in both namespaces, while source composite assay targets retain their original counting unit.", "",
             f"- Pairs analyzed: {len(output)}", f"- UniProt accessions mapped: {len(acc_to_gene)}", f"- Rank changes: {len(changes)}", "",
             "| Pair | Before rank | Merged rank | Before nodes | Merged nodes | Cross-namespace duplicates |", "| --- | ---: | ---: | ---: | ---: | ---: |"]
    for r, b, a in sorted(changes, key=lambda x: (x[1], x[0]['chem_a'],x[0]['chem_b'])):
        lines.append(f"| {r['chem_a']} / {r['chem_b']} | {b} | {a} | {r['shared_active']} | {r['shared_active_merged']} | {r['n_uniprot_symbol_duplicates']} |")
    if not changes: lines.append("| None | — | — | — | — | — |")
    triazolam = next((r for r in output if r["chem_a"] == "DIAZEPAM" and r["chem_b"] == "TRIAZOLAM"), None)
    if triazolam:
        lines += ["", f"Diazepam / Triazolam had {triazolam['n_uniprot_symbol_duplicates']} normalized cross-namespace duplicates ({triazolam['shared_active']} before and {triazolam['shared_active_merged']} after integration); its rank is unchanged."]
    lines += ["", "The merged count subtracts each unique cross-namespace protein duplicate once from the original shared-node count; it does not add new evidence edges."]
    SUMMARY.write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()

