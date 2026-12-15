# AOP 10 stressor collection summary

Generated: 2026-12-16T01:59:23+09:00

Active rows use the same activity calling rules as `02_build_network.py`.
UniProt match means an observed ChEMBL activity row contains an accession listed for AOP 10 KE 667; species are from the ChEMBL activity target organism.
The 154 rows enumerate all seven stressors against the 22 included INCB substances; shared accessions require active records on both sides.

| Stressor | ChEMBL active rows | CTD chem-gene rows | GABA-A UniProt match | Matched species | Other recorded target species |
|---|---:|---:|---|---|---|
| Picrotoxin | 0 | 142 | no (—) | — | — |
| Lindane | 4 | 0 | no (—) | — | Homo sapiens;Severe acute respiratory syndrome coronavirus 2 |
| Dieldrin | 10 | 1925 | no (—) | — | Bos taurus;Cavia porcellus;Homo sapiens;Mus musculus;Musca domestica;Oryctolagus cuniculus;Rattus norvegicus |
| Heptachlor | 41 | 258 | no (—) | — | Bacillus anthracis;Equus caballus;Homo sapiens;Rattus norvegicus |
| Endosulfan | 56 | 6042 | no (—) | — | Bacillus anthracis;Drosophila suzukii;Earias;Helicoverpa armigera;Homo sapiens;Oryza sativa;Rattus norvegicus;Sogatella furcifera |
| RDX | 0 | 0 | no (—) | — | — |
| Fipronil | 45 | 3676 | yes (P14867;P31644;Q16445) | Homo sapiens | Apolygus lucorum;Bemisia tabaci;Cheumatopsyche;Ctenocephalides felis;Daphnia magna;Homo sapiens;Mus musculus;Musca domestica;Plasmodium falciparum;Plutella xylostella;Rattus norvegicus;Reticulitermes flavipes;Ricinus communis;Severe acute respiratory syndrome coronavirus 2;Trichogramma nubilale |

Cross-group pairs: 154 (7 × 22).

Files: `stressor_summary.csv`, `aop10_stressor_incb_cross_pairs.csv`.
