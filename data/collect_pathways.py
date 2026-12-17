"""Collect human pathway mappings for the project's protein, gene, and chemical nodes.

The collector snapshots official source files through collection_common.Context,
then emits append-safe CSVs. A cached source snapshot is reused on reruns.
"""
from __future__ import annotations

import csv
import gzip
import hashlib
import json
import re
import sys
from collections import defaultdict
from datetime import datetime
from email.utils import parsedate_to_datetime
from html.parser import HTMLParser
from pathlib import Path

import requests

from collection_common import Context, DATA, ROOT, now, js, digest

WP_INDEX = "https://data.wikipathways.org/current/gmt/"
WP_FILE_RE = re.compile(r"wikipathways-(\d{8})-gmt-Homo_sapiens\.gmt")
URLS = {
    "reactome_uniprot": "https://reactome.org/download/current/UniProt2Reactome.txt",
    "reactome_pathways": "https://reactome.org/download/current/ReactomePathways.txt",
    "reactome_hierarchy": "https://reactome.org/download/current/ReactomePathwaysRelation.txt",
    "ctd_gene_pathways": "https://ctdbase.org/reports/CTD_genes_pathways.tsv.gz",
    "ctd_chemical_pathways": "https://ctdbase.org/reports/CTD_chem_pathways_enriched.tsv.gz",
}
VERSION_URL = "https://reactome.org/ContentService/data/database/version"
MANIFEST = DATA / "pathway_source_manifest.json"


