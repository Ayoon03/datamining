"""Whole AOP-Wiki XML snapshot plus explicit PR/UniProt/HGNC cross-references."""
import argparse
import csv
import gzip
import re
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
from collection_common import Context, DATA, batches, js, master

XML_URL = "https://aopwiki.org/downloads/aop-wiki-xml.gz"
HGNC_URL = "https://storage.googleapis.com/public-download-files/hgnc/tsv/tsv/hgnc_complete_set.txt"
PRO_URL = "https://proconsortium.org/download/current/promapping.txt"
UP_URL = "https://rest.uniprot.org/uniprotkb/search"
NS = {"x": "http://www.aopkb.org/aop-xml"}
STATUS_FIELDS = ["author_status", "do_not_cite", "wiki_license", "oecd_status"]


def text(node, path):
    return node.findtext("/".join("x:" + part for part in path.split("/")), default="", namespaces=NS) or ""


def nodes(node, path):
    return node.findall("/".join("x:" + part for part in path.split("/")), NS)


def uniprot_ids(value):
    return set(re.findall(r"UniProtKB:([A-Z0-9]+(?:-[0-9]+)?)", value))


def protein_mapping(ctx, root, wiki_ids, meta):
    ctx.output("aop_event_proteins.csv", ["ke_id", "biological_object_id", "object_source", "object_source_id", "object_name",
        "uniprot", "hgnc_id", "hgnc_symbol", "species", "taxon_id", "mapping_method", "mapping_status",
        "mapping_evidence", "mapping_source_url", "event_taxonomy_json", "source_url", "retrieved"])
    hgnc_path, hgnc_meta = ctx.download(HGNC_URL, "hgnc_complete_set.txt", "aop")
    pro_path, pro_meta = ctx.download(PRO_URL, "promapping.txt", "aop")
    hgnc_by_up, hgnc_names = defaultdict(list), defaultdict(list)
    with hgnc_path.open(encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f, delimiter="\t"):
            if row.get("status") != "Approved":
                continue
            for accession in row.get("uniprot_ids", "").split("|"):
                if accession:
                    hgnc_by_up[accession].append(row)
            hgnc_names[row["name"].casefold()].append(row)
    objects = {node.attrib["id"]: node for node in nodes(root, "biological-object")}
    wanted_pr = {text(node, "source-id") for node in objects.values() if text(node, "source") == "PR"}
    pro_map = defaultdict(list)
    with pro_path.open(encoding="utf-8") as f:
        for line in f:
            parts = line.rstrip("\r\n").split("\t")
            if parts and parts[0] in wanted_pr:
                for accession in uniprot_ids(line):
                    pro_map[parts[0]].append((accession, line.rstrip("\r\n")))
    object_maps = {}
    accessions = set()
    for oid, node in objects.items():
        source, source_id, name = text(node, "source"), text(node, "source-id"), text(node, "name")
        matches = []
        if source == "PR":
            for accession, evidence in pro_map.get(source_id, []):
                matches.append((accession, "PR_explicit_UniProt_cross_reference", evidence, PRO_URL))
            # Species-specific PR identifiers can directly contain a UniProt accession.
            if re.fullmatch(r"PR:(?:[OPQ][0-9][A-Z0-9]{3}[0-9]|[A-NR-Z][0-9](?:[A-Z][A-Z0-9]{2}[0-9]){1,2})(?:-[0-9]+)?", source_id):
                matches.append((source_id[3:], "PR_accession_identifier", source_id, XML_URL))
            if not matches:
                exact = hgnc_names.get(name.casefold(), [])
                if len(exact) == 1:
                    for accession in exact[0].get("uniprot_ids", "").split("|"):
                        if accession:
                            matches.append((accession, "exact_HGNC_approved_name_human_reference_only", name, HGNC_URL))
            object_maps[oid] = list(dict.fromkeys(matches))
            accessions.update(m[0].split("-")[0] for m in matches)
    proteins = {}
    for i, group in enumerate(batches(sorted(accessions), 40), 1):
        query = " OR ".join("accession:" + a for a in group)
        params = {"query": "(" + query + ")", "format": "json", "size": 500,
                  "fields": "accession,protein_name,gene_names,organism_name,organism_id,xref_hgnc"}
        try:
            response = ctx.get_json(UP_URL, params, stage="aop", item=f"UniProt batch {i}")
            results = response["payload"]["results"]
            # Each accession identifies at most one primary record; 40 < page size 500.
            if len(results) >= 500:
                raise ValueError("Unexpected UniProt pagination; do not silently truncate")
            for protein in results:
                proteins[protein["primaryAccession"]] = protein
            print(f"[aop] UniProt mapping batch {i}, {len(proteins)}/{len(accessions)} accessions returned", flush=True)
        except Exception as exc:
            ctx.error("aop", f"uniprot_batch_{i}", UP_URL, exc)
    event_maps = {}
    for event in nodes(root, "key-event"):
        event_uuid = event.attrib["id"]
        event_id = wiki_ids[event_uuid]
        result = {"uniprot": set(), "hgnc": set(), "unresolved": 0}
        event_taxa = [ET.tostring(n, encoding="unicode") for n in nodes(event, "applicability")]
        for biological_event in nodes(event, "biological-events/biological-event"):
            oid = biological_event.attrib.get("object-id")
            if oid not in object_maps:
                continue
            obj = objects[oid]
            entries = object_maps[oid] or [("", "no_explicit_mapping", "", PRO_URL)]
            for accession, method, evidence, mapping_url in entries:
                base_ac = accession.split("-")[0]
                protein = proteins.get(base_ac, {})
                human_refs = hgnc_by_up.get(base_ac, [])
                hgnc_ids = sorted({r["hgnc_id"] for r in human_refs})
                hgnc_symbols = sorted({r["symbol"] for r in human_refs})
                status = "mapped" if protein else "uniprot_not_resolved" if accession else "unresolved_protein_object"
                if method.endswith("human_reference_only"):
                    status = "human_reference_mapping_not_event_species_assignment"
                if accession:
                    result["uniprot"].add(accession)
                result["hgnc"].update(hgnc_ids)
                if not accession:
                    result["unresolved"] += 1
                ctx.append("aop_event_proteins.csv", ":".join([event_id, oid, accession, method]), dict(
                    ke_id=event_id, biological_object_id=wiki_ids.get(oid, oid), object_source=text(obj, "source"),
                    object_source_id=text(obj, "source-id"), object_name=text(obj, "name"), uniprot=accession,
                    hgnc_id=";".join(hgnc_ids), hgnc_symbol=";".join(hgnc_symbols),
                    species=protein.get("organism", {}).get("scientificName", ""), taxon_id=protein.get("organism", {}).get("taxonId", ""),
                    mapping_method=method, mapping_status=status, mapping_evidence=evidence,
                    mapping_source_url=mapping_url + (";" + HGNC_URL if hgnc_ids else ""), event_taxonomy_json=js(event_taxa),
                    source_url="https://aopwiki.org/events/" + event_id, retrieved=meta["retrieved"]))
        event_maps[event_uuid] = result
    return event_maps, {"explicit_PR_objects": len(object_maps), "candidate_uniprot_accessions": len(accessions), "uniprot_records_returned": len(proteins)}


