# 한계와 반례

## 1. UniProt 일치 != 결합 부위 일치
AOP 10의 MIE 667은 GABA-A 수용체의 **picrotoxin 부위** 결합이다. ChEMBL이 기록한 GABA-A 표적 결합은 부위를 구분하지 않으므로, 벤조디아제핀(α/γ 경계의 BZD 부위, 양성 조절자)도 같은 UniProt으로 일치한다.
방향이 반대다. picrotoxin 부위 차단은 Cl- 전도를 낮춰 발작을 유도하고, 벤조디아제핀은 Cl- 전도를 높여 발작을 억제한다.
따라서 물질-MIE 변은 edge_kind=inferred로만 쓰고, 부위와 방향은 문헌으로 따로 확인해야 한다.

## 2. 종 혼재
ChEMBL 활성에 사람과 설치류가 섞여 있다. pair_shared_nodes.csv의 shared_human_only 열로 사람 자료만 쓴 경우를 따로 볼 수 있다.

## 3. 노드 통합 미실시
ChEMBL의 UNIPROT 노드와 CTD의 SYMBOL 노드를 합치지 않았다. 같은 단백질이 두 번 셀 수 있다. UniProt-Entrez 매핑으로 개선 가능.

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
