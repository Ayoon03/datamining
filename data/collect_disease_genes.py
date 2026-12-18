"""Collect CTD genes associated with MeSH C10/F03 diseases and existing pathways."""
from __future__ import annotations

import csv
import gzip
import hashlib
import re
from collections import Counter, defaultdict
from datetime import datetime
from email.utils import parsedate_to_datetime
from pathlib import Path

from collection_common import Context, DATA, digest, js

BASE = "https://ctdbase.org/reports/"
DISEASE_FILE = "CTD_diseases.tsv.gz"
ASSOCIATION_FILE = "CTD_genes_diseases.tsv.gz"
ROOTS = ("C10", "F03")
MESH_SEIZURES = "MESH:D012640"  # NLM MeSH descriptor for the AOP 10 AO concept.


def file_sha256(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def release_date(meta):
    value = meta.get("last_modified", "")
    if not value:
        raise ValueError("CTD source has no Last-Modified header; release cannot be recorded")
    return parsedate_to_datetime(value).date().isoformat()


def source_rows(path):
    """Read CTD comment-header TSV files without materializing the bulk file."""
    header = None
    with gzip.open(path, "rt", encoding="utf-8-sig", newline="") as f:
        for line in f:
            if line.startswith("#"):
                # CTD headers are comment-prefixed as "# ColumnName"; trim the
                # separator space so DictReader-style lookups use canonical keys.
                candidate = [column.strip() for column in line[1:].rstrip("\r\n").split("\t")]
                if len(candidate) > 1 and any(x in candidate for x in ("DiseaseID", "GeneID")):
                    header = candidate
                continue
            if not line.strip():
                continue
            if header is None:
                raise ValueError(f"CTD header missing in {path.name}")
            values = next(csv.reader([line], delimiter="\t", quoting=csv.QUOTE_NONE))
            if len(values) != len(header):
                raise ValueError(f"CTD schema mismatch in {path.name}: {len(values)}/{len(header)}")
            yield dict(zip(header, values))


def tree_scope(tree_numbers):
    selected = []
    for tree in filter(None, tree_numbers.split("|")):
        for root in ROOTS:
            if tree == root or tree.startswith(root + "."):
                selected.append((root, tree))
    return selected


def read_csv(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        yield from csv.DictReader(f)


class DiseaseContext(Context):
    """Use the common resumable download/append machinery with full provenance."""
    def output(self, name, columns):
        if name == "downloads.csv":
            columns = list(columns) + ["db", "release", "source_sha256"]
        super().output(name, columns)

    def append(self, name, key, row):
        if name == "downloads.csv":
            row = dict(row, db="CTD", release=release_date(row), source_sha256=row.get("sha256", ""))
        return super().append(name, key, row)


def provenance(meta):
    return {"db": "CTD", "source_url": meta["source_url"], "retrieved": meta["retrieved"],
            "release": release_date(meta), "source_sha256": meta["sha256"]}


def append_status(ctx, row, status):
    ctx.append("collection_status.csv", digest(js([row["node_id"], status, row["source_sha256"]])),
               dict(row, status=status))


def main():
    ctx = DiseaseContext(prefix="disease_", include_raw=False, record_metadata=False)
    try:
        vocab_path, vocab_meta = ctx.download(BASE + DISEASE_FILE, DISEASE_FILE, "disease")
        assoc_path, assoc_meta = ctx.download(BASE + ASSOCIATION_FILE, ASSOCIATION_FILE, "disease")
        vocab_prov = provenance(vocab_meta)
        assoc_prov = provenance(assoc_meta)

        scope_fields = ["disease_id", "disease_name", "tree_numbers", "tree_numbers_in_scope", "scope_roots",
                        "parent_ids", "alternate_ids", "aop10_ao_seizure", "db", "source_url", "retrieved",
                        "release", "source_sha256"]
        gene_fields = ["disease_id", "disease_name", "tree_numbers_in_scope", "gene_id", "gene_symbol",
                       "direct_evidence", "inference_chemical_name", "inference_score", "omim_ids", "pubmed_ids",
                       "evidence_type", "db", "source_url", "retrieved", "release", "source_sha256",
                       "disease_source_url", "disease_retrieved", "disease_release", "disease_source_sha256"]
        path_fields = ["disease_id", "disease_name", "tree_numbers_in_scope", "gene_id", "gene_symbol",
                       "disease_evidence_type", "pathway_id", "pathway_name", "pathway_db", "pathway_species",
                       "protein_accession", "mapping_method", "aop10_ao_seizure", "db", "source_url",
                       "retrieved", "release", "source_sha256"]
        status_fields = ["node_type", "node_id", "node_name", "status", "association_count", "gene_count",
                         "scope_roots", "db", "source_url", "retrieved", "release", "source_sha256"]
        for name, fields in (("scope.csv", scope_fields), ("genes.csv", gene_fields),
                             ("gene_pathways.csv", path_fields), ("collection_status.csv", status_fields)):
            ctx.output(name, fields)

        scoped = {}
        for row in source_rows(vocab_path):
            matches = tree_scope(row.get("TreeNumbers", ""))
            if not matches:
                continue
            disease_id = row.get("DiseaseID", "").strip()
            token = disease_id or "UNRESOLVED:" + digest(js([row.get("DiseaseName", ""), row.get("TreeNumbers", "")]))
            selected_trees = sorted({tree for _, tree in matches})
            roots = sorted({root for root, _ in matches})
            disease = {"disease_id": disease_id, "disease_name": row.get("DiseaseName", ""),
                       "tree_numbers_in_scope": ";".join(selected_trees), "scope_roots": ";".join(roots),
                       "aop10_ao_seizure": "yes" if disease_id == MESH_SEIZURES else "no"}
            scoped.setdefault(token, disease)
            ctx.append("scope.csv", digest(js([vocab_meta["sha256"], disease_id, selected_trees])), {
                "disease_id": disease_id, "disease_name": row.get("DiseaseName", ""),
                "tree_numbers": row.get("TreeNumbers", ""), "tree_numbers_in_scope": ";".join(selected_trees),
                "scope_roots": ";".join(roots), "parent_ids": row.get("ParentIDs", ""),
                "alternate_ids": row.get("AltDiseaseIDs", ""), "aop10_ao_seizure": disease["aop10_ao_seizure"],
                **vocab_prov})
        if not scoped:
            raise RuntimeError("No CTD disease terms matched MeSH tree roots C10/F03")

        by_disease = defaultdict(list)
        association_counts = Counter()
        gene_by_symbol = defaultdict(set)
        for row in source_rows(assoc_path):
            disease_id = row.get("DiseaseID", "").strip()
            if disease_id not in scoped:
                continue
            disease = scoped[disease_id]
            direct = row.get("DirectEvidence", "")
            inferred = row.get("InferenceChemicalName", "") or row.get("InferenceScore", "")
            evidence = "direct" if direct else "inferred" if inferred else "unspecified"
            gene = {"disease_id": disease_id, "disease_name": disease["disease_name"],
                    "tree_numbers_in_scope": disease["tree_numbers_in_scope"], "gene_id": row.get("GeneID", ""),
                    "gene_symbol": row.get("GeneSymbol", ""), "direct_evidence": direct,
                    "inference_chemical_name": row.get("InferenceChemicalName", ""),
                    "inference_score": row.get("InferenceScore", ""), "omim_ids": row.get("OmimIDs", ""),
                    "pubmed_ids": row.get("PubMedIDs", ""), "evidence_type": evidence,
                    "db": "CTD", "source_url": assoc_prov["source_url"], "retrieved": assoc_prov["retrieved"],
                    "release": assoc_prov["release"], "source_sha256": assoc_prov["source_sha256"],
                    "disease_source_url": vocab_prov["source_url"], "disease_retrieved": vocab_prov["retrieved"],
                    "disease_release": vocab_prov["release"], "disease_source_sha256": vocab_prov["source_sha256"]}
            # CTD source-row identity keeps duplicate source records visible.
            row_key = digest(js([assoc_meta["sha256"], row]))
            ctx.append("genes.csv", row_key, gene)
            by_disease[disease_id].append(gene)
            association_counts[disease_id] += 1
            if gene["gene_symbol"]:
                gene_by_symbol[gene["gene_symbol"]].add(gene["gene_id"])

        # Read only the already-collected pathway layer; no pathway source is fetched.
        ctd_pathways = defaultdict(list)
        for row in read_csv(DATA / "pathway_ctd_gene_pathways.csv"):
            ctd_pathways[row["gene_symbol"]].append(row)
        wp_pathways = defaultdict(list)
        for row in read_csv(DATA / "pathway_wikipathways.csv"):
            if row.get("organism") == "Homo sapiens":
                wp_pathways[row["gene_symbol"]].append(row)
        reactome_by_accession = defaultdict(list)
        for row in read_csv(DATA / "pathway_reactome_uniprot.csv"):
            if row.get("pathway_species") == "Homo sapiens":
                reactome_by_accession[row["node_id"]].append(row)
        symbol_to_accessions = defaultdict(set)
        crosswalk_rows = defaultdict(list)
        for row in read_csv(DATA / "aop_event_proteins.csv"):
            if row.get("mapping_status") == "mapped" and row.get("taxon_id") == "9606" and row.get("hgnc_symbol") and row.get("uniprot"):
                symbol_to_accessions[row["hgnc_symbol"]].add(row["uniprot"])
                crosswalk_rows[(row["hgnc_symbol"], row["uniprot"])].append(row)
        target_symbols = {row["gene_symbol"] for row in read_csv(DATA / "pathway_target_nodes.csv")
                          if row.get("gene_symbol")}
        crosswalk_hash = file_sha256(DATA / "aop_event_proteins.csv")

        pathway_rows = 0
        for disease_id, disease in sorted(scoped.items()):
            for gene in by_disease.get(disease_id, ()):
                symbol = gene["gene_symbol"]
                # Keep every CTD association above, but limit pathway joins to
                # the project target universe to avoid an unnecessary full join.
                if symbol not in target_symbols:
                    continue
                sources = []
                for row in ctd_pathways.get(symbol, ()):
                    sources.append(("CTD", row, "", "exact_gene_symbol"))
                for row in wp_pathways.get(symbol, ()):
                    sources.append(("WikiPathways", row, "", "exact_gene_symbol"))
                for accession in sorted(symbol_to_accessions.get(symbol, ())):
                    for row in reactome_by_accession.get(accession, ()):
                        for crosswalk in crosswalk_rows[(symbol, accession)]:
                            sources.append(("Reactome", row, accession, "exact_HGNC_symbol_to_existing_AOP_UniProt_crosswalk", crosswalk))
                for source in sources:
                    pathway_db, row, accession, method = source[:4]
                    crosswalk = source[4] if len(source) == 5 else None
                    path_sha = row.get("source_sha256", "")
                    path_url = row.get("source_url", "")
                    path_retrieved = row.get("retrieved", "")
                    path_release = row.get("release", "")
                    if not all((path_sha, path_url, path_retrieved, path_release)):
                        raise ValueError(f"Existing pathway row missing provenance: {pathway_db}/{row.get('pathway_id')}")
                    source_urls = [assoc_prov["source_url"], vocab_prov["source_url"], path_url]
                    source_stamps = [assoc_prov["retrieved"], vocab_prov["retrieved"], path_retrieved]
                    releases = [assoc_prov["release"], vocab_prov["release"], path_release]
                    hashes = [assoc_prov["source_sha256"], vocab_prov["source_sha256"], path_sha]
                    if accession:
                        source_urls.extend([crosswalk.get("mapping_source_url", ""), crosswalk.get("source_url", "")])
                        source_stamps.append(crosswalk.get("retrieved", ""))
                        releases.append("not_versioned")
                        hashes.append(crosswalk_hash)
                    record = {"disease_id": disease_id, "disease_name": disease["disease_name"],
                              "tree_numbers_in_scope": disease["tree_numbers_in_scope"], "gene_id": gene["gene_id"],
                              "gene_symbol": symbol, "disease_evidence_type": gene["evidence_type"],
                              "pathway_id": row["pathway_id"], "pathway_name": row["pathway_name"],
                              "pathway_db": pathway_db, "pathway_species": row.get("pathway_species", row.get("organism", "Homo sapiens")),
                              "protein_accession": accession, "mapping_method": method,
                              "aop10_ao_seizure": disease["aop10_ao_seizure"], "db": "CTD disease genes;" + pathway_db,
                              "source_url": ";".join(source_urls), "retrieved": ";".join(source_stamps),
                              "release": ";".join(releases), "source_sha256": ";".join(hashes)}
                    ctx.append("gene_pathways.csv", digest(js([assoc_meta["sha256"], gene["disease_id"], gene["gene_id"],
                                                               gene["gene_symbol"], row.get("record_id", ""), accession])), record)
                    pathway_rows += 1

        # Every scoped disease gets exactly one mutually exclusive query status.
        status_counts = Counter()
        for token, disease in sorted(scoped.items()):
            did = disease["disease_id"]
            invalid = not re.fullmatch(r"(?:MESH:[A-Z0-9]+|OMIM:[0-9]+)", did or "")
            status = "mapping_failed" if invalid else "mapped" if association_counts[did] else "no_results"
            status_counts[status] += 1
            status_row = {"node_type": "disease", "node_id": did or token, "node_name": disease["disease_name"],
                          "status": status, "association_count": association_counts[did],
                          "gene_count": len({g["gene_id"] for g in by_disease.get(did, ()) if g["gene_id"]}),
                          "scope_roots": disease["scope_roots"], "db": "CTD",
                          "source_url": assoc_prov["source_url"] + ";" + vocab_prov["source_url"],
                          "retrieved": assoc_prov["retrieved"] + ";" + vocab_prov["retrieved"],
                          "release": assoc_prov["release"] + ";" + vocab_prov["release"],
                          "source_sha256": assoc_prov["source_sha256"] + ";" + vocab_prov["source_sha256"]}
            append_status(ctx, status_row, status)
        if sum(status_counts.values()) != len(scoped):
            raise AssertionError(f"Disease accounting failed: {dict(status_counts)} vs {len(scoped)}")
        print(js({"diseases": len(scoped), "status_counts": dict(status_counts),
                  "gene_association_rows": ctx.count("genes.csv"), "disease_gene_pathway_rows": ctx.count("gene_pathways.csv"),
                  "aop10_ao_mesh_id": MESH_SEIZURES, "pathway_sources_downloaded": 0}))
    finally:
        ctx.close()


if __name__ == "__main__":
    main()
