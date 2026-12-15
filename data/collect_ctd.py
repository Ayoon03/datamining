"""Download official CTD bulk files, resolve exact identifiers, stream-filter rows."""
import argparse
import csv
import gzip
import re
import time
from collections import Counter, defaultdict
from collection_common import Context, DATA, digest, js, master

BASE = "https://ctdbase.org/reports/"
FILES = ["CTD_chemicals.tsv.gz", "CTD_chem_gene_ixns.tsv.gz", "CTD_chemicals_diseases.tsv.gz"]
MAP_FIELDS = ["cid", "inchikey", "chemical_id", "chemical_name", "ctd_cas", "ctd_cid", "ctd_inchikey",
              "mapping_method", "mapping_status", "source_url", "retrieved"]
COMMON = ["chemical_id", "chemical_name", "cid", "inchikey", "interaction_type", "organism", "pmid", "source_url", "retrieved"]
GENE_FIELDS = COMMON + ["gene_id", "gene_name", "organism_id", "interaction", "gene_forms", "mapping_method", "mapping_status", "raw_ctd_json"]
DISEASE_FIELDS = COMMON + ["disease_id", "disease_name", "evidence_type", "inference_gene_symbol", "inference_score", "omim_ids", "mapping_method", "mapping_status", "raw_ctd_json"]


def tsv_rows(path):
    header = None
    with gzip.open(path, "rt", encoding="utf-8", newline="") as f:
        for line in f:
            if line.startswith("#"):
                if line.startswith("# ChemicalName\t"):
                    header = line[2:].rstrip("\r\n").split("\t")
                continue
            if not line.strip():
                continue
            if header is None:
                raise ValueError("CTD field header missing")
            values = next(csv.reader([line], delimiter="\t", quoting=csv.QUOTE_NONE))
            if len(values) != len(header):
                raise ValueError(f"CTD schema mismatch {len(values)}/{len(header)}")
            yield dict(zip(header, values))


def tokens(value, prefix=""):
    return {v.removeprefix(prefix) for v in value.split("|") if v}


