# Node integration summary

UniProt accessions and CTD symbols were normalized through NCBI Gene IDs. Duplicate counts were computed as the unique Entrez genes represented in both namespaces, while source composite assay targets retain their original counting unit.

- Pairs analyzed: 231
- UniProt accessions mapped: 6
- Rank changes: 2

| Pair | Before rank | Merged rank | Before nodes | Merged nodes | Cross-namespace duplicates |
| --- | ---: | ---: | ---: | ---: | ---: |
| DIAZEPAM / FLUNITRAZEPAM | 1 | 2 | 29 | 26 | 3 |
| DIAZEPAM / ZOLPIDEM | 2 | 1 | 29 | 29 | 0 |

Diazepam / Triazolam had 0 normalized cross-namespace duplicates (20 before and 20 after integration); its rank is unchanged.

The merged count subtracts each unique cross-namespace protein duplicate once from the original shared-node count; it does not add new evidence edges.
