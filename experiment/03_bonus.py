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
    "sedation", "neurotox", "neurodegenerat", "neurodevelopment", "neurobehavior",
    "neurolog", "neuropath", "parkinson", "alzheimer", "huntington",
    "amyotrophic lateral sclerosis", "motor neuron disease", "multiple sclerosis",
)
PATTERN = re.compile("|".join(re.escape(x) for x in KEYWORDS), re.IGNORECASE)


def read_csv(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        yield from csv.DictReader(f)


def write_csv(path, fields, rows):
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore", lineterminator="\n")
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
                "substance": by_key[ik], "disease_id": r.get("disease_id", ""),
                "disease_name": r.get("disease_name", ""),
                "evidence_type": r.get("evidence_type", ""), "pmid": r.get("pmid", ""),
                "source_url": r.get("source_url", ""), "retrieved": r.get("retrieved", ""),
                "clinicaltrials_condition": "; ".join(sorted(conditions[ik])),
            })
    # Keep condition-only evidence visible, even when CTD has no matching disease row.
    disease_keys = {r["inchikey"] for r in read_csv(input_path("ctd_chem_disease.csv"))
                    if r.get("inchikey") in by_key and hit(r.get("disease_name", ""))}
    # Map the display name back to its key; membership names are unique in this set.
    for ik, conds in conditions.items():
        if conds and ik not in disease_keys:
            ctd.append({"substance": by_key[ik], "disease_id": "", "disease_name": "", "evidence_type": "",
                        "pmid": "", "source_url": "", "retrieved": "",
                        "clinicaltrials_condition": "; ".join(sorted(conds))})
    psych_fields = ["substance", "disease_id", "disease_name", "evidence_type", "pmid", "source_url", "retrieved", "clinicaltrials_condition"]
    # Stable deduplication on all exported fields.
    unique_ctd = list({tuple(row[k] for k in psych_fields): row for row in ctd}.values())
    unique_ctd.sort(key=lambda r: (r["substance"].casefold(), r["disease_name"].casefold(), r["disease_id"], r["pmid"]))
    write_csv(OUT / "bonus_psychiatric.csv", psych_fields, unique_ctd)

    psych_counts = []
    for ik, name in by_key.items():
        disease_rows = [r for r in unique_ctd if r["substance"] == name and r["disease_name"]]
        conds = conditions.get(ik, set())
        psych_counts.append({"substance": name, "ctd_disease_rows": len(disease_rows),
                             "ctd_unique_diseases": len({r["disease_id"] or r["disease_name"] for r in disease_rows}),
                             "clinicaltrials_conditions": len(conds),
                             "psychiatric_link": "yes" if disease_rows or conds else "no"})
    write_csv(OUT / "bonus_psychiatric_counts.csv",
              ["substance", "ctd_disease_rows", "ctd_unique_diseases", "clinicaltrials_conditions", "psychiatric_link"],
              sorted(psych_counts, key=lambda r: r["substance"].casefold()))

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
    variability_fields = ["substance", "gene", "variant", "drug_response_annotation", "evidence_level", "source_url", "retrieved"]
    variability = []
    for ik, name in by_key.items():
        anns = annotations.get(ik, [])
        if anns:
            for r in anns:
                variability.append({"substance": name, "gene": r.get("gene", ""), "variant": r.get("variant", "") or r.get("genotype_allele", ""),
                                    "drug_response_annotation": r.get("drug_response_annotation", ""),
                                    "evidence_level": r.get("evidence_level", ""), "source_url": r.get("source_url", ""), "retrieved": r.get("retrieved", "")})
        else:
            # Queried with no annotation -> "no_annotation (retrieved: <time>)"; no query record -> "not_queried".
            records = no_ann.get(ik, [])
            retrieved = max((r.get("retrieved", "") for r in records), default="")
            source_url = next((r.get("source_url", "") for r in reversed(records) if r.get("source_url")), "")
            variability.append({"substance": name, "gene": "", "variant": "", "drug_response_annotation": f"no_annotation (retrieved: {retrieved or 'not_queried'})",
                                "evidence_level": "", "source_url": source_url, "retrieved": retrieved})
    variability.sort(key=lambda r: (r["substance"].casefold(), r["gene"].casefold(), r["variant"].casefold(), r["drug_response_annotation"]))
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
        role = "metabolizing_enzyme" if gene.upper().startswith(("CYP", "UGT", "NAT", "DPYD", "TPMT", "CES", "FMO", "SULT", "GST", "COMT", "MAO")) else "receptor_or_other"
        gene_rows.append({"gene": gene, "role": role, "n_substances": len(d["substances"]),
                          "substances": "; ".join(sorted(d["substances"], key=str.casefold)), "n_annotations": d["annotations"]})
    write_csv(OUT / "bonus_variability_genes.csv", ["gene", "role", "n_substances", "substances", "n_annotations"], gene_rows)

    psych_materials = {r["substance"] for r in psych_counts if r["psychiatric_link"] == "yes"}
    pgx_materials = {by_key[ik] for ik in annotations}
    ctd_materials = {r["substance"] for r in unique_ctd if r["disease_name"]}
    trial_materials = {by_key[ik] for ik, values in conditions.items() if values}
    direct_count = sum(1 for r in unique_ctd if r["disease_name"] and r["evidence_type"].lower() == "direct")
    inferred_count = sum(1 for r in unique_ctd if r["disease_name"] and r["evidence_type"].lower() == "inferred")
    queried_no_ann = sum(1 for ik in by_key if ik not in annotations and no_ann.get(ik))
    not_queried = sum(1 for ik in by_key if ik not in annotations and not no_ann.get(ik))
    n = len(by_key)
    summary = ["# Bonus analyses: psychiatric association and interindividual variability", "",
               "## Scope", "",
               f"- Substances: the {n} substances included in the MIE 667 network (`mie667_membership.csv`, call = included).",
               "- Every value below is a database-recorded relation (observation); no new links are inferred here.",
               "- A substance with no matching record was queried and returned nothing; it is not the same as not queried.", "",
               "## Psychiatric association (CTD + ClinicalTrials)", "",
               f"- CTD chemical-disease rows with a keyword-matched disease name: {sum(bool(r['disease_name']) for r in unique_ctd)}; unique diseases: {len({r['disease_id'] or r['disease_name'] for r in unique_ctd if r['disease_name']})}.",
               f"- CTD evidence_type: direct {direct_count} rows, inferred {inferred_count} rows (inferred = CTD inference via a gene, not a curated chemical-disease statement).",
               f"- Substances with a CTD match: {len(ctd_materials)}/{n}; queried with no match: {n-len(ctd_materials)}.",
               f"- Substances with a keyword-matched ClinicalTrials.gov condition: {len(trial_materials)}/{n}; queried with no match: {n-len(trial_materials)}; matched conditions in total: {sum(len(v) for v in conditions.values())}.",
               f"- Substances matched in CTD or ClinicalTrials (union): {len(psych_materials)}/{n}; matched in neither: {n-len(psych_materials)}.",
               "- Per-substance counts are in `bonus_psychiatric_counts.csv` (psychiatric_link = yes / no).", "",
               "## Interindividual variability (ClinPGx)", "",
               f"- Annotation rows: {sum(len(v) for v in annotations.values())}; substances with at least one annotation: {len(pgx_materials)}/{n}; without: {n-len(pgx_materials)} (queried with no annotation: {queried_no_ann}; not queried: {not_queried}).",
               f"- Genes: {len(genes)}; per-gene role (metabolizing_enzyme / receptor_or_other) and substance counts are in `bonus_variability_genes.csv`.",
               "- Substances without an annotation appear in `bonus_variability.csv` as `no_annotation (retrieved: <time>)` and keep the source_url and retrieved of the no_annotation query record; `not_queried` would mark a substance with no query record.", "",
               "## Output files", "",
               "- `bonus_psychiatric.csv`: one row per CTD disease record (substance, disease_id, disease_name, evidence_type, pmid, source_url, retrieved) with the substance's matched ClinicalTrials conditions; rows with an empty disease_name carry ClinicalTrials-only evidence.",
               "- `bonus_psychiatric_counts.csv`: per-substance counts and psychiatric_link.",
               "- `bonus_variability.csv`: ClinPGx annotations per substance, gene and variant.",
               "- `bonus_variability_genes.csv`: per-gene summary.", ""]
    (OUT / "bonus_summary.md").write_text("\n".join(summary), encoding="utf-8", newline="\n")
    print("\n".join(summary[:20]))
    print(f"\nOutput: {OUT}")


if __name__ == "__main__":
    main()