def run(ctx):
    ctx.output("ctd_mapping.csv", MAP_FIELDS)
    gene_fields = GENE_FIELDS if ctx.include_raw else [field for field in GENE_FIELDS if field != "raw_ctd_json"]
    disease_fields = DISEASE_FIELDS if ctx.include_raw else [field for field in DISEASE_FIELDS if field != "raw_ctd_json"]
    ctx.output("ctd_chem_gene.csv", gene_fields)
    ctx.output("ctd_chem_disease.csv", disease_fields)
    all_compounds = master(ctx.master_path)
    compounds = [row for row in all_compounds if row.get("inchikey") and row.get("pubchem_cid")]
    for row in all_compounds:
        if not row.get("inchikey") or not row.get("pubchem_cid"):
            item = "unresolved:" + (row.get("aop_stressor_id") or row.get("ids_code", ""))
            if not ctx.skip("ctd", item):
                ctx.mark("ctd", item, "unresolved_mapping", row.get("source_url") or row.get("aop_source_url") or BASE,
                         mapping_status=row.get("mapping_status", ""))
    by_key = {r["inchikey"]: r for r in compounds}
    by_cid = {r["pubchem_cid"]: r for r in compounds}
    by_cas = defaultdict(list)
    for r in compounds:
        for cas in r["cas"].split(";"):
            if re.fullmatch(r"[0-9]{2,7}-[0-9]{2}-[0-9]", cas):
                by_cas[cas].append(r)
    mappings = defaultdict(list)
    matched_keys = set()
    totals = {}
    try:
        path, meta = ctx.download(BASE + FILES[0], FILES[0], "ctd")
        n = 0
        for chemical in tsv_rows(path):
            n += 1
            candidates = {}
            for key in tokens(chemical.get("InChIKey", ""), "InChIKey:"):
                if key in by_key:
                    candidates[key] = (by_key[key], "exact_full_inchikey")
            for cid in tokens(chemical.get("PubChemCID", ""), "CID:"):
                if cid in by_cid:
                    comp = by_cid[cid]
                    candidates.setdefault(comp["inchikey"], (comp, "exact_pubchem_cid"))
            for cas in tokens(chemical.get("CasRN", "")):
                for comp in by_cas.get(cas, []):
                    candidates.setdefault(comp["inchikey"], (comp, "exact_cas_only_unverified_structure"))
            for key, (comp, method) in candidates.items():
                source_keys = tokens(chemical.get("InChIKey", ""), "InChIKey:")
                source_cids = tokens(chemical.get("PubChemCID", ""), "CID:")
                conflict = (source_keys and key not in source_keys) or (
                    method == "exact_cas_only_unverified_structure" and source_cids and comp["pubchem_cid"] not in source_cids)
                status = "identifier_conflict_not_used" if conflict else comp["mapping_status"]
                row = dict(cid=comp["pubchem_cid"], inchikey=key, chemical_id=chemical["ChemicalID"], chemical_name=chemical["ChemicalName"],
                           ctd_cas=chemical.get("CasRN", ""), ctd_cid=chemical.get("PubChemCID", ""), ctd_inchikey=chemical.get("InChIKey", ""),
                           mapping_method=method, mapping_status=status, source_url=meta["source_url"], retrieved=meta["retrieved"])
                ctx.append("ctd_mapping.csv", key + ":" + chemical["ChemicalID"], row)
                if not conflict:
                    mappings[chemical["ChemicalID"].removeprefix("MESH:")].append((comp, method))
                    matched_keys.add(key)
        totals[FILES[0]] = n
        for comp in compounds:
            if comp["inchikey"] not in matched_keys:
                ctx.append("ctd_mapping.csv", comp["inchikey"] + ":no_accepted_mapping", dict(
                    cid=comp["pubchem_cid"], inchikey=comp["inchikey"], chemical_id="", chemical_name="", ctd_cas="", ctd_cid="", ctd_inchikey="",
                    mapping_method="no_accepted_identifier_match", mapping_status=comp["mapping_status"], source_url=meta["source_url"], retrieved=meta["retrieved"]))
        print(f"[ctd] mapped {len(matched_keys)}/{len(compounds)} master structures; vocabulary {n:,} rows", flush=True)
        counts = {key: Counter() for key in by_key}
        for filename, output, kind in [(FILES[1], "ctd_chem_gene.csv", "gene"), (FILES[2], "ctd_chem_disease.csv", "disease")]:
            if ctx.skip("ctd_file", filename):
                print(f"[ctd] skip completed bulk filter {filename}", flush=True)
                continue
            path, meta = ctx.download(BASE + filename, filename, "ctd")
            n = matched_rows = 0
            started = time.monotonic()
            for raw in tsv_rows(path):
                n += 1
                for comp, method in mappings.get(raw["ChemicalID"].removeprefix("MESH:"), []):
                    base = dict(chemical_id=raw["ChemicalID"], chemical_name=raw["ChemicalName"], cid=comp["pubchem_cid"], inchikey=comp["inchikey"],
                                interaction_type=raw.get("InteractionActions", "") if kind == "gene" else raw.get("DirectEvidence", ""),
                                organism=raw.get("Organism", "") if kind == "gene" else raw.get("OrganismTerms", ""),
                                pmid=raw.get("PubMedIDs", ""), source_url=meta["source_url"], retrieved=meta["retrieved"],
                                mapping_method=method, mapping_status=comp["mapping_status"])
                    if ctx.include_raw:
                        base["raw_ctd_json"] = js(raw)
                    if kind == "gene":
                        base.update(gene_id=raw.get("GeneID", ""), gene_name=raw.get("GeneSymbol", ""), organism_id=raw.get("OrganismID", ""),
                                    interaction=raw.get("Interaction", ""), gene_forms=raw.get("GeneForms", ""))
                    else:
                        base.update(disease_id=raw.get("DiseaseID", ""), disease_name=raw.get("DiseaseName", ""),
                                    evidence_type="direct" if raw.get("DirectEvidence") else "inferred" if raw.get("InferenceGeneSymbol") else "unspecified",
                                    inference_gene_symbol=raw.get("InferenceGeneSymbol", ""), inference_score=raw.get("InferenceScore", ""), omim_ids=raw.get("OmimIDs", ""))
                    # Source line number is retained in the identity so identical source rows aren't silently removed.
                    ctx.append(output, f"{meta['sha256']}:{n}:{comp['inchikey']}", base)
                    counts[comp["inchikey"]][kind] += 1
                    matched_rows += 1
                if n % 100000 == 0 or time.monotonic() - started > 20:
                    print(f"[ctd] {kind}: scanned {n:,}, output {ctx.count(output):,}", flush=True)
                    started = time.monotonic()
            totals[filename] = n
            ctx.mark("ctd_file", filename, "done", meta["source_url"], scanned=n, matched_rows=matched_rows, sha256=meta["sha256"])
        # Use saved CSVs to reconcile per-master counts even after a restart.
        counts = {key: Counter() for key in by_key}
        for output, kind in [("ctd_chem_gene.csv", "gene"), ("ctd_chem_disease.csv", "disease")]:
            with ctx.output_path(output).open(encoding="utf-8-sig", newline="") as f:
                for row in csv.DictReader(f):
                    counts[row["inchikey"]][kind] += 1
        for comp in compounds:
            key = comp["inchikey"]
            if not ctx.skip("ctd", key):
                status = "done" if sum(counts[key].values()) else "no_records" if key in matched_keys else "no_mapping"
                ctx.mark("ctd", key, status, BASE, **counts[key])
    except Exception as exc:
        ctx.error("ctd", "bulk_filter", BASE, exc)
        ctx.mark("ctd", "bulk_filter", "failed", BASE, error=str(exc))
    return ctx.finish("ctd", ["ctd_chem_gene.csv", "ctd_chem_disease.csv", "ctd_mapping.csv"],
                      "320개 후보와 연결된 모든 chemical-gene / chemical-disease 레코드는?",
                      "공식 벌크 파일 스트리밍; 정확한 InChIKey/CID/CAS 근거 보존; 식별자 충돌 제외; 직접 근거와 추론 구분",
                      [BASE + x for x in FILES], {"bulk_rows_scanned": totals, "matched_master_keys": len(matched_keys)})


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--retry-failed", action="store_true")
    context = Context(parser.parse_args().retry_failed)
    try:
        run(context)
    finally:
        context.close()
