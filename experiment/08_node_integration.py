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
    detail = read(DETAIL)
    nodes = defaultdict(list)
    for row in detail:
        key = (row["chem_a"], row["chem_b"])
        nodes[key].append(row)
    output = []
    for row in old:
        key = (row["chem_a"], row["chem_b"])
        merged = set()
        for node in nodes[key]:
            nid = node["node_id"]
            if nid.startswith("UNIPROT:"):
                raw_accessions = nid.split(":", 1)[1].split(";")
                # A semicolon-separated assay target denotes a multimeric target
                # record, not independent per-subunit shared nodes. Keep it atomic.
                if len(raw_accessions) > 1:
                    merged.add(nid)
                    continue
                for acc in raw_accessions:
                    gene = acc_to_gene.get(acc.strip())
                    merged.add("ENTREZ:" + gene if gene else "UNMAPPED_UNIPROT:" + acc.strip())
            elif nid.startswith("SYMBOL:"):
                symbol = nid.split(":", 1)[1].strip().upper()
                genes = symbol_to_gene.get(symbol, set())
                merged.update("ENTREZ:" + gene for gene in genes)
                if not genes:
                    merged.add(nid)
            else:
                merged.add(nid)
        # Composite target rows can repeat a protein accession also listed alone.
        # The set above removes duplicate normalized Entrez nodes.
        row["shared_active_merged"] = str(len(merged))
        row["merged_node_count_delta"] = str(len(merged) - int(row["shared_active"]))
        output.append(row)
    fields = list(old[0]) + ["shared_active_merged", "merged_node_count_delta"]
    with OUT.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields); w.writeheader(); w.writerows(output)
    before = sorted(output, key=lambda r: (-int(r["shared_active"]), r["chem_a"], r["chem_b"]))
    after = sorted(output, key=lambda r: (-int(r["shared_active_merged"]), r["chem_a"], r["chem_b"]))
    br = { (r['chem_a'],r['chem_b']): i+1 for i,r in enumerate(before)}
    ar = { (r['chem_a'],r['chem_b']): i+1 for i,r in enumerate(after)}
    changes = [(r, br[(r['chem_a'],r['chem_b'])], ar[(r['chem_a'],r['chem_b'])])
               for r in output if br[(r['chem_a'],r['chem_b'])] != ar[(r['chem_a'],r['chem_b'])]]
    lines = ["# Node integration summary", "", "UniProt accessions and CTD symbols were normalized through NCBI Gene IDs. Composite UniProt target records were retained as atomic assay targets to avoid counting receptor complexes as independent subunits. Unmapped identifiers remain distinct.", "",
             f"- Pairs analyzed: {len(output)}", f"- UniProt accessions mapped: {len(acc_to_gene)}", f"- Rank changes: {len(changes)}", "",
             "| Pair | Before rank | Merged rank | Before nodes | Merged nodes |", "| --- | ---: | ---: | ---: | ---: |"]
    for r, b, a in sorted(changes, key=lambda x: (x[1], x[0]['chem_a'],x[0]['chem_b'])):
        lines.append(f"| {r['chem_a']} / {r['chem_b']} | {b} | {a} | {r['shared_active']} | {r['shared_active_merged']} |")
    if not changes: lines.append("| None | ??| ??| ??| ??|")
    lines += ["", "The merged count is a sensitivity analysis over nodes already shared in the source pair detail; it does not add new evidence edges."]
    SUMMARY.write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()