def run(ctx):
    ctx.output("aops.csv", ["aop_id", "title", "short_name", "authors", "point_of_contact"] + STATUS_FIELDS +
        ["author_status_note", "mie_ids", "ke_ids", "ao_ids", "ker_ids", "stressor_ids", "abstract", "last_modified", "source_url", "retrieved"])
    ctx.output("aop_events.csv", ["aop_id", "ke_id", "role", "title", "biological_level", "description", "uniprot", "hgnc_id",
        "unresolved_protein_objects", "biological_events_json", "taxonomy_json"] + STATUS_FIELDS + ["source_url", "retrieved"])
    ctx.output("aop_kers.csv", ["aop_id", "ker_id", "upstream_ke_id", "downstream_ke_id", "adjacency", "evidence", "quantitative_understanding",
        "description", "biological_plausibility", "empirical_support", "uncertainties"] + STATUS_FIELDS + ["source_url", "retrieved"])
    ctx.output("aop_stressors.csv", ["aop_id", "stressor_id", "stressor_name", "evidence", "chemical_id", "chemical_name", "cas", "inchikey",
        "matched_master_inchikey", "master_match_method"] + STATUS_FIELDS + ["source_url", "retrieved"])
    details = {}
    try:
        path, meta = ctx.download(XML_URL, "aop-wiki-xml.gz", "aop")
        root = ET.parse(gzip.open(path)).getroot()
        vendor = nodes(root, "vendor-specific")[0]
        wiki_ids = {n.attrib["id"]: n.attrib["aop-wiki-id"] for n in vendor}
        catalogs = {kind: {n.attrib["id"]: n for n in nodes(root, kind)} for kind in
                    ("aop", "key-event", "key-event-relationship", "stressor", "chemical", "biological-object", "biological-process", "biological-action", "taxonomy")}
        details.update(snapshot_version=vendor.attrib.get("version"), snapshot_counts={k: len(v) for k, v in catalogs.items()},
                       source_limitation="Official XML excludes KE/KER not associated with an AOP; all entities present in the snapshot are retained.",
                       author_status_limitation="Current schema removed author_status; absent is recorded explicitly and do_not_cite stays unknown.")
        event_maps, mapping_stats = protein_mapping(ctx, root, wiki_ids, meta)
        details["protein_mapping"] = mapping_stats
        master_keys = {r["inchikey"] for r in master()}
        cas_index = defaultdict(set)
        for row in master():
            for cas in row["cas"].split(";"):
                if cas:
                    cas_index[cas].add(row["inchikey"])
        used_events, used_kers, used_stressors = set(), set(), set()
        def status(aop):
            author = text(aop, "status/author-status")
            return dict(author_status=author or "not_provided_current_schema", do_not_cite=("true" if "do not cite" in author.lower() else "false") if author else "unknown",
                        wiki_license=text(aop, "status/wiki-license"), oecd_status=text(aop, "status/oecd-status"))
        def event_row(aop_id, uid, role, stat):
            event = catalogs["key-event"][uid]
            mapping = event_maps[uid]
            biological = []
            for node in nodes(event, "biological-events/biological-event"):
                entry = dict(node.attrib)
                for attr, kind in [("object-id", "biological-object"), ("process-id", "biological-process"), ("action-id", "biological-action")]:
                    if attr in entry:
                        item = catalogs[kind][entry[attr]]
                        entry[kind] = {k: text(item, k) for k in ("source", "source-id", "name")}
                biological.append(entry)
            ctx.append("aop_events.csv", f"{aop_id}:{wiki_ids[uid]}:{role}", dict(aop_id=aop_id, ke_id=wiki_ids[uid], role=role,
                title=text(event, "title"), biological_level=text(event, "biological-organization-level"), description=text(event, "description"),
                uniprot=";".join(sorted(mapping["uniprot"])), hgnc_id=";".join(sorted(mapping["hgnc"])), unresolved_protein_objects=mapping["unresolved"],
                biological_events_json=js(biological), taxonomy_json=js([ET.tostring(n, encoding="unicode") for n in nodes(event, "applicability")]),
                **stat, source_url="https://aopwiki.org/events/" + wiki_ids[uid], retrieved=meta["retrieved"]))
        def ker_row(aop_id, uid, reference, stat):
            ker = catalogs["key-event-relationship"][uid]
            ctx.append("aop_kers.csv", f"{aop_id}:{wiki_ids[uid]}", dict(aop_id=aop_id, ker_id=wiki_ids[uid],
                upstream_ke_id=wiki_ids[text(ker, "title/upstream-id")], downstream_ke_id=wiki_ids[text(ker, "title/downstream-id")],
                adjacency=text(reference, "adjacency"), evidence=text(reference, "evidence"), quantitative_understanding=text(reference, "quantitative-understanding-value"),
                description=text(ker, "description"), biological_plausibility=text(ker, "weight-of-evidence/biological-plausibility"),
                empirical_support=text(ker, "weight-of-evidence/emperical-support-linkage"), uncertainties=text(ker, "weight-of-evidence/uncertainties-or-inconsistencies"),
                **stat, source_url="https://aopwiki.org/relationships/" + wiki_ids[uid], retrieved=meta["retrieved"]))
        def stressor_row(aop_id, uid, evidence, stat):
            stressor = catalogs["stressor"][uid]
            chemicals = [c.attrib["chemical-id"] for c in nodes(stressor, "chemicals/chemical-initiator")] or [""]
            for chemical_uid in chemicals:
                chem = catalogs["chemical"].get(chemical_uid)
                name = text(chem, "preferred-name") if chem is not None else ""
                cas = text(chem, "casrn") if chem is not None else ""
                inchi = text(chem, "jchem-inchi-key").strip() if chem is not None else ""
                matches = {inchi} if inchi in master_keys else set() if inchi else cas_index.get(cas, set())
                method = "exact_full_inchikey" if inchi in master_keys else "cas_only_unverified_structure" if matches else ""
                ctx.append("aop_stressors.csv", f"{aop_id}:{wiki_ids[uid]}:{chemical_uid}", dict(aop_id=aop_id, stressor_id=wiki_ids[uid],
                    stressor_name=text(stressor, "name"), evidence=evidence, chemical_id=wiki_ids.get(chemical_uid, ""), chemical_name=name, cas=cas,
                    inchikey=inchi, matched_master_inchikey=";".join(sorted(matches)), master_match_method=method,
                    **stat, source_url="https://aopwiki.org/stressors/" + wiki_ids[uid], retrieved=meta["retrieved"]))
        missing_author = 0
        for i, (uid, aop) in enumerate(catalogs["aop"].items(), 1):
            aop_id = wiki_ids[uid]
            stat = status(aop)
            missing_author += stat["author_status"] == "not_provided_current_schema"
            roles = []
            for tag, role in [("molecular-initiating-event", "MIE"), ("key-events/key-event", "KE"), ("adverse-outcome", "AO")]:
                roles.extend((node.attrib["key-event-id"], role) for node in nodes(aop, tag))
            ker_refs = nodes(aop, "key-event-relationships/relationship")
            stressor_refs = nodes(aop, "aop-stressors/aop-stressor")
            used_events.update(x[0] for x in roles)
            used_kers.update(x.attrib["id"] for x in ker_refs)
            used_stressors.update(x.attrib["stressor-id"] for x in stressor_refs)
            if ctx.skip("aop", aop_id):
                continue
            for event_uid, role in roles:
                event_row(aop_id, event_uid, role, stat)
            for ref in ker_refs:
                ker_row(aop_id, ref.attrib["id"], ref, stat)
            for ref in stressor_refs:
                stressor_row(aop_id, ref.attrib["stressor-id"], text(ref, "evidence"), stat)
            ctx.append("aops.csv", aop_id, dict(aop_id=aop_id, title=text(aop, "title"), short_name=text(aop, "short-name"), authors=text(aop, "authors"),
                point_of_contact=text(aop, "point-of-contact"), **stat,
                author_status_note="Field removed/replaced by licensing in current AOP-Wiki; see https://aopwiki.org/handbooks/" if stat["do_not_cite"] == "unknown" else "",
                mie_ids=";".join(wiki_ids[u] for u, r in roles if r == "MIE"), ke_ids=";".join(wiki_ids[u] for u, r in roles if r == "KE"),
                ao_ids=";".join(wiki_ids[u] for u, r in roles if r == "AO"), ker_ids=";".join(wiki_ids[n.attrib["id"]] for n in ker_refs),
                stressor_ids=";".join(wiki_ids[n.attrib["stressor-id"]] for n in stressor_refs), abstract=text(aop, "abstract"),
                last_modified=text(aop, "last-modification-timestamp"), source_url="https://aopwiki.org/aops/" + aop_id, retrieved=meta["retrieved"]))
            ctx.mark("aop", aop_id, "done", XML_URL, author_status_available=stat["do_not_cite"] != "unknown", event_links=len(roles), ker_links=len(ker_refs), stressor_links=len(stressor_refs))
            if i % 25 == 0:
                print(f"[aop] {i}/{len(catalogs['aop'])} AOPs saved", flush=True)
        # Retain any snapshot entities not explicitly linked to an AOP as unassigned.
        orphan_status = dict(author_status="not_applicable_unassigned", do_not_cite="unknown", wiki_license="", oecd_status="")
        for uid in set(catalogs["key-event"]) - used_events:
            event_row("", uid, "unassigned", orphan_status)
        for uid in set(catalogs["key-event-relationship"]) - used_kers:
            ker_row("", uid, ET.Element("empty"), orphan_status)
        for uid in set(catalogs["stressor"]) - used_stressors:
            stressor_row("", uid, "", orphan_status)
        details["author_status_unavailable"] = missing_author
        assert ctx.count("aops.csv") == len(catalogs["aop"])
    except Exception as exc:
        ctx.error("aop", "snapshot_processing", XML_URL, exc)
        ctx.mark("aop", "snapshot_processing", "failed", XML_URL, error=str(exc))
    return ctx.finish("aop", ["aops.csv", "aop_events.csv", "aop_kers.csv", "aop_stressors.csv", "aop_event_proteins.csv"],
        "전체 AOP의 MIE/KE/KER/AO/stressor와 명시된 단백질 식별자 연결은?",
        "공식 XML 전체; PR 명시적 교차참조→UniProt→HGNC; 종 임의 지정 및 텍스트 단백질 추정 없음; 폐지된 author_status는 unavailable 표시",
        [XML_URL, PRO_URL, HGNC_URL, UP_URL, "https://aopwiki.org/handbooks/"], details)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--retry-failed", action="store_true")
    context = Context(parser.parse_args().retry_failed)
    try:
        run(context)
    finally:
        context.close()
