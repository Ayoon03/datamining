"""Build psychiatric association and pharmacogenomic variability bonus tables."""
import csv
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
OUT = ROOT / "experiment" / "results"
OUT.mkdir(parents=True, exist_ok=True)

def input_path(name):
    subset = DATA / "subset" / name
    return subset if subset.exists() else DATA / name

KEYWORDS = (
    "psychiat", "depress", "anxiet", "schizophren", "bipolar", "psychos",
    "addict", "substance-related", "cognit", "dementia", "seizure", "epilep",
    "sedation", "respiratory",
)
PATTERN = re.compile("|".join(re.escape(x) for x in KEYWORDS), re.IGNORECASE)


def read_csv(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        yield from csv.DictReader(f)


def write_csv(path, fields, rows):
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


def hit(text):
    return bool(PATTERN.search(text or ""))


def main():
    membership = [r for r in read_csv(OUT / "mie667_membership.csv") if r["call"] == "included"]
    by_key = {r["inchikey"]: r["substance_name"] for r in membership}
    substances = list(dict.fromkeys(by_key.values()))
    if len(by_key) != 22:
        raise ValueError(f"Expected 22 included InChIKeys, found {len(by_key)}")

    # Psychiatric/disease terms from CTD and conditions from accepted ClinicalTrials records.
    conditions = defaultdict(set)
    for r in read_csv(input_path("clinicaltrials.csv")):
        if r.get("record_type") == "trial" and r.get("inchikey") in by_key:
            raw_condition = (r.get("condition") or "").strip()
            try:
                parsed = json.loads(raw_condition) if raw_condition else []
            except json.JSONDecodeError:
                parsed = [part.strip() for part in raw_condition.split(";")]
            if isinstance(parsed, str):
                parsed = [parsed]
            for condition in parsed:
                condition = str(condition).strip()
                if condition and hit(condition):
                    conditions[r["inchikey"]].add(condition)

    ctd = []
    for r in read_csv(input_path("ctd_chem_disease.csv")):
        ik = r.get("inchikey", "")
        if ik in by_key and hit(r.get("disease_name", "")):
            ctd.append({
                "??": by_key[ik], "??ID": r.get("disease_id", ""),
                "???": r.get("disease_name", ""),
                "direct/inferred": r.get("evidence_type", ""), "pmid": r.get("pmid", ""),
                "source_url": r.get("source_url", ""), "retrieved": r.get("retrieved", ""),
                "clinicaltrials_condition": "; ".join(sorted(conditions[ik])),
            })
    # Keep condition-only evidence visible, even when CTD has no matching disease row.
    disease_keys = {r["inchikey"] for r in read_csv(input_path("ctd_chem_disease.csv"))
                    if r.get("inchikey") in by_key and hit(r.get("disease_name", ""))}
    # Map the display name back to its key; membership names are unique in this set.
    for ik, conds in conditions.items():
        if conds and ik not in disease_keys:
            ctd.append({"??": by_key[ik], "??ID": "", "???": "", "direct/inferred": "",
                        "pmid": "", "source_url": "", "retrieved": "",
                        "clinicaltrials_condition": "; ".join(sorted(conds))})
    psych_fields = ["??", "??ID", "???", "direct/inferred", "pmid", "source_url", "retrieved", "clinicaltrials_condition"]
    # Stable deduplication on all exported fields.
    unique_ctd = list({tuple(row[k] for k in psych_fields): row for row in ctd}.values())
    unique_ctd.sort(key=lambda r: (r["??"].casefold(), r["???"].casefold(), r["??ID"], r["pmid"]))
    write_csv(OUT / "bonus_psychiatric.csv", psych_fields, unique_ctd)

    psych_counts = []
    for ik, name in by_key.items():
        disease_rows = [r for r in unique_ctd if r["??"] == name and r["???"]]
        conds = conditions.get(ik, set())
        psych_counts.append({"??": name, "CTD_??????": len(disease_rows),
                             "CTD_?????": len({r["??ID"] or r["???"] for r in disease_rows}),
                             "ClinicalTrials_???": len(conds),
                             "????": "?" if disease_rows or conds else "???"})
    write_csv(OUT / "bonus_psychiatric_counts.csv",
              ["??", "CTD_??????", "CTD_?????", "ClinicalTrials_???", "????"],
              sorted(psych_counts, key=lambda r: r["??"].casefold()))

    # ClinPGx annotation rows, plus explicit query evidence for substances without an annotation.
    pgx = list(read_csv(DATA / "clinpgx.csv"))
    annotations = defaultdict(list)
    no_ann = defaultdict(list)
    for r in pgx:
        ik = r.get("inchikey", "")
        if ik not in by_key:
            continue
        if r.get("record_type") == "annotation":
            annotations[ik].append(r)
        elif r.get("record_type") == "no_annotation":
            no_ann[ik].append(r)
    variability_fields = ["??", "???", "??", "???? ??", "????", "source_url", "retrieved"]
    variability = []
    for ik, name in by_key.items():
        anns = annotations.get(ik, [])
        if anns:
            for r in anns:
                variability.append({"??": name, "???": r.get("gene", ""), "??": r.get("variant", "") or r.get("genotype_allele", ""),
                                    "???? ??": r.get("drug_response_annotation", ""),
                                    "????": r.get("evidence_level", ""), "source_url": r.get("source_url", ""), "retrieved": r.get("retrieved", "")})
        else:
            records = no_ann.get(ik, [])
            retrieved = max((r.get("retrieved", "") for r in records), default="")
            source_url = next((r.get("source_url", "") for r in reversed(records) if r.get("source_url")), "")
            variability.append({"??": name, "???": "", "??": "", "???? ??": f"?? (???: {retrieved or '???'})",
                                "????": "", "source_url": source_url, "retrieved": retrieved})
    variability.sort(key=lambda r: (r["??"].casefold(), r["???"].casefold(), r["??"].casefold(), r["???? ??"]))
    write_csv(OUT / "bonus_variability.csv", variability_fields, variability)

    genes = defaultdict(lambda: {"substances": set(), "annotations": 0})
    for ik, anns in annotations.items():
        for r in anns:
            gene = (r.get("gene") or "").strip()
            if gene:
                genes[gene]["substances"].add(by_key[ik])
                genes[gene]["annotations"] += 1
    gene_rows = []
    for gene, d in sorted(genes.items(), key=lambda x: (-len(x[1]["substances"]), x[0].casefold())):
        role = "????" if gene.upper().startswith(("CYP", "UGT", "NAT", "DPYD", "TPMT", "CES", "FMO", "SULT", "GST", "COMT", "MAO")) else "??/?? ???"
        gene_rows.append({"???": gene, "??": role, "???": len(d["substances"]),
                          "??": "; ".join(sorted(d["substances"], key=str.casefold)), "????": d["annotations"]})
    write_csv(OUT / "bonus_variability_genes.csv", ["???", "??", "???", "??", "????"], gene_rows)

    psych_materials = {r["??"] for r in psych_counts if r["????"] == "?"}
    pgx_materials = {by_key[ik] for ik in annotations}
    ctd_materials = {r["??"] for r in unique_ctd if r["???"]}
    trial_materials = {by_key[ik] for ik, values in conditions.items() if values}
    direct_count = sum(1 for r in unique_ctd if r["???"] and r["direct/inferred"].lower() == "direct")
    inferred_count = sum(1 for r in unique_ctd if r["???"] and r["direct/inferred"].lower() == "inferred")
    summary = ["# ??? ?? ??", "", f"- ?? ??: MIE 667 ?? ?? {len(by_key)}?.", "",
               "## ????? ???", "",
               f"- ??? ?? CTD ?? ???: {sum(bool(r['???']) for r in unique_ctd)}?; ?? ??: {len({r['??ID'] or r['???'] for r in unique_ctd if r['???']})}?.",
               f"- CTD direct {direct_count}?, inferred {inferred_count}?.",
               f"- CTD ??? ?? ??: {len(ctd_materials)}/{len(by_key)}?; ??: {len(by_key)-len(ctd_materials)}?.",
               f"- ClinicalTrials ?? ??? ??? ?? ??: {len(trial_materials)}/{len(by_key)}?; ??: {len(by_key)-len(trial_materials)}?; ?? ?? {sum(len(v) for v in conditions.values())}?.",
               f"- CTD ?? ClinicalTrials ? ???? ??? ?? ??: {len(psych_materials)}/{len(by_key)}?; ?? ?? ??: {len(by_key)-len(psych_materials)}?.",
               "- ??? ??? `bonus_psychiatric_counts.csv`? ??.", "",
               "## ??? ???? ?? (ClinPGx)", "",
               f"- annotation ?: {sum(len(v) for v in annotations.values())}; ??? ?? ??: {len(pgx_materials)}/{len(by_key)}?; ??: {len(by_key)-len(pgx_materials)}?.",
               f"- ??? ?: {len(genes)}; ???? ?? ?? ??? ?? ? ?? `bonus_variability_genes.csv`? ??.",
               "- ??? ?? ??? `bonus_variability.csv`? ??? (???: ?)? ? no_annotation ?? ??????? ??.", "",
               "## ???", "", "- `bonus_psychiatric.csv`", "- `bonus_psychiatric_counts.csv`", "- `bonus_variability.csv`", "- `bonus_variability_genes.csv`", ""]
    (OUT / "bonus_summary.md").write_text("\n".join(summary), encoding="utf-8")
    print("\n".join(summary[:15]))
    print(f"\n??: {OUT}")


if __name__ == "__main__":
    main()
