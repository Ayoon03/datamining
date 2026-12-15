"""CID assay-summary collection, preserving all SID/AID rows and raw outcomes."""
import argparse
import re
from collection_common import Context, digest, js, master, now

BASE = "https://pubchem.ncbi.nlm.nih.gov/rest/pug/compound/cid/"
FIELDS = ["cid", "aid", "assay명", "target", "outcome", "value", "source_url", "retrieved",
          "sid", "value_field", "unit", "inchikey", "mapping_status", "raw_summary_json"]


def norm(value):
    return re.sub(r"[^a-z0-9]", "", value.lower())


def run(ctx):
    assay_fields = FIELDS if ctx.include_raw else [field for field in FIELDS if field != "raw_summary_json"]
    empty_fields = ["cid", "inchikey", "reason", "fault_json", "source_url", "retrieved"]
    if not ctx.include_raw:
        empty_fields.remove("fault_json")
    ctx.output("pubchem_assays.csv", assay_fields)
    ctx.output("no_pubchem_assays.csv", empty_fields)
    compounds = master(ctx.master_path)
    for i, compound in enumerate(compounds, 1):
        cid = compound["pubchem_cid"]
        item = cid or compound.get("aop_stressor_id") or compound["ids_code"]
        if ctx.skip("pubchem", item):
            continue
        if not cid:
            source_url = compound.get("source_url") or compound.get("aop_source_url") or BASE
            ctx.append("no_pubchem_assays.csv", item, dict(cid="", inchikey=compound.get("inchikey", ""),
                reason="unresolved_master_missing_pubchem_cid", source_url=source_url, retrieved=now()))
            ctx.mark("pubchem", item, "unresolved_mapping", source_url, mapping_status=compound.get("mapping_status", ""))
            print(f"[pubchem] {i}/{len(compounds)} {item}: unresolved master, query not performed", flush=True)
            continue
        url = BASE + cid + "/assaysummary/JSON"
        try:
            response = ctx.get_json(url, allow404=True, stage="pubchem", item=cid)
            payload = response["payload"]
            if "Fault" in payload:
                if response["http_status"] != 404 or payload["Fault"].get("Code") != "PUGREST.NotFound":
                    raise ValueError(js(payload["Fault"]))
                missing = dict(cid=cid, inchikey=compound["inchikey"], reason="no_assay_summary_returned",
                    source_url=response["source_url"], retrieved=response["retrieved"])
                if ctx.include_raw:
                    missing["fault_json"] = js(payload["Fault"])
                ctx.append("no_pubchem_assays.csv", cid, missing)
                ctx.mark("pubchem", cid, "no_summary", url, records=0, fault=payload["Fault"])
                print(f"[pubchem] {i}/{len(compounds)} CID {cid}: no summary", flush=True)
                continue
            table = payload["Table"]
            columns = table["Columns"]["Column"]
            rows = table.get("Row", [])
            labels = {norm(c): c for c in columns}
            def field(raw, *names):
                for name in names:
                    if norm(name) in labels:
                        return raw.get(labels[norm(name)], "")
                return ""
            for number, entry in enumerate(rows, 1):
                cells = entry["Cell"]
                if len(cells) != len(columns):
                    raise ValueError(f"PubChem column count mismatch: {len(cells)}/{len(columns)}")
                raw = dict(zip(columns, cells))
                row_cid = field(raw, "CID")
                if row_cid and str(row_cid) != cid:
                    raise ValueError(f"Wrong CID in response: {row_cid}/{cid}")
                value_fields = [c for c in columns if norm(c).startswith("activityvalue")]
                value_field = value_fields[0] if len(value_fields) == 1 else ""
                if len(value_fields) > 1:
                    raise ValueError(f"Multiple measurement columns: {value_fields}")
                target_fields = {c: raw[c] for c in columns if any(term in norm(c) for term in ("target", "geneid", "genesymbol", "proteinaccession")) and raw[c] != ""}
                output = dict(cid=cid, aid=field(raw, "AID"), assay명=field(raw, "Assay Name", "AssayName"),
                    target=js(target_fields) if target_fields else "", outcome=field(raw, "Activity Outcome", "ActivityOutcome"),
                    value=raw.get(value_field, ""), source_url=response["source_url"], retrieved=response["retrieved"],
                    sid=field(raw, "SID"), value_field=value_field,
                    unit=(re.search(r"\[(.*?)\]", value_field).group(1) if re.search(r"\[(.*?)\]", value_field) else ""),
                    inchikey=compound["inchikey"], mapping_status=compound["mapping_status"])
                if ctx.include_raw:
                    output["raw_summary_json"] = js(raw)
                if not output["aid"]:
                    raise ValueError("Assay summary row lacks AID")
                ctx.append("pubchem_assays.csv", cid + ":" + str(number) + ":" + digest(js(raw)), output)
            ctx.mark("pubchem", cid, "done" if rows else "no_summary", url, records=len(rows))
            print(f"[pubchem] {i}/{len(compounds)} CID {cid}: {len(rows):,} rows, total={ctx.count('pubchem_assays.csv'):,}", flush=True)
        except Exception as exc:
            ctx.error("pubchem", cid, url, exc)
            ctx.mark("pubchem", cid, "failed", url, error=str(exc))
    return ctx.finish("pubchem", ["pubchem_assays.csv", "no_pubchem_assays.csv"],
                      "320개 CID의 전체 BioAssay summary 결과는?",
                      "PUG REST CID assaysummary; outcome와 값·단위 원문 보존, Active를 inhibits로 해석하지 않음",
                      [BASE + "{cid}/assaysummary/JSON"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--retry-failed", action="store_true")
    context = Context(parser.parse_args().retry_failed)
    try:
        run(context)
    finally:
        context.close()
