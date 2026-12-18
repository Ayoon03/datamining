"""Table 2 species provenance helper for the network analysis report.

Species labels are read from the existing evidence table; this module does not
run the analysis or generate a report when imported.
"""
from collections import defaultdict


def add_table2(doc, kit):
    """Add the MIE 667 membership table with accession-level species labels."""
    memberships = kit.read_csv("experiment/results/mie667_membership.csv")
    evidence = kit.read_csv("experiment/results/evidence_table.csv")

    species_by_compound_accession = defaultdict(set)
    for row in evidence:
        if row.get("activity_call") != "active" or row.get("target_type") != "protein":
            continue
        target_id = row.get("target_id", "")
        if target_id.startswith("UNIPROT:") and row.get("species"):
            species_by_compound_accession[(row["source_id"], target_id.removeprefix("UNIPROT:"))].add(row["species"])

    rows = []
    for member in memberships:
        if member.get("call") != "included":
            continue
        accessions = [value for value in member.get("active_proteins", "").split(";") if value]
        species_labels = sorted({
            species
            for accession in accessions
            for species in species_by_compound_accession.get((member["inchikey"], accession), set())
        })
        rows.append([
            member["substance_name"],
            "; ".join(accessions),
            "; ".join(species_labels) if species_labels else "Not recorded",
        ])

    kit.table(
        doc,
        ["INCB substance", "Active UniProt accessions", "Species"],
        rows,
        caption="Active MIE 667 substances and the species recorded for their active accessions.",
        source="experiment/results/mie667_membership.csv; experiment/results/evidence_table.csv (species)",
    )
