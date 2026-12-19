"""Cross-check ChEMBL activity calls with PubChem GABA-A BioAssay outcomes."""
import csv
import re
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
RESULTS = ROOT / "experiment" / "results"
ASSAYS = DATA / "pubchem_assays.csv"
MEMBERSHIP = RESULTS / "mie667_membership.csv"
PAIRS = RESULTS / "aop10_stressor_incb_cross_pairs.csv"
SUMMARY = RESULTS / "pubchem_crosscheck_summary.md"
DETAIL = RESULTS / "pubchem_crosscheck.csv"
COMPOUND_DETAIL = RESULTS / "pubchem_crosscheck_compounds.csv"
GABA = re.compile(r"gaba|gamma.?aminobutyric|gabaa|gab(a|b|g)[0-9]", re.I)


def rows(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def is_gaba_assay(row):
    text = " ".join(str(row.get(k, "")) for k in ("assay_name", "assay name", "target", "raw_summary_json"))
    # Preserve original summary JSON field names across collector versions.
    if not text.strip():
        text = " ".join(str(v) for v in row.values())
    return bool(GABA.search(text))


def active_outcome(value):
    x = str(value).strip().casefold()
    if x in {"active", "inhibitor", "agonist", "antagonist", "positive"}:
        return True
    if x in {"inactive", "non-active", "inconclusive", "unspecified", "negative"}:
        return False
    return None


def main():
    if not ASSAYS.exists():
        raise FileNotFoundError(f"Required collected input is missing: {ASSAYS}. Restore the 66,003-row PubChem BioAssay extract before running.")
    membership = rows(MEMBERSHIP)
    chembl = {r["substance_name"].upper(): r["call"] == "included" for r in membership}
    by_key = {r["inchikey"].upper(): r["substance_name"].upper() for r in membership}
    assay_by_name = defaultdict(list)
    for r in rows(ASSAYS):
        name = by_key.get(r.get("inchikey", "").upper())
        if name and is_gaba_assay(r):
            call = active_outcome(r.get("outcome", ""))
            if call is not None:
                assay_by_name[name].append(call)
    categories = Counter()
    per_compound = []
    for name, c_active in chembl.items():
        p_calls = assay_by_name.get(name, [])
        p_active = any(p_calls)
        if p_calls and p_active and c_active:
            category = "match"
        elif p_calls and not p_active and not c_active:
            category = "match"
        elif p_calls and p_active and not c_active:
            category = "PubChem-only"
        elif p_calls and c_active and not p_active:
            category = "mismatch"
        elif not p_calls and c_active:
            category = "ChEMBL-only"
        else:
            category = "not assessable"
        if category != "not assessable":
            categories[category] += 1
        per_compound.append({"substance": name, "chembl_active": str(c_active), "pubchem_gaba_assays": len(p_calls),
                             "pubchem_active": str(p_active) if p_calls else "", "category": category})
    # Pair-level confirmation: retain the six final Fipronil pairs and identify whether
    # each member has a GABA-A active call in each database.
    pair_results = []
    for r in rows(PAIRS):
        if r["stressor_name"].casefold() != "fipronil" or int(r["n_shared_active_mie_uniprot"]) == 0:
            continue
        name = r["incb_name"].upper()
        c = chembl.get(name, False)
        p_calls = assay_by_name.get(name, [])
        p = any(p_calls)
        category = "match" if p_calls and c == p else ("mismatch" if p_calls else ("ChEMBL-only" if c else "PubChem-only"))
        pair_results.append({"stressor": "FIPRONIL", "substance": name, "chembl_active": str(c),
                             "pubchem_gaba_assays": len(p_calls), "pubchem_active": str(p) if p_calls else "",
                             "category": category})
    compound_fields = ["substance", "chembl_active", "pubchem_gaba_assays", "pubchem_active", "category"]
    with COMPOUND_DETAIL.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=compound_fields)
        w.writeheader()
        w.writerows(per_compound)
    fields = ["stressor", "substance", "chembl_active", "pubchem_gaba_assays", "pubchem_active", "category"]
    with DETAIL.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields); w.writeheader(); w.writerows(pair_results)
    lines = ["# PubChem BioAssay cross-check", "", "PubChem rows were limited to assay names or target annotations explicitly mentioning GABA-A/GABAA or GABA receptor subunits. Outcome calls are retained as database labels; they do not assign interaction direction.", "",
             f"- ChEMBL-screened substances: {len(membership)} (active: {sum(chembl.values())})",
             f"- Substances with at least one qualifying PubChem GABA-A assay: {sum(bool(assay_by_name.get(n)) for n in chembl)}",
             f"- Neither database provided a positive GABA-A call and no PubChem GABA-A result was available: {sum(r['category'] == 'not assessable' for r in per_compound)}",
             "", "| Category | Count | Compounds |", "| --- | ---: | --- |"]
    for key in ("match", "mismatch", "PubChem-only", "ChEMBL-only"):
        names = sorted(r["substance"] for r in per_compound if r["category"] == key)
        lines.append(f"| {key} | {categories[key]} | {', '.join(names) if names else '—'} |")
    lines += ["", "## Final Fipronil pairs", "", "| Pair member | Qualifying PubChem assays | PubChem/ChEMBL category |", "| --- | ---: | --- |"]
    for r in pair_results:
        lines.append(f"| Fipronil / {r['substance'].title()} | {r['pubchem_gaba_assays']} | {r['category']} |")
    lines += ["", "Category definitions compare the binary ChEMBL screen call with whether any qualifying PubChem GABA-A assay is Active. Match includes both active calls and measured inactive calls in both sources; mismatch is ChEMBL active versus measured PubChem inactive; PubChem-only is PubChem Active without a ChEMBL active call; ChEMBL-only is an active ChEMBL call without a qualifying PubChem result. Compounds with no positive call and no PubChem GABA-A result are listed separately as not assessable. Assay records differ in design and are not independent replications.",
              "", "The PubChem cross-check is a separate assay-level sensitivity analysis. It does not change the six-pair result or the antagonist conclusion."]
    SUMMARY.write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
