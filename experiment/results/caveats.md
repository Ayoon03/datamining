# 한계와 반례

## 1. UniProt 일치 != 결합 부위 일치
AOP 10의 MIE 667은 GABA-A 수용체의 **picrotoxin 부위** 결합이다. ChEMBL이 기록한 GABA-A 표적 결합은 부위를 구분하지 않으므로, 벤조디아제핀(α/γ 경계의 BZD 부위, 양성 조절자)도 같은 UniProt으로 일치한다.
방향이 반대다. picrotoxin 부위 차단은 Cl- 전도를 낮춰 발작을 유도하고, 벤조디아제핀은 Cl- 전도를 높여 발작을 억제한다.
따라서 물질-MIE 변은 edge_kind=inferred로만 쓰고, 부위와 방향은 문헌으로 따로 확인해야 한다.

## 2. 종 혼재
ChEMBL active records include both human and rodent species. `pair_shared_nodes.csv` contains `shared_active` and the node-integration sensitivity columns `shared_active_merged`, `n_uniprot_symbol_duplicates`, and `merged_node_count_delta`. There is no `shared_human_only` column, so these pair counts must not be presented as human-only counts. Check `species` and `target_id` in `evidence_table.csv` for accession-level species information.
### MIE 667 활성 판정의 종 출처

- 활성 22종 중 16종은 래트 UniProt accession P62813 기록만으로 active가 됐다. 사람 UniProt accession(P14867 GABRA1 또는 P31644 GABRA5) 기록이 있는 것은 6종뿐이다.
- Fipronil 교차쌍 6쌍이 정확히 이 6종과 일치하는 까닭은 이 종들에만 사람 accession 기록이 있기 때문이다.
- 따라서 6쌍은 생물학적 선택을 나타내는 것이 아니라, 기록된 accession의 종 차이를 반영한다.
- 출처: `experiment/results/evidence_table.csv`의 `species`와 `target_id` 열, 활성 물질 목록은 `experiment/results/mie667_membership.csv`의 `active_proteins` 열.

## 3. Node integration completed, used as sensitivity analysis
ChEMBL UniProt accessions and CTD gene symbols were normalized to NCBI Gene IDs for pair_shared_nodes.csv, with composite accessions split before deduplication. The integrated counts are retained as a sensitivity analysis and are not the primary pair-ranking measure because splitting a complex assay target can turn one assay record into up to 16 nodes, which is not commensurate with one CTD gene-association record. Applying integration changes ordinal ranks in 220 of 231 pairs; Diazepam/Clonazepam becomes the sensitivity-analysis top pair with 46 nodes, replacing the pre-integration tie between Diazepam/Flunitrazepam and Diazepam/Zolpidem at 29. The six final Fipronil pairs are unchanged.

## 4. AOP-Wiki 상태
현재 덤프에 author_status 필드가 없어 do_not_cite=unknown이다. 보고서에 쓰는 AOP는 해당 페이지에서 직접 확인한다.

## Pathway layer (2026-12-17)

- Reactome and WikiPathways outputs are restricted to human pathways. The input source organism is retained; non-human UniProt accessions therefore commonly have `no_results` in the human Reactome mapping.
- `observed` means the ChEMBL target UniProt accession has a Reactome pathway mapping. It does not establish that the tested chemical activated, inhibited, or caused that pathway response.
- `inferred` means CTD supplies a chemical-to-pathway enrichment record. It is an association derived from CTD's gene/pathway evidence, not a direct chemical perturbation measurement.
- CTD bulk pathway files contain both Reactome and KEGG records. Only `REACT:` records were emitted. KEGG was not queried or collected.
- WikiPathways human GMT encodes NCBI Gene IDs. The join to gene symbols uses exact GeneID values from the existing CTD records; aliases were not inferred.
- CTD chemical status is per input chemical key: 92 mapped to at least one pathway, 96 had a completed query with no pathway rows, and 139 could not be assigned one unique CTD identifier (132 absent, six ambiguous, and unresolved RDX).
- A pathway shared by a compound and stressor is a supplemental overlap only. It does not alter the existing compound screen, interaction interpretation, or original 22-compound/6-of-154 result.
- Shared pathway counts reflect research volume and must not be used to rank combinations. The highest shared-pathway count is Endosulfan × Pentobarbital, not Fipronil.


## CTD disease-gene layer (2026-12-18)

- The CTD disease-gene full scan was not completed. The handoff's `7,525,597` is a source rows scanned counter, not the number of collected associations. The current local association CSV contains 13,426,223 rows, but no persisted scan offset or source-row denominator is available, so the scan percentage cannot be reconstructed.
- A leading space after the comment marker in CTD's `#`-prefixed TSV headers caused `DiseaseName` and `GeneSymbol` lookups to miss. The parser now trims header fields, and existing local rows were repaired from already downloaded CTD snapshots without adding association rows.
- The disease scope has 4,218 named terms; the direct file has 1,639 named rows. The existing disease-gene-pathway table contains 57,806 joins across 537 genes. Disease collection-status accounting remains incomplete; this does not mean pathway joins are absent.
- The available direct-gene set contains 537 symbols and spans A2M through MDK, but this is not a complete alphabetic interval. SCN1A, SLC6A4, OPRM1, SNCA, and PSEN1 are beyond the collected boundary. BDNF, APOE, and CYP3A4 lie inside the A2M–MDK alphabetic span yet are absent from the direct set; their absence must not be attributed to the alphabet cutoff or interpreted as no disease association.
- The 537 direct genes are a strict subset of the 2,572 genes in the existing CTD pathway table. CTD's original association `gene_symbol` was blank, so that table supplied the GeneID-to-symbol crosswalk; genes missing from that crosswalk were excluded. BDNF is a project gene but is absent from the CTD pathway table, illustrating this second coverage filter. Disease-layer coverage is therefore limited by both the interrupted alphabetic scan and the crosswalk filter.
- A missing neuropsychiatric disease-gene annotation on a shared pair means no shared GeneID matched the retained direct set; it does not mean the genes are unrelated to disease. Do not rank combinations by these counts.
- `MESH:D012640` (Seizures) is flagged for the AOP 10 AO (Epileptic seizure). Direct and inferred CTD evidence counts are reported separately; neither establishes causation.


## Metabolism overlap (2026-12-18)

- This analysis uses existing CSVs only. The 117 CYP rows in `evidence_table.csv` all have `activity_call=reported`; this is a different criterion from an active binding call. Interpret the records as CTD-reported substrate, inhibition, metabolism, or other enzyme relationships, not binding affinity.
- Shared enzyme symbols are database-record overlaps across sources. Species are source-specific; only explicit matching species are counted in the stricter field, and no orthology is inferred. ClinPGx records do not provide a species field here.
- GABA-A receptor sharing and CYP/UGT metabolism sharing are distinct mechanisms and may have different directions. Neither by itself determines the net effect of a mixture.
- The database records do not establish exposure, concentration, dose, clinical impact, or toxicity magnitude; none is estimated. Absence of a recorded enzyme association is not evidence that no relationship exists.
- The long stressor enzyme lists (Endosulfan 62; Fipronil 55) reflect differences in CTD study coverage, not the magnitude of metabolic relevance. Do not rank combinations by the number of shared enzymes.
- Cross-pair shared-gene counts reflect study coverage (Fipronil has 3,153 CTD-linked gene IDs), not interaction magnitude; do not rank combinations by shared-gene count. CTD records do not establish effect direction or size.
