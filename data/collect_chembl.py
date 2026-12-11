"""Exact full-InChIKey ChEMBL collection; no salt/parent or mechanism inference."""
import argparse
import json
from urllib.parse import urljoin
from collection_common import Context, DATA, batches, digest, js, master, now

BASE = "https://www.ebi.ac.uk/chembl/api/data/"
ACT_FIELDS = ["cid", "inchikey", "chembl_id", "assay_id", "target_uniprot", "target_name", "species",
              "measure", "value", "unit", "pchembl", "pmid", "source_url", "retrieved",
              "activity_id", "relation", "assay_type", "target_chembl_id", "target_type",
              "standard_measure", "standard_relation", "standard_value", "standard_unit",
              "activity_comment", "data_validity_comment", "mapping_status", "raw_activity_json"]


def pages(ctx, resource, params, stage, item):
    url = BASE + resource + ".json"
    params = dict(params, limit=1000)
    total, seen = None, 0
    plural = {"activity": "activities", "molecule": "molecules", "target": "targets", "document": "documents"}[resource]
    while url:
        response = ctx.get_json(url, params, stage=stage, item=item)
        data = response["payload"]
        if total is None:
            total = data["page_meta"]["total_count"]
        seen += len(data[plural])
        yield data[plural], response
        nxt = data["page_meta"].get("next")
        url = urljoin(BASE, nxt) if nxt else None
        params = None
    if seen != total:
        raise ValueError(f"Pagination mismatch {resource}: {seen}/{total}")


def lookup(ctx, resource, identifiers, cache):
    todo = sorted(set(x for x in identifiers if x and x not in cache))
    for group in batches(todo, 50):
        field = "target_chembl_id" if resource == "target" else "document_chembl_id"
        for rows, response in pages(ctx, resource, {field + "__in": ",".join(group)}, "chembl", resource):
            for row in rows:
                cache[row[field]] = row
        missing = set(group) - set(cache)
        if missing:
            raise ValueError(f"Missing {resource} metadata: {sorted(missing)}")


