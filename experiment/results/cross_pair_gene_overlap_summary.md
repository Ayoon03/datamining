# Cross-group CTD gene overlap

This comparison uses only the existing CTD chemical-gene CSVs. A shared `gene_id` is a database-record overlap, not evidence that either chemical changes that gene in the same way or has a net joint effect.

## Coverage and method

- Evaluated pairs: 154 (seven stressors × 22 INCB substances). Active CTD input: 6,517 rows; stressor CTD input: 12,043 rows.
- Largest stressor gene sets in the existing CTD extract: Endosulfan 5,132; Fipronil 3,153 unique gene IDs. These reflect database study coverage.
- Pairs with at least one shared CTD `gene_id`: 66; with a shared gene and at least one explicit matching organism: 58; with at least one shared ID recorded across differing organisms: 56 (different organisms only: 39).
- Gene Jaccard is `|shared gene_id| / |union gene_id|`, using all CTD-associated gene IDs for each chemical. For 10 pairs with both gene sets empty it is left blank (undefined).
- Compound matching uses exact InChIKey first, then exact case-insensitive chemical name. Match method, source row counts, and shared-gene metadata are included in the CSV.
- `shared_gene_details_json` retains each shared ID's gene names and record-level CTD `organism`/`interaction_type` values separately for active and stressor records. Species lists are not collapsed into inferred orthology.

## Three comparison axes

- MIE 667 active UniProt sharing: 6 pairs (existing saved cross-pair result).
- CYP/UGT metabolism-record sharing: 39 pairs (existing metabolism overlap result).
- Broad CTD gene-ID sharing: 66 pairs.
- These are distinct measurements with different source and scope; gene counts reflect recorded study coverage, not interaction magnitude. CTD records alone do not establish interaction direction or size.

## Largest recorded gene-ID overlaps

The following rows are descriptive database-record counts only and must not be used to rank mixture combinations.

| Stressor | INCB substance | Shared gene IDs | Jaccard | Same-organism shared IDs | Different-organism-only IDs | MIE proteins | CYP/UGT enzymes |
|---|---|---:|---:|---:|---:|---:|---:|
| Endosulfan | DIAZEPAM | 44 | 0.0085 | 32 | 11 | 0 | 4 |
| Dieldrin | DIAZEPAM | 36 | 0.0215 | 21 | 14 | 0 | 3 |
| Fipronil | DIAZEPAM | 28 | 0.0087 | 18 | 10 | 2 | 7 |
| Endosulfan | MIDAZOLAM | 25 | 0.0048 | 18 | 7 | 0 | 8 |
| Fipronil | MIDAZOLAM | 25 | 0.0079 | 18 | 7 | 0 | 13 |
| Dieldrin | MIDAZOLAM | 17 | 0.0102 | 8 | 9 | 0 | 5 |
| Endosulfan | OXAZEPAM | 16 | 0.0031 | 3 | 13 | 0 | 3 |
| Picrotoxin | DIAZEPAM | 15 | 0.0872 | 13 | 2 | 0 | 0 |
| Fipronil | OXAZEPAM | 14 | 0.0044 | 5 | 9 | 0 | 6 |
| Endosulfan | FLUNITRAZEPAM | 12 | 0.0023 | 11 | 1 | 0 | 3 |

## Direct neuropsychiatric disease-gene overlap

- Direct CTD disease associations come from the project's MeSH C10/F03 scope; disease names are carried from the existing direct-association CSV.
- Exact GeneID intersection with `disease_genes_direct.csv` (1,639 rows; 537 unique genes) annotates 51 of 154 existing pairs, with 226 pair–gene hits.
- AOP 10 AO seizure (`MESH:D012640`, Seizures) is shown separately: 50 pairs and 180 pair–gene hits.
- The CSV lists shared IDs, symbols, disease names, and per-gene details; the seizure-specific columns identify only direct records for the AO-linked MeSH term.
- A missing disease annotation is not evidence of no disease relation. Coverage is limited both by the interrupted A2M–MDK alphabetic collection span and by the CTD pathway GeneID-to-symbol crosswalk: only 537 direct genes are represented, and genes absent from that crosswalk (including BDNF) were excluded. BDNF, APOE, and CYP3A4 lie within the alphabetic span but are absent; SCN1A, SLC6A4, OPRM1, SNCA, and PSEN1 lie beyond it. Do not rank combinations by these counts.
## Limits

CTD relationship records may describe expression, activity, reaction, cotreatment, or other associations. This analysis preserves recorded relation types and organisms; it does not infer causal direction, effect size, dose, concentration, clinical consequence, or toxicity. A missing shared ID means no overlap was found in these selected files, not that no biological relationship exists.
