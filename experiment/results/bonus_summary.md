# Bonus analyses: psychiatric association and interindividual variability

## Scope

- Substances: the 22 substances included in the MIE 667 network (`mie667_membership.csv`, call = included).
- Every value below is a database-recorded relation (observation); no new links are inferred here.
- A substance with no matching record was queried and returned nothing; it is not the same as not queried.

## Psychiatric association (CTD + ClinicalTrials)

- CTD chemical-disease rows with a keyword-matched disease name: 425; unique diseases: 53.
- CTD evidence_type: direct 175 rows, inferred 250 rows (inferred = CTD inference via a gene, not a curated chemical-disease statement).
- Substances with a CTD match: 16/22; queried with no match: 6.
- Substances with a keyword-matched ClinicalTrials.gov condition: 15/22; queried with no match: 7; matched conditions in total: 328.
- Substances matched in CTD or ClinicalTrials (union): 19/22; matched in neither: 3.
- Per-substance counts are in `bonus_psychiatric_counts.csv` (psychiatric_link = yes / no).

## Interindividual variability (ClinPGx)

- Annotation rows: 136; substances with at least one annotation: 7/22; without: 15 (queried with no annotation: 15; not queried: 0).
- Genes: 17; per-gene role (metabolizing_enzyme / receptor_or_other) and substance counts are in `bonus_variability_genes.csv`.
- Substances without an annotation appear in `bonus_variability.csv` as `no_annotation (retrieved: <time>)` and keep the source_url and retrieved of the no_annotation query record; `not_queried` would mark a substance with no query record.

## Output files

- `bonus_psychiatric.csv`: one row per CTD disease record (substance, disease_id, disease_name, evidence_type, pmid, source_url, retrieved) with the substance's matched ClinicalTrials conditions; rows with an empty disease_name carry ClinicalTrials-only evidence.
- `bonus_psychiatric_counts.csv`: per-substance counts and psychiatric_link.
- `bonus_variability.csv`: ClinPGx annotations per substance, gene and variant.
- `bonus_variability_genes.csv`: per-gene summary.