def run(ctx):
    compounds = master()
    ctx.output("chembl_activities.csv", ACT_FIELDS)
    ctx.output("no_chembl.csv", ["cid", "inchikey", "substance_name", "reason", "mapping_status", "source_url", "retrieved"])
    ctx.output("chembl_molecules.csv", ["cid", "inchikey", "chembl_id", "pref_name", "mapping_method", "mapping_status", "source_url", "retrieved"])
    matched = {}
    # The mapping responses are cached; revisiting them never requires a new call.
    for i, group in enumerate(batches(compounds, 20), 1):
        keys = [r["inchikey"] for r in group]
        try:
            found = {}
            for molecules, response in pages(ctx, "molecule", {"molecule_structures__standard_inchi_key__in": ",".join(keys)}, "chembl", f"molecules {i}"):
                for molecule in molecules:
                    key = (molecule.get("molecule_structures") or {}).get("standard_inchi_key")
                    if key in keys:
                        found.setdefault(key, []).append((molecule, response))
            for compound in group:
                key = compound["inchikey"]
                entries = found.get(key, [])
                matched[key] = [m[0]["molecule_chembl_id"] for m in entries]
                if not entries:
                    ctx.append("no_chembl.csv", key, dict(cid=compound["pubchem_cid"], inchikey=key,
                        substance_name=compound["substance_name"], reason="no_exact_full_inchikey_match",
                        mapping_status=compound["mapping_status"], source_url=response["source_url"], retrieved=response["retrieved"]))
                    if not ctx.skip("chembl", key):
                        ctx.mark("chembl", key, "no_match", response["source_url"], activities=0)
                for molecule, provenance in entries:
                    ctx.append("chembl_molecules.csv", key + ":" + molecule["molecule_chembl_id"], dict(
                        cid=compound["pubchem_cid"], inchikey=key, chembl_id=molecule["molecule_chembl_id"],
                        pref_name=molecule.get("pref_name"), mapping_method="exact_full_inchikey",
                        mapping_status=compound["mapping_status"], source_url=provenance["source_url"], retrieved=provenance["retrieved"]))
            print(f"[chembl] molecule mapping {min(i * 20, len(compounds))}/{len(compounds)}", flush=True)
        except Exception as exc:
            for compound in group:
                ctx.error("chembl", compound["inchikey"], BASE + "molecule.json", exc)
                ctx.mark("chembl", compound["inchikey"], "failed", BASE + "molecule.json", error=str(exc))
    targets, documents = {}, {}
    todo = [r for r in compounds if matched.get(r["inchikey"]) and not ctx.skip("chembl", r["inchikey"])]
    finished = len(compounds) - len(todo)
    for group in batches(todo, 10):
        by_chembl = {}
        for compound in group:
            for molecule_id in matched[compound["inchikey"]]:
                by_chembl.setdefault(molecule_id, []).append(compound)
        counts = {r["inchikey"]: 0 for r in group}
        try:
            page_no = 0
            for activities, response in pages(ctx, "activity", {"molecule_chembl_id__in": ",".join(sorted(by_chembl)), "order_by": "activity_id"}, "chembl", f"activities {finished}/{len(compounds)}"):
                page_no += 1
                lookup(ctx, "target", [a["target_chembl_id"] for a in activities], targets)
                lookup(ctx, "document", [a.get("document_chembl_id") for a in activities], documents)
                for activity in activities:
                    target = targets[activity["target_chembl_id"]]
                    document = documents.get(activity.get("document_chembl_id"), {})
                    accessions = sorted({c["accession"] for c in target.get("target_components", []) if c.get("accession")})
                    for compound in by_chembl[activity["molecule_chembl_id"]]:
                        key = compound["inchikey"]
                        output = dict(cid=compound["pubchem_cid"], inchikey=key, chembl_id=activity["molecule_chembl_id"],
                            assay_id=activity["assay_chembl_id"], target_uniprot=";".join(accessions),
                            target_name=target.get("pref_name"), species=activity.get("target_organism"),
                            measure=activity.get("type"), value=activity.get("value"), unit=activity.get("units"),
                            pchembl=activity.get("pchembl_value"), pmid=document.get("pubmed_id"),
                            source_url=BASE + "activity/" + str(activity["activity_id"]) + ".json", retrieved=response["retrieved"],
                            activity_id=activity["activity_id"], relation=activity.get("relation"), assay_type=activity.get("assay_type"),
                            target_chembl_id=activity["target_chembl_id"], target_type=target.get("target_type"),
                            standard_measure=activity.get("standard_type"), standard_relation=activity.get("standard_relation"),
                            standard_value=activity.get("standard_value"), standard_unit=activity.get("standard_units"),
                            activity_comment=activity.get("activity_comment"), data_validity_comment=activity.get("data_validity_comment"),
                            mapping_status=compound["mapping_status"], raw_activity_json=js(activity))
                        ctx.append("chembl_activities.csv", key + ":" + str(activity["activity_id"]), output)
                        counts[key] += 1
                print(f"[chembl] activities page {page_no}, total CSV rows={ctx.count('chembl_activities.csv'):,}, compounds {finished}/{len(compounds)}", flush=True)
            for compound in group:
                key = compound["inchikey"]
                ctx.mark("chembl", key, "done" if counts[key] else "no_activities", BASE + "activity.json",
                         activities=counts[key], chembl_ids=matched[key])
        except Exception as exc:
            ctx.error("chembl", "activity_batch", BASE + "activity.json", exc)
            for compound in group:
                ctx.mark("chembl", compound["inchikey"], "partial" if counts[compound["inchikey"]] else "failed", BASE + "activity.json", error=str(exc))
        finished += len(group)
        print(f"[chembl] finished {finished}/{len(compounds)}", flush=True)
    return ctx.finish("chembl", ["chembl_activities.csv", "no_chembl.csv", "chembl_molecules.csv"],
        "320개 후보의 정확한 InChIKey에 대응하는 모든 활동·표적·UniProt·문헌은?",
        "ChEMBL REST, 전체 페이지·전체 종·원측정값과 표준값 분리, 결합을 억제로 변환하지 않음",
        [BASE + "molecule.json", BASE + "activity.json", BASE + "target.json", BASE + "document.json"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--retry-failed", action="store_true")
    args = parser.parse_args()
    context = Context(args.retry_failed)
    try:
        run(context)
    finally:
        context.close()
