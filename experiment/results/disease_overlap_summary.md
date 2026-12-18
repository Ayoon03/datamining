# Disease-based gene and pathway overlap

Disease scope uses CTD MeSH tree numbers under C10 and F03 only. The committed compact gene file retains CTD direct evidence only; the overlap summary keeps inferred counts separately for context. Pathway joins use only the already-collected CTD, WikiPathways, and Reactome tables. Reactome gene joins use exact HGNC symbols in the existing mapped AOP-UniProt table; no additional identifier service was queried.

- Scoped diseases: 4218 (status accounting unavailable (collection status file is incomplete)).
- Project-scoped disease-gene associations: 2986867 rows; distinct genes: 1364 symbols; direct rows 1639, inferred rows 2985228.
- Disease-gene-pathway joins: 57806 rows across 537 genes.
- AOP 10 AO is `Epileptic seizure`; the corresponding MeSH Seizures descriptor (`MESH:D012640`) is flagged separately.

## Set-level comparison

| Set | Input nodes | Targets | Mapped targets | Direct genes | Direct rows | Inferred genes | Inferred rows | Shared pathways | AO seizure |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| 22 active compounds | 22 | 282 | 27 | 10 | 47 | 13 | 54995 | 579 | yes |
| ALPRAZOLAM | 1 | 185 | 19 | 8 | 42 | 10 | 44797 | 488 | yes |
| BROMAZEPAM | 1 | 57 | 12 | 4 | 19 | 5 | 18930 | 186 | yes |
| CAMAZEPAM | 1 | 80 | 11 | 4 | 19 | 5 | 18930 | 188 | yes |
| CLOBAZAM | 1 | 61 | 13 | 4 | 19 | 6 | 23209 | 198 | yes |
| CLONAZEPAM | 1 | 180 | 20 | 9 | 44 | 11 | 46169 | 463 | yes |
| DIAZEPAM | 1 | 230 | 22 | 9 | 44 | 12 | 50448 | 498 | yes |
| ESTAZOLAM | 1 | 66 | 12 | 4 | 19 | 5 | 18930 | 210 | yes |
| ETIZOLAM | 1 | 61 | 12 | 4 | 19 | 5 | 18930 | 190 | yes |
| FLUNITRAZEPAM | 1 | 107 | 14 | 6 | 29 | 7 | 23578 | 195 | yes |
| FLURAZEPAM | 1 | 60 | 11 | 4 | 19 | 5 | 18930 | 186 | yes |
| HALAZEPAM | 1 | 73 | 15 | 6 | 29 | 7 | 23578 | 213 | yes |
| LORAZEPAM | 1 | 148 | 17 | 7 | 34 | 9 | 41521 | 454 | yes |
| LORMETAZEPAM | 1 | 58 | 12 | 4 | 19 | 5 | 18930 | 181 | yes |
| MEDAZEPAM | 1 | 73 | 11 | 3 | 18 | 4 | 13438 | 177 | yes |
| MIDAZOLAM | 1 | 101 | 12 | 4 | 19 | 6 | 23209 | 236 | yes |
| NITRAZEPAM | 1 | 161 | 22 | 9 | 44 | 12 | 50448 | 489 | yes |
| NORDAZEPAM | 1 | 118 | 14 | 6 | 29 | 7 | 23578 | 212 | yes |
| OXAZEPAM | 1 | 93 | 11 | 4 | 19 | 5 | 18930 | 204 | yes |
| PENTOBARBITAL | 1 | 93 | 15 | 6 | 30 | 7 | 26753 | 240 | yes |
| TEMAZEPAM | 1 | 96 | 14 | 6 | 29 | 7 | 23578 | 195 | yes |
| TRIAZOLAM | 1 | 95 | 15 | 6 | 29 | 7 | 23578 | 229 | yes |
| ZOLPIDEM | 1 | 131 | 18 | 7 | 31 | 8 | 30696 | 260 | yes |
| 7 AOP 10 stressors | 7 | 162 | 26 | 9 | 39 | 10 | 46344 | 643 | yes |
| Dieldrin | 1 | 110 | 17 | 6 | 27 | 7 | 36635 | 443 | yes |
| Endosulfan | 1 | 20 | 5 | 2 | 5 | 2 | 10880 | 124 | yes |
| Fipronil | 1 | 35 | 9 | 4 | 16 | 4 | 15097 | 276 | yes |
| Heptachlor | 1 | 21 | 5 | 2 | 5 | 2 | 10880 | 179 | yes |
| Lindane | 1 | 4 | 0 | 0 | 0 | 0 | 0 | 9 | no |
| Picrotoxin | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | no |
| RDX | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | no |
| AOP 10 MIE 667 (12 UniProt) | 12 | 12 | 3 | 2 | 10 | 2 | 4648 | 16 | yes |
| UniProt P08219 | 1 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | no |
| UniProt P14867 | 1 | 1 | 1 | 1 | 8 | 1 | 3276 | 0 | yes |
| UniProt P16305 | 1 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | no |
| UniProt P19150 | 1 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | no |
| UniProt P19969 | 1 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | no |
| UniProt P30191 | 1 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | no |
| UniProt P31644 | 1 | 1 | 1 | 0 | 0 | 0 | 0 | 0 | no |
| UniProt P62812 | 1 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | no |
| UniProt P62813 | 1 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | no |
| UniProt Q16445 | 1 | 1 | 1 | 1 | 2 | 1 | 1372 | 0 | yes |
| UniProt Q8BHJ7 | 1 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | no |
| UniProt Q90845 | 1 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | no |

Inferred associations are 99.95% of scoped records (2,985,228/2,986,867). CTD infers these associations through genes automatically, so this large inferred volume has little discriminatory value between substances. The seizure flag is gene-level: it is set when any mapped target gene has a CTD association to `MESH:D012640`. All 22 active substances inherit `yes` from this shared target-gene association; this does not show a substance-specific seizure effect.

## AOP 10 MIE 667 UniProt results

| UniProt | Species | Symbol | Mapping | Direct disease genes (count) | Direct rows | Inferred rows | AO seizure | Shared pathways |
|---|---|---|---|---:|---:|---:|---|---:|
| P08219 | Bos taurus |  | mapping_failed | 0 | 0 | 0 | no | 0 |
| P14867 | Homo sapiens | GABRA1 | mapped | 1 | 8 | 3276 | yes | 16 |
| P16305 | Mus musculus |  | mapping_failed | 0 | 0 | 0 | no | 0 |
| P19150 | Gallus gallus |  | mapping_failed | 0 | 0 | 0 | no | 0 |
| P19969 | Rattus norvegicus |  | mapping_failed | 0 | 0 | 0 | no | 0 |
| P30191 | Rattus norvegicus |  | mapping_failed | 0 | 0 | 0 | no | 0 |
| P31644 | Homo sapiens | GABRA5 | mapped | 0 | 0 | 0 | no | 1 |
| P62812 | Mus musculus |  | mapping_failed | 0 | 0 | 0 | no | 0 |
| P62813 | Rattus norvegicus |  | mapping_failed | 0 | 0 | 0 | no | 0 |
| Q16445 | Homo sapiens | GABRA6 | mapped | 1 | 2 | 1372 | yes | 12 |
| Q8BHJ7 | Mus musculus |  | mapping_failed | 0 | 0 | 0 | no | 0 |
| Q90845 | Gallus gallus |  | mapping_failed | 0 | 0 | 0 | no | 0 |

Counts summarize existing database records and exact identifier joins. They do not establish that a chemical causes, prevents, or treats a disease.