def read_rows(path: Path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        yield from csv.DictReader(f)


def iter_rows(path: Path, delimiter="\t", comments=()):
    with path.open("rb") as raw:
        magic = raw.read(2)
        raw.seek(0)
        if magic == b"\x1f\x8b":
            stream = gzip.open(raw, "rt", encoding="utf-8-sig", newline="")
        else:
            import io
            stream = io.TextIOWrapper(raw, encoding="utf-8-sig", newline="")
        with stream:
            for line in stream:
                if any(line.startswith(prefix) for prefix in comments):
                    continue
                yield next(csv.reader([line], delimiter=delimiter))


def sha256(path: Path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def release_date(meta):
    value = meta.get("last_modified", "")
    if not value:
        return ""
    return parsedate_to_datetime(value).date().isoformat()


def current_wikipathways_url(session):
    class Links(HTMLParser):
        def __init__(self):
            super().__init__()
            self.hrefs = []
        def handle_starttag(self, tag, attrs):
            href = dict(attrs).get("href", "")
            if WP_FILE_RE.fullmatch(href):
                self.hrefs.append(href)
    response = session.get(WP_INDEX, timeout=60)
    response.raise_for_status()
    links = Links()
    links.feed(response.text)
    if not links.hrefs:
        raise RuntimeError(f"Official WikiPathways current GMT index has no Homo sapiens GMT: {WP_INDEX}")
    filename = max(links.hrefs, key=lambda x: WP_FILE_RE.fullmatch(x).group(1))
    return WP_INDEX + filename, filename


def as_csv(path, delimiter="\t", comments=()):
    return iter_rows(path, delimiter=delimiter, comments=comments)


def main():
    manifest_old = json.loads(MANIFEST.read_text(encoding="utf-8")) if MANIFEST.exists() else {}
    context = Context(prefix="pathway_", include_raw=False, record_metadata=False)
    try:
        source_urls = dict(URLS)
        if "wikipathways" in manifest_old:
            wp_url = manifest_old["wikipathways"]["url"]
            wp_name = manifest_old["wikipathways"]["filename"]
        else:
            wp_url, wp_name = current_wikipathways_url(context.session)
        source_urls["wikipathways"] = wp_url

        downloaded = {}
        for key, url in source_urls.items():
            filename = "pathway_" + (wp_name if key == "wikipathways" else Path(url).name)
            path, info = context.download(url, filename, "pathways")
            downloaded[key] = {"path": path, "url": url, "filename": filename,
                               "sha256": info["sha256"], "retrieved": info["retrieved"],
                               "last_modified": info.get("last_modified", "")}

        if manifest_old.get("reactome_release"):
            reactome_release = manifest_old["reactome_release"]
            version_retrieved = manifest_old["reactome_version_retrieved"]
        else:
            version_response = context.request(VERSION_URL, stage="pathways", item="reactome_version")
            reactome_release = version_response.text.strip()
            version_retrieved = now()
        if not reactome_release.isdigit():
            raise RuntimeError(f"Unexpected Reactome release response: {reactome_release!r}")
        manifest = {
            "snapshot_created": manifest_old.get("snapshot_created", now()),
            "reactome_release": reactome_release,
            "reactome_version_url": VERSION_URL,
            "sources": {k: {kk: vv for kk, vv in v.items() if kk != "path"} for k, v in downloaded.items()},
        }
        # Stable timestamps are inherited from the cached download metadata.
        manifest["wikipathways"] = {"url": wp_url, "filename": wp_name,
             "retrieved": downloaded["wikipathways"]["retrieved"], "sha256": downloaded["wikipathways"]["sha256"]}
        manifest["reactome_version_retrieved"] = version_retrieved
        tmp_manifest = MANIFEST.with_suffix(".part")
        tmp_manifest.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        tmp_manifest.replace(MANIFEST)

        # Collect target inputs. ChEMBL UniProt values may contain complexes.
        accession_species = defaultdict(set)
        accession_keys = defaultdict(set)
        all_keys = set()
        for row in read_rows(DATA / "chembl_activities.csv"):
            key = row.get("inchikey", "").strip()
            if key:
                all_keys.add(key)
            species = (row.get("species") or "").strip()
            for accession in re.split(r"[;,]", row.get("target_uniprot", "") or ""):
                accession = accession.strip()
                if accession:
                    accession_species[accession].add(species)
                    if key:
                        accession_keys[accession].add(key)

        ctd_gene_rows = list(read_rows(DATA / "ctd_chem_gene.csv"))
        chemical_ids = defaultdict(set)
        chemical_ids_by_key = defaultdict(set)
        chemical_inputs = {}
        gene_species = defaultdict(set)
        for row in read_rows(DATA / "chemicals_master.csv"):
            key = (row.get("inchikey") or "").strip()
            if key:
                chemical_inputs[key] = {"name": row.get("canonical_name") or row.get("name") or "",
                                        "source": "chemicals_master"}
        ctd_chemical_mapping_rows = list(read_rows(DATA / "ctd_mapping.csv"))
        stressor_chemical_mapping_rows = list(read_rows(DATA / "stressor_ctd_mapping.csv"))
        chemical_mapping_urls = set()
        chemical_mapping_retrieved = set()
        for row in ctd_chemical_mapping_rows + stressor_chemical_mapping_rows:
            if row.get("source_url"):
                chemical_mapping_urls.update(row["source_url"].split(";"))
            if row.get("retrieved"):
                chemical_mapping_retrieved.add(row["retrieved"])
        for row in ctd_chemical_mapping_rows:
            key = (row.get("inchikey") or "").strip()
            cid = (row.get("chemical_id") or "").strip()
            if key and cid:
                chemical_ids_by_key[key].add(cid.removeprefix("MESH:"))
        for row in ctd_gene_rows:
            if row.get("organism_id") == "9606" and row.get("gene_name"):
                gene_species[row["gene_name"].strip()].add("Homo sapiens")

        # The stressor work is separate from the original 320-chemical collector.
        stressor_keys = set()
        stressor_by_name = {}
        unresolved_stressors = []
        for row in read_rows(DATA / "stressors_master.csv"):
            name = (row.get("substance_name") or "").strip()
            key = (row.get("inchikey") or "").strip()
            stressor_by_name[name] = {"key": key, "ids_code": row.get("ids_code", "")}
            if key:
                stressor_keys.add(key)
                chemical_inputs.setdefault(key, {"name": name, "source": "stressors_master"})
            else:
                unresolved_stressors.append(row)
        for row in read_rows(DATA / "stressor_chembl_activities.csv"):
            key = (row.get("inchikey") or "").strip()
            if key:
                stressor_keys.add(key)
            sp = (row.get("species") or "").strip()
            for accession in re.split(r"[;,]", row.get("target_uniprot", "") or ""):
                accession = accession.strip()
                if accession:
                    accession_species[accession].add(sp)
                    if key:
                        accession_keys[accession].add(key)
        stressor_gene_rows = list(read_rows(DATA / "stressor_ctd_chem_gene.csv"))
        for row in stressor_gene_rows:
            if row.get("organism_id") == "9606" and row.get("gene_name"):
                gene_species[row["gene_name"].strip()].add("Homo sapiens")
        for row in stressor_chemical_mapping_rows:
            key = (row.get("inchikey") or "").strip()
            cid = (row.get("chemical_id") or "").strip()
            if key:
                chemical_inputs.setdefault(key, {"name": row.get("chemical_name", ""), "source": "stressor_ctd_mapping"})
                if cid:
                    chemical_ids_by_key[key].add(cid.removeprefix("MESH:"))
        for key, ids in chemical_ids_by_key.items():
            if key in chemical_inputs and len(ids) == 1:
                chemical_ids[next(iter(ids))].add(key)

        mie_proteins = {}
        for row in read_rows(DATA / "aop_event_proteins.csv"):
            if row.get("ke_id") == "667" and row.get("uniprot"):
                accession = row["uniprot"].strip()
                mie_proteins[accession] = row.get("species", "")
                accession_species[accession].add(row.get("species", ""))
        if len(mie_proteins) != 12:
            raise RuntimeError(f"Expected 12 AOP MIE 667 UniProt nodes; found {len(mie_proteins)}")

        gene_symbols = set(gene_species)
        gene_ids_by_symbol = defaultdict(set)
        gene_symbols_by_id = defaultdict(set)
        for row in ctd_gene_rows + stressor_gene_rows:
            if row.get("organism_id") == "9606" and row.get("gene_name") and row.get("gene_id"):
                symbol, geneid = row["gene_name"].strip(), row["gene_id"].strip()
                gene_ids_by_symbol[symbol].add(geneid)
                gene_symbols_by_id[geneid].add(symbol)
        # Keep a stable input inventory for reproducibility and coverage checks.
        status_rows = []
        outputs = {
            "reactome_uniprot.csv": ["node_id", "input_species", "pathway_id", "pathway_name", "pathway_species", "pathway_hierarchy", "db", "release", "source_sha256", "source_url", "retrieved"],
            "reactome_pathways.csv": ["pathway_id", "pathway_name", "pathway_species", "parent_pathway_ids", "pathway_hierarchy", "db", "release", "source_sha256", "source_url", "retrieved"],
            "ctd_gene_pathways.csv": ["gene_id", "gene_symbol", "organism", "pathway_id", "pathway_name", "inference_score", "inference_gene_symbols", "pubmed_ids", "db", "release", "source_sha256", "source_url", "retrieved"],
            "ctd_chemical_pathways.csv": ["chemical_id", "chemical_name", "inchikeys", "pathway_id", "pathway_name", "p_value", "corrected_p_value", "inference_gene_count", "pathway_gene_count", "background_gene_count", "inference_gene_ids", "organism", "db", "release", "source_sha256", "source_url", "retrieved"],
            "wikipathways.csv": ["gene_symbol", "pathway_id", "pathway_name", "organism", "db", "release", "source_sha256", "source_url", "retrieved"],
            "target_nodes.csv": ["node_type", "node_id", "organisms", "chemical_keys", "input_sources", "db", "source_url", "retrieved", "release", "source_sha256"],
            "collection_status.csv": ["db", "node_type", "node_id", "organisms", "status", "pathway_count", "release", "source_sha256", "source_url", "retrieved"],
        }
        for name, columns in outputs.items():
            context.output(name, columns)

        # Reactome release data are human-filtered by taxonomy id 9606.
        mapping = defaultdict(list)
        for row in as_csv(downloaded["reactome_uniprot"]["path"]):
            if len(row) >= 6 and row[5] == "Homo sapiens":
                mapping[row[0]].append((row[1], row[3]))
        pathway_data = {}
        for row in as_csv(downloaded["reactome_pathways"]["path"]):
            if len(row) >= 3 and row[2] == "Homo sapiens":
                pathway_data[row[0]] = row[1]
        parents = defaultdict(set)
        for row in as_csv(downloaded["reactome_hierarchy"]["path"]):
            if len(row) >= 2 and row[0] in pathway_data and row[1] in pathway_data:
                parents[row[1]].add(row[0])

        def ancestry(pid):
            result = []
            seen = set()
            def walk(node):
                for parent in sorted(parents.get(node, ())):
                    if parent not in seen:
                        seen.add(parent)
                        walk(parent)
                        result.append(parent)
            walk(pid)
            return result

        reactome_meta = downloaded["reactome_uniprot"]
        release = reactome_release
        retrieved = manifest["reactome_version_retrieved"]
        for pid in sorted(pathway_data):
            chain = ancestry(pid)
            context.append("reactome_pathways.csv", digest(js([pid, release])), {
                "pathway_id": pid, "pathway_name": pathway_data[pid], "pathway_species": "Homo sapiens",
                "parent_pathway_ids": ";".join(chain), "pathway_hierarchy": " > ".join(pathway_data[x] for x in chain + [pid]),
                "db": "Reactome", "release": release,
                "source_sha256": ";".join(downloaded[k]["sha256"] for k in ("reactome_pathways", "reactome_hierarchy")),
                "source_url": downloaded["reactome_pathways"]["url"] + ";" + downloaded["reactome_hierarchy"]["url"], "retrieved": retrieved})
        accession_ids = set(accession_species) | set(mie_proteins)
        for accession in sorted(accession_ids):
            matches = sorted(set((pid, name) for pid, name in mapping.get(accession, ()) if pid in pathway_data))
            valid_accession = bool(re.fullmatch(r"[A-Z0-9][0-9][A-Z0-9]{3}[0-9](?:-[0-9]+)?", accession))
            status = "mapped" if matches else ("no_results" if valid_accession else "mapping_failed")
            status_rows.append(("Reactome", "UniProt", accession, status, len(matches), sorted(x for x in accession_species[accession] if x)))
            for pid, name in matches:
                chain = ancestry(pid)
                context.append("reactome_uniprot.csv", digest(js([accession, pid, release])), {
                    "node_id": accession, "input_species": ";".join(sorted(x for x in accession_species[accession] if x)),
                    "pathway_id": pid, "pathway_name": pathway_data.get(pid, name), "pathway_species": "Homo sapiens",
                    "pathway_hierarchy": " > ".join(pathway_data[x] for x in chain + [pid]), "db": "Reactome", "release": release,
                    "source_sha256": reactome_meta["sha256"], "source_url": reactome_meta["url"], "retrieved": retrieved})

        # CTD gene-pathway annotations. Only target human genes are emitted.
        ctd_gene_meta = downloaded["ctd_gene_pathways"]
        ctd_gene_release = release_date(ctd_gene_meta)
        gene_pathway_counts = defaultdict(int)
        for row in as_csv(ctd_gene_meta["path"], comments=("#",)):
            if len(row) < 4:
                continue
            # Official CTD columns: GeneSymbol, GeneID, PathwayName, PathwayID.
            symbol, geneid, pname, pid = row[0].strip(), row[1].strip(), row[2].strip(), row[3].strip()
            if symbol not in gene_symbols or not pid.startswith("REACT:"):
                continue
            gene_pathway_counts[symbol] += 1
            context.append("ctd_gene_pathways.csv", digest(js([geneid, pid, ctd_gene_meta["sha256"]])), {
                "gene_id": geneid, "gene_symbol": symbol, "organism": "Homo sapiens", "pathway_id": pid, "pathway_name": pname,
                "inference_score": "", "inference_gene_symbols": "", "pubmed_ids": "", "db": "CTD",
                "release": ctd_gene_release, "source_sha256": ctd_gene_meta["sha256"], "source_url": ctd_gene_meta["url"], "retrieved": ctd_gene_meta["retrieved"]})
        # WikiPathways human GMT. Gene symbols are exact tokens; no aliases inferred.
        wp_meta = downloaded["wikipathways"]
        wp_counts = defaultdict(int)
        with wp_meta["path"].open("rb") as raw:
            magic = raw.read(2); raw.seek(0)
            stream = gzip.open(raw, "rt", encoding="utf-8-sig", newline="") if magic == b"\x1f\x8b" else raw
            import io
            if stream is raw:
                stream = io.TextIOWrapper(raw, encoding="utf-8-sig", newline="")
            with stream:
                for line in stream:
                    fields = line.rstrip("\r\n").split("\t")
                    if len(fields) < 3:
                        continue
                    parts = fields[0].split("%")
                    pname = parts[0] if parts else ""
                    pathway_id = parts[2] if len(parts) > 2 else ""
                    organism = parts[3] if len(parts) > 3 else ""
                    if organism != "Homo sapiens":
                        continue
                    for geneid in fields[2:]:
                        for symbol in sorted(gene_symbols_by_id.get(geneid, ())):
                            wp_counts[symbol] += 1
                            context.append("wikipathways.csv", digest(js([symbol, pathway_id, wp_meta["sha256"]])), {
                                "gene_symbol": symbol, "pathway_id": pathway_id, "pathway_name": pname, "organism": organism,
                                "db": "WikiPathways", "release": wp_name.split("-")[1], "source_sha256": wp_meta["sha256"],
                                "source_url": wp_meta["url"], "retrieved": wp_meta["retrieved"]})

        # CTD chemical-pathway enrichment file, scoped to mapped project chemicals.
        chem_meta = downloaded["ctd_chemical_pathways"]
        ctd_chemical_release = release_date(chem_meta)
        chem_pathway_counts = defaultdict(int)
        queried_cids = set(chemical_ids)
        for row in as_csv(chem_meta["path"], comments=("#",)):
            if len(row) < 11:
                continue
            # Official CTD columns: ChemicalName, ChemicalID, CasRN, PathwayName,
            # PathwayID, PValue, CorrectedPValue, InferenceGeneCount,
            # PathwayGeneCount, BackgroundGeneCount, InferenceGeneIDs.
            cid = row[1].strip()
            pid = row[4].strip()
            if cid not in queried_cids or not pid.startswith("REACT:"):
                continue
            chem_pathway_counts[cid] += 1
            context.append("ctd_chemical_pathways.csv", digest(js([cid, pid, chem_meta["sha256"]])), {
                "chemical_id": cid, "chemical_name": row[0], "inchikeys": ";".join(sorted(chemical_ids[cid])),
                "pathway_id": pid, "pathway_name": row[3], "p_value": row[5], "corrected_p_value": row[6],
                "inference_gene_count": row[7], "pathway_gene_count": row[8], "background_gene_count": row[9],
                "inference_gene_ids": row[10],
                "organism": "Homo sapiens", "db": "CTD", "release": ctd_chemical_release, "source_sha256": chem_meta["sha256"],
                "source_url": chem_meta["url"], "retrieved": chem_meta["retrieved"]})

        # Coverage status: separate invalid/unresolved identifiers from valid queries with no rows.
        for symbol in sorted(gene_symbols):
            valid = bool(re.fullmatch(r"[A-Z][A-Z0-9-]*", symbol))
            for db, counts, meta in (("CTD", gene_pathway_counts, ctd_gene_meta), ("WikiPathways", wp_counts, wp_meta)):
                n = counts[symbol]
                status = "mapped" if n else ("no_results" if valid else "mapping_failed")
                status_rows.append((db, "gene_symbol", symbol, status, n, sorted(gene_species[symbol])))
        # Status is per scoped substance node (InChIKey), not per CTD source ID.
        # Ambiguous or absent CTD identifier joins are mapping failures; mapped IDs
        # with zero enrichment rows are no_results.
        for key, item in sorted(chemical_inputs.items()):
            ids = chemical_ids_by_key.get(key, set())
            if len(ids) == 1:
                cid = next(iter(ids))
                n = chem_pathway_counts[cid]
                status = "mapped" if n else "no_results"
                status_rows.append(("CTD", "chemical", key, status, n, ["Homo sapiens"]))
            else:
                status_rows.append(("CTD", "chemical", key, "mapping_failed", 0, []))
        for row in unresolved_stressors:
            status_rows.append(("CTD", "chemical", "UNRESOLVED:" + row.get("ids_code", ""), "mapping_failed", 0, []))

        source_by_query = {
            ("Reactome", "UniProt"): (reactome_meta["url"], retrieved, release, reactome_meta["sha256"]),
            ("CTD", "gene_symbol"): (ctd_gene_meta["url"], ctd_gene_meta["retrieved"], ctd_gene_release, ctd_gene_meta["sha256"]),
            ("WikiPathways", "gene_symbol"): (wp_meta["url"], wp_meta["retrieved"], wp_name.split("-")[1], wp_meta["sha256"]),
            ("CTD", "chemical"): (
                chem_meta["url"] + ";" + ";".join(sorted(chemical_mapping_urls)),
                chem_meta["retrieved"] + ";" + ";".join(sorted(chemical_mapping_retrieved)), ctd_chemical_release,
                chem_meta["sha256"] + ";" + sha256(DATA / "ctd_mapping.csv")),
        }
        # Stable target inventory supports exact node accounting by node type.
        targets = []
        accession_sources = defaultdict(set)
        for acc in accession_ids:
            accession_sources[acc].add("chembl_activities" if acc in accession_keys else "aop_or_stressor")
        for acc in sorted(accession_ids):
            targets.append(("uniprot", acc, ";".join(sorted(x for x in accession_species[acc] if x)), ";".join(sorted(accession_keys[acc])), ";".join(sorted(accession_sources[acc])), "Reactome"))
        for sym in sorted(gene_symbols):
            targets.append(("gene_symbol", sym, ";".join(sorted(gene_species[sym])), "", "CTD", "CTD;WikiPathways"))
        for key, item in sorted(chemical_inputs.items()):
            targets.append(("chemical", key, "Homo sapiens", key, item["source"], "CTD"))
        for row in unresolved_stressors:
            targets.append(("chemical", "UNRESOLVED:" + row.get("ids_code", ""), "", "", "stressors_master", "CTD"))
        target_url = "https://ctdbase.org/reports/CTD_chem_pathways_enriched.tsv.gz"
        for typ, node, orgs, keys, sources, dbs in targets:
            # The inventory row points at the official source relevant to its query type.
            if typ == "gene_symbol":
                gene_info = source_by_query[("CTD", typ)]
                wp_info = source_by_query[("WikiPathways", typ)]
                db, url, stamp, rel, h = ("CTD;WikiPathways", gene_info[0] + ";" + wp_info[0],
                    gene_info[1] + ";" + wp_info[1], "WikiPathways:" + wp_info[2], gene_info[3] + ";" + wp_info[3])
            else:
                query_type = "UniProt" if typ == "uniprot" else typ
                db = "Reactome" if typ == "uniprot" else "CTD"
                url, stamp, rel, h = source_by_query[(db, query_type)]
            context.append("target_nodes.csv", digest(js([typ, node])), {
                "node_type": typ, "node_id": node, "organisms": orgs, "chemical_keys": keys, "input_sources": sources,
                "db": db, "source_url": url, "retrieved": stamp, "release": rel, "source_sha256": h})

        for db, typ, node, status, n, organisms in status_rows:
            node_type_key = "UniProt" if typ == "UniProt" else typ
            url, stamp, rel, h = source_by_query[(db, node_type_key)]
            context.append("collection_status.csv", digest(js([db, typ, node])), {
                "db": db, "node_type": typ, "node_id": node, "organisms": ";".join(organisms),
                "status": status, "pathway_count": n, "release": rel, "source_sha256": h,
                "source_url": url, "retrieved": stamp})

        # Reconcile intended node counts with disjoint status categories.
        status_counts = defaultdict(lambda: defaultdict(int))
        for db, typ, node, status, n, org in status_rows:
            status_counts[(db, typ)][status] += 1
        expected = {("Reactome", "UniProt"): len(accession_ids),
                    ("CTD", "gene_symbol"): len(gene_symbols),
                    ("WikiPathways", "gene_symbol"): len(gene_symbols),
                    ("CTD", "chemical"): len(chemical_inputs) + len(unresolved_stressors)}
        for key, total in expected.items():
            bucket = status_counts[key]
            if sum(bucket.get(x, 0) for x in ("mapped", "mapping_failed", "no_results")) != total:
                raise AssertionError(f"Node accounting failed for {key}: {dict(bucket)} != {total}")
        print(json.dumps({"release_reactome": reactome_release, "release_wikipathways": wp_name.split("-")[1],
                          "uniprot_nodes": len(accession_ids), "gene_symbol_nodes": len(gene_symbols),
                          "ctd_chemical_nodes": expected[("CTD", "chemical")],
                          "mie667_uniprot": sorted(mie_proteins), "status_counts": {str(k): dict(v) for k, v in status_counts.items()},
                          "rows": {n: context.count(n) for n in outputs}}, ensure_ascii=False, indent=2))
    finally:
        context.close()


if __name__ == "__main__":
    main()
