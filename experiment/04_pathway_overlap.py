"""Supplementary pathway overlap for 22 active chemicals and seven AOP stressors."""
from __future__ import annotations

import csv
import hashlib
import json
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
RESULTS = ROOT / "experiment" / "results"


def read_csv(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def normalize_pathway_id(pathway_id):
    """Strip the CTD namespace for comparison without losing source IDs."""
    return pathway_id.removeprefix("REACT:")


def write_csv(path, columns, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".part")
    with tmp.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=columns, extrasaction="raise", lineterminator="\n")
        w.writeheader()
        for row in rows:
            w.writerow(row)
        f.flush()
    tmp.replace(path)


def main():
    membership = [r for r in read_csv(RESULTS / "mie667_membership.csv") if r["call"] == "included"]
    if len(membership) != 22:
        raise AssertionError(f"Expected unchanged active set of 22; found {len(membership)}")
    stressors = read_csv(DATA / "stressors_master.csv")
    if len(stressors) != 7:
        raise AssertionError(f"Expected unchanged AOP stressor set of 7; found {len(stressors)}")

    reactome = read_csv(DATA / "pathway_reactome_uniprot.csv")
    ctd_chemical = read_csv(DATA / "pathway_ctd_chemical_pathways.csv")
    status = read_csv(DATA / "pathway_collection_status.csv")
    pathways = read_csv(DATA / "pathway_reactome_pathways.csv")
    pathway_name = {normalize_pathway_id(r["pathway_id"]): r["pathway_name"] for r in pathways}
    accession_to_pathways = defaultdict(set)
    reactome_prov = {}
    for row in reactome:
        pid = normalize_pathway_id(row["pathway_id"])
        accession_to_pathways[row["node_id"]].add(pid)
        reactome_prov[pid] = row
    chemical_to_pathways = defaultdict(set)
    ctd_prov = {}
    ctd_original_ids = defaultdict(set)
    for row in ctd_chemical:
        pid = normalize_pathway_id(row["pathway_id"])
        for key in filter(None, row["inchikeys"].split(";")):
            chemical_to_pathways[key].add(pid)
            ctd_prov[(key, pid)] = row
            ctd_original_ids[(key, pid)].add(row["pathway_id"])

    active_targets = {r["inchikey"]: set(filter(None, r["active_proteins"].split(";"))) for r in membership}
    stressor_targets = defaultdict(set)
    for row in read_csv(DATA / "stressor_chembl_activities.csv"):
        key = row.get("inchikey", "").strip()
        if key:
            stressor_targets[key].update(x.strip() for x in row.get("target_uniprot", "").split(";") if x.strip())

    # edge_kind records whether a pathway is linked by a protein target observed
    # in ChEMBL or by the CTD chemical-pathway enrichment relation.
    edges = {}
    for compound in membership:
        key = compound["inchikey"]
        for accession in sorted(active_targets.get(key, ())):
            for pid in sorted(accession_to_pathways.get(accession, ())):
                prov = reactome_prov[pid]
                edges[(key, pid, "observed")] = {
                    "chemical_name": compound["substance_name"], "inchikey": key, "node_id": accession,
                    "pathway_id": pid, "pathway_id_original": prov["pathway_id"],
                    "pathway_name": pathway_name.get(pid, ""), "edge_kind": "observed",
                    "db": "Reactome", "release": prov["release"], "source_sha256": prov["source_sha256"],
                    "source_url": prov["source_url"], "retrieved": prov["retrieved"]}
        for pid in sorted(chemical_to_pathways.get(key, ())):
            prov = ctd_prov[(key, pid)]
            edges[(key, pid, "inferred")] = {
                "chemical_name": compound["substance_name"], "inchikey": key, "node_id": prov["chemical_id"],
                "pathway_id": pid, "pathway_id_original": ";".join(sorted(ctd_original_ids[(key, pid)])),
                "pathway_name": pathway_name.get(pid) or prov["pathway_name"], "edge_kind": "inferred", "db": "CTD",
                "release": prov["release"], "source_sha256": prov["source_sha256"],
                "source_url": prov["source_url"], "retrieved": prov["retrieved"]}
    for compound in stressors:
        key = compound.get("inchikey", "").strip()
        if not key:
            continue
        for accession in sorted(stressor_targets.get(key, ())):
            for pid in sorted(accession_to_pathways.get(accession, ())):
                prov = reactome_prov[pid]
                edges[(key, pid, "observed")] = {
                    "chemical_name": compound["substance_name"], "inchikey": key, "node_id": accession,
                    "pathway_id": pid, "pathway_id_original": prov["pathway_id"],
                    "pathway_name": pathway_name.get(pid, ""), "edge_kind": "observed",
                    "db": "Reactome", "release": prov["release"], "source_sha256": prov["source_sha256"],
                    "source_url": prov["source_url"], "retrieved": prov["retrieved"]}
        for pid in sorted(chemical_to_pathways.get(key, ())):
            prov = ctd_prov[(key, pid)]
            edges[(key, pid, "inferred")] = {
                "chemical_name": compound["substance_name"], "inchikey": key, "node_id": prov["chemical_id"],
                "pathway_id": pid, "pathway_id_original": ";".join(sorted(ctd_original_ids[(key, pid)])),
                "pathway_name": pathway_name.get(pid) or prov["pathway_name"], "edge_kind": "inferred", "db": "CTD",
                "release": prov["release"], "source_sha256": prov["source_sha256"],
                "source_url": prov["source_url"], "retrieved": prov["retrieved"]}

    write_csv(RESULTS / "pathway_edges.csv",
              ["chemical_name", "inchikey", "node_id", "pathway_id", "pathway_id_original", "pathway_name", "edge_kind", "db", "release", "source_sha256", "source_url", "retrieved"],
              [edges[k] for k in sorted(edges)])

    by_key_path_kind = defaultdict(set)
    by_key_path_original = defaultdict(set)
    for key, pid, kind in edges:
        by_key_path_kind[(key, pid)].add(kind)
        by_key_path_original[(key, pid)].add(edges[(key, pid, kind)]["pathway_id_original"])
    overlap = []
    common = []
    edge_meta = {"Reactome": None, "CTD": None}
    for row in reactome:
        edge_meta["Reactome"] = row
        break
    for row in ctd_chemical:
        edge_meta["CTD"] = row
        break
    all_source_url = ";".join(edge_meta[x]["source_url"] for x in ("Reactome", "CTD") if edge_meta[x])
    all_retrieved = ";".join(edge_meta[x]["retrieved"] for x in ("Reactome", "CTD") if edge_meta[x])
    all_hashes = ";".join(edge_meta[x]["source_sha256"] for x in ("Reactome", "CTD") if edge_meta[x])
    all_releases = ";".join(edge_meta[x]["release"] for x in ("Reactome", "CTD") if edge_meta[x])
    for active in membership:
        akey = active["inchikey"]
        apaths = {pid for key, pid in by_key_path_kind if key == akey}
        for stressor in stressors:
            skey = (stressor.get("inchikey") or "").strip()
            spaths = {pid for key, pid in by_key_path_kind if skey and key == skey}
            shared = sorted(apaths & spaths)
            overlap.append({
                "active_name": active["substance_name"], "active_inchikey": akey,
                "stressor_name": stressor["substance_name"], "stressor_inchikey": skey,
                "active_pathway_count": len(apaths), "stressor_pathway_count": len(spaths),
                "shared_pathway_count": len(shared), "shared_pathway_ids": ";".join(shared),
                "shared_pathway_ids_original": ";".join(sorted({original for pid in shared for original in
                    by_key_path_original[(akey, pid)] | by_key_path_original[(skey, pid)]})),
                "shared_pathway_names": ";".join(pathway_name.get(pid, "") for pid in shared),
                "edge_kind": "shared observed/inferred pathway membership", "db": "Reactome;CTD",
                "release": all_releases, "source_sha256": all_hashes, "source_url": all_source_url,
                "retrieved": all_retrieved})
            for pid in shared:
                a_kinds = sorted(by_key_path_kind[(akey, pid)])
                s_kinds = sorted(by_key_path_kind[(skey, pid)])
                common.append({
                    "active_name": active["substance_name"], "active_inchikey": akey,
                    "stressor_name": stressor["substance_name"], "stressor_inchikey": skey,
                    "pathway_id": pid,
                    "pathway_id_original": ";".join(sorted(by_key_path_original[(akey, pid)] | by_key_path_original[(skey, pid)])),
                    "active_pathway_id_original": ";".join(sorted(by_key_path_original[(akey, pid)])),
                    "stressor_pathway_id_original": ";".join(sorted(by_key_path_original[(skey, pid)])),
                    "pathway_name": pathway_name.get(pid, "") or ctd_prov.get((akey, pid), {}).get("pathway_name", "") or ctd_prov.get((skey, pid), {}).get("pathway_name", ""),
                    "active_edge_kind": ";".join(a_kinds), "stressor_edge_kind": ";".join(s_kinds),
                    "edge_kind": ";".join(sorted(set(a_kinds + s_kinds))), "db": "Reactome;CTD",
                    "release": all_releases, "source_sha256": all_hashes, "source_url": all_source_url,
                    "retrieved": all_retrieved})
    if len(overlap) != 154:
        raise AssertionError(f"Expected 154 active/stressor pairs; got {len(overlap)}")
    write_csv(RESULTS / "pathway_overlap.csv", list(overlap[0]), overlap)
    write_csv(RESULTS / "pathway_common_pathways.csv", list(common[0]) if common else [
        "active_name", "active_inchikey", "stressor_name", "stressor_inchikey", "pathway_id", "pathway_id_original",
        "active_pathway_id_original", "stressor_pathway_id_original", "pathway_name",
        "active_edge_kind", "stressor_edge_kind", "edge_kind", "db", "release", "source_sha256", "source_url", "retrieved"], common)

    statuses = {(r["db"], r["node_id"]): r for r in status if r["node_type"] == "UniProt"}
    mie = [r for r in read_csv(DATA / "aop_event_proteins.csv") if r["ke_id"] == "667" and r.get("uniprot")]
    mie_rows = []
    for row in sorted(mie, key=lambda x: x["uniprot"]):
        accession = row["uniprot"]
        matches = sorted(accession_to_pathways.get(accession, ()))
        state = statuses.get(("Reactome", accession), {})
        mie_rows.append({"uniprot": accession, "species": row["species"], "hgnc_symbol": row.get("hgnc_symbol", ""),
                         "query_status": state.get("status", "mapping_failed"), "pathway_count": len(matches),
                         "pathway_ids": ";".join(matches), "pathway_names": ";".join(pathway_name.get(p, "") for p in matches),
                         "db": "Reactome", "release": state.get("release", ""), "source_sha256": state.get("source_sha256", ""),
                         "source_url": state.get("source_url", ""), "retrieved": state.get("retrieved", "")})
    if len(mie_rows) != 12:
        raise AssertionError(f"Expected 12 MIE 667 UniProt lookup rows; got {len(mie_rows)}")
    common_keys = [(r["active_inchikey"], r["stressor_inchikey"], r["pathway_id"]) for r in common]
    if len(common_keys) != len(set(common_keys)):
        raise AssertionError("Duplicate aggregate active/stressor/pathway rows remain")
    if any(not r["pathway_name"].strip() for r in common):
        raise AssertionError("A shared pathway is missing its Reactome pathway name")
    pair_counts = defaultdict(int)
    for r in common:
        pair_counts[(r["stressor_name"], r["active_name"])] += 1
    if pair_counts and max(pair_counts, key=pair_counts.get) != ("Endosulfan", "PENTOBARBITAL"):
        raise AssertionError(f"Unexpected top pair by shared pathways: {max(pair_counts, key=pair_counts.get)}")
    write_csv(RESULTS / "pathway_mie667.csv", list(mie_rows[0]), mie_rows)
    print("MIE 667 UniProt pathway lookup (Reactome human release)")
    print("UniProt | Species | Status | Pathways")
    for r in mie_rows:
        print(f"{r['uniprot']} | {r['species']} | {r['query_status']} | {r['pathway_count']} | {r['pathway_ids']}")
    print(f"Active compounds: {len(membership)}; stressors: {len(stressors)}; pairs: {len(overlap)}; shared-pathway rows: {len(common)}")
    print(f"Pathway edges: {len(edges)} (observed={sum(r['edge_kind']=='observed' for r in edges.values())}; inferred={sum(r['edge_kind']=='inferred' for r in edges.values())})")


if __name__ == "__main__":
    main()
