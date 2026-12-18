---
name: network-analysis-report
description: 이 저장소의 추출 자료와 분석 결과만 근거로 영문 보고서(20쪽 이하)를 report/report.docx 로 만든다(Markdown 금지). 저장소를 받아 보고서를 만들거나 다시 만들 때 가장 먼저 읽는다.
---

> **가장 중요한 규칙 — 보고서는 `report/report.docx` 파일로만 낸다.**
> 보고서의 영문 문장·절·표는 파일 쓰기/편집 도구의 내용으로만 쓴다. 답변(채팅)에는 한 줄도 쓰지 않는다.
> 파일을 쓰거나 명령을 실행할 수 없는 상태(Plan 모드 등)라면 보고서를 쓰지 말고
> "Build 모드에서 `/report` 를 실행해 주세요" 한 줄만 답하고 끝낸다. 채팅 출력은 대안이 아니라 실패다.

# 이 스킬이 하는 일

저장소에 이미 들어 있는 DB 추출 자료와 분석 결과를 근거로 **영문 보고서를 DOCX 파일로** 만든다.
새로 수집하거나 계산하지 않는다. 근거가 없는 내용은 지어내지 말고 빠진 것을 목록으로 돌려준다.

**이 지침을 수행하는 동안 사람에게 묻지 않는다.** 어디서 읽을지, 어디에 저장할지, 어떤 구성으로 쓸지는
모두 이 지침이 정해 두었다. 정하지 않은 사소한 선택은 스스로 하고 마지막에 한 줄 적는다.
멈추는 경우는 0.3절의 중단 조건뿐이며, 그때도 묻지 말고 이유를 출력하고 끝낸다.

## 결과물은 DOCX 파일이다 — Markdown 은 실패다

| 파일 | 무엇 |
|---|---|
| `report/build_report.py` | 보고서 문장을 담고 `docx_kit.py` 로 DOCX 를 조립하는 스크립트 (이 작업에서 새로 쓴다) |
| `report/report.docx` | 그 스크립트를 **실행해서** 만든 최종 보고서 (제출물) |
| `report/report.pdf` | LibreOffice 가 있으면 쪽수 검사 중 함께 생긴다. 없어도 된다 |

- **`.md`, `.txt` 로 보고서를 저장하지 않는다.** 이전 실행에서 보고서를 `datamining_report.md` 로
  홈 폴더에 저장해 실패했다. 제출 형식은 DOCX/PDF 이고, Markdown 에는 그림이 들어가지 않는다.
- **보고서 본문을 답변(채팅)에 출력하지 않는다.** 영문 문장은 처음부터 `report/build_report.py` 파일 안에만 쓴다.
  답변에 보고서를 먼저 써 보고 나중에 파일로 옮기는 순서도 금지다. 답변에는 저장 경로와 10절의 점검 결과만 쓴다.
- 파일 쓰기 도구로 `report/build_report.py` 를 만들고, 명령 실행 도구로 그 스크립트를 실행한다.
- 서식·그림 삽입·표·검사는 `skill/network-analysis-report/docx_kit.py` 가 이미 해 둔다.
  모델은 **문장과 표 내용만** 쓰고, 이 도구의 함수를 호출한다. 도구 파일은 고치지 않는다.

## 반복해서 틀렸던 것 (쓰기 전에 읽고, 저장 직전에 다시 확인한다)

1. **Markdown 으로 저장했다.** 결과물은 `report/report.docx` 하나다.
2. **저장소 밖(홈 폴더 등)에 저장했다.** 저장 위치는 저장소 루트의 `report/` 로 고정이다.
3. **스크립트를 쓰고 실행하지 않았다.** `python report/build_report.py` 를 실제로 실행하고
   마지막 줄이 `RESULT: PASS` 인지 확인한다.
4. **Figures are included, not just captioned.** Call `kit.figure(doc, "fig1")` through `kit.figure(doc, "fig8")` for all eight figures.
5. **PNG 를 열어 보려다 멈췄다.** 그림은 볼 자료가 아니라 넣을 파일이다. 경로는 도구가 알고 있다.
6. **지침 문장을 보고서에 옮겼다.** "~하지 않는다", "SKILL.md", "skill" 같은 말이 본문에 나오면 실패다.
7. **보고서를 채팅에 출력했다.** 파일이 아니라 답변 본문으로 보고서가 나오면 실패다. 결과물은 `report/report.docx` 뿐이다.
8. **스크립트가 에러로 멈추자 채팅 출력으로 넘어갔다.** `build_report.py` 가 예외(KeyError 등)나 `RESULT: FAIL` 로
   끝나면 에러 메시지를 읽고 `build_report.py` 를 고쳐 다시 실행한다. 에러는 중단 조건이 아니다.
9. **그림이 본문 밖으로 나갔다.** `add_picture(..., height=Mm(105))` 처럼 높이만 주고 그림을 직접 넣어
   가로로 긴 그림이 오른쪽 여백을 넘었다. 그림은 **`kit.figure(doc, "figN")` 로만** 넣는다.
   `doc.add_picture`·`run.add_picture` 를 build_report.py 에서 직접 부르지 않는다.
10. **`docx_kit` 함수를 build_report.py 안에 다시 만들었다.** 그 결과 그림 번호가 전부 `Figure 1.` 이 되고
   그림이 6장만 들어갔다. `import docx_kit as kit` 로 불러 쓰기만 하고, 같은 일을 하는 함수를 새로 쓰지 않는다.
11. **마지막 점검을 건너뛰었다.** 저장은 반드시 `kit.save_and_check(doc)` 로 한다(넘치는 그림을 본문 폭에 맞추고
   그림 8장·번호 순서·폭을 검사한다). 끝난 뒤 `python -X utf8 skill/network-analysis-report/docx_kit.py report/report.docx`
   를 한 번 더 실행해 `RESULT: PASS` 를 확인한다.
12. **그림을 새로 그려 넣었다.** matplotlib 등으로 DB 연결도 같은 그림을 직접 그려 넣었고, 그 그림이 여백 밖으로 잘렸다.
   그림은 `experiment/results/figures/` 의 8장(fig1~fig8)뿐이다. 새 그림·새 PNG 를 만들지 않는다. 9장 이상이면 실패다.
13. **글자를 11pt 보다 작게 썼다.** 본문·표·캡션 모두 **11pt** 다(과제 요건). `size=` 인자를 넘기지 않으면 도구가 11pt 로 쓴다.
   글자 크기를 줄여 쪽수를 맞추지 않는다.
14. **물질의 약리 분류를 기억으로 적었다.** 코카인을 오피오이드로 적은 보고서가 나왔다. 코카인은 자극제이자
   국소마취제다. 오피오이드·벤조디아제핀·바르비투르산염·자극제 같은 분류는 **어느 DB 추출 파일에도 없으므로**
   `data/substance_classes.csv` 에서만 읽는다. 아래 7절의 분류 규칙을 따른다.
15. **본문의 순위와 표가 어긋났다.** 4.4절 본문은 "두 쌍이 최상위로 동점"이라 쓰고 표 4 에는 한 쌍만 실렸다.
   원인은 표를 손으로 옮겨 적고 동점 행을 빠뜨린 것이다. 순위 문장과 표는 **같은 정렬 결과**에서 만든다(7.0b).

# 0. 시작 전에

## 0.1 저장소 루트 찾기

`skill/network-analysis-report/SKILL.md` 가 들어 있는 폴더가 저장소 루트다. 이 지침의 모든 경로는
그 루트 기준이고, 모든 명령은 **루트에서** 실행한다.

1. 현재 작업 폴더나 그 상위에 위 파일이 있으면 그곳이 루트다.
2. 없으면 `git clone https://github.com/Ayoon03/datamining` 으로 받아 그 폴더를 루트로 쓴다.
3. clone 도 안 되면 0.3절 중단 조건에 해당한다. raw 주소에서 글만 읽어 Markdown 을 만드는 것으로 대신하지 않는다.

## 0.2 도구 준비

    python -c "import docx" || python -m pip install python-docx

Windows 에서 `python` 이 없으면 `py` 를 쓴다. 출력은 UTF-8 이 되도록 `python -X utf8` 로 실행한다.

## 0.3 중단 조건

다음이면 보고서를 만들지 않고 이유를 출력한다. **어느 경우에도 .md 로 대신 저장하지 않는다.**

- 저장소 파일(특히 `experiment/results/` 와 그림 8장)을 로컬에서 읽을 수 없다
- python-docx 를 쓸 수도 설치할 수도 없다
- 2절 근거 점검이 통과하지 않는다
- 쓰려는 수치의 출처 파일을 지목할 수 없다

코드를 실행할 수 없는 환경이라면 `report/build_report.py` 만 저장하고, 실행 명령
`python -X utf8 report/build_report.py` 를 답변에 적고 끝낸다. 이때도 Markdown 보고서는 만들지 않는다.

# 1. 먼저 읽을 파일

| 읽을 것 | 무엇이 들어 있나 |
|---|---|
| `README.md` | 저장소 구성 |
| `data/SOURCES.md` | DB별 질문·접근방법·레코드 수·조회일 |
| `experiment/results/network_summary.md` | 네트워크와 쌍 비교 결과 |
| `experiment/results/pathway_summary.md` | pathway-layer summary; if absent, read the pathway CSVs directly |
| `experiment/results/disease_overlap_summary.md` | disease-gene and pathway overlap summary |
| `experiment/results/metabolism_summary.md` | existing-data CYP/UGT associations and active–stressor overlap |
| `experiment/results/cross_pair_gene_overlap_summary.md` | broad CTD gene-ID overlap across all 154 stressor–INCB pairs |
| `experiment/results/stressor_summary.md` | 교차쌍 결과 (최종 조합의 근거) |
| `experiment/results/bonus_summary.md` | 가산점 분석 2종 |
| `experiment/results/caveats.md` | 한계와 반례 |
| `experiment/results/figures/figures.md` | 그림 8장의 캡션과 출처 CSV |
| `experiment/attempt_log.md` | 시도·실수·개선 기록 |
| `skill/network-analysis-report/references.md` | 인용 가능한 문헌 R1~R6 |

분석 스크립트(`experiment/0*.py`, `experiment/make_figures.py`)는 실행하지 않아도 된다.
실행했는데 실패하면 오류를 기록하고 기존 산출물을 쓰되 한계에 적는다.

# 2. 작성 전 근거 점검 (통과해야 작성한다)

1. 추출 자료의 모든 행에 DB 이름, 출처 URL, 조회일이 있는가. 없는 행은 근거로 쓰지 않는다.
2. 종·단위·조건이 필요한 값에 그 정보가 있는가. 없으면 "조건 미상"으로 표시하고 결론에서 뺀다.
3. 보고서의 모든 수치가 아래 3절 또는 `experiment/results`의 CSV에서 나온 것인가. 아니면 쓰지 않는다.
4. 사용 불가 표시가 있는 자료는 근거로 쓰지 않고 구조 설명에만 쓴다.

# 3. 핵심 수치 — 숫자는 여기서만 가져온다

이 표에 없고 `experiment/results`의 CSV에도 없는 숫자는 보고서에 쓰지 않는다.
값을 그대로 쓰고 반올림하거나 다시 계산하지 않는다.

## 대상 물질
- INCB 원본 373행 → 단일 구조 없는 34행 제외 → 중복 InChIKey 19행 병합 → **고유 320종**
- 대상은 INCB 통제 목록 320종이다. 항정신병약이나 항우울제처럼 통제 목록 밖의 정신과 약물은 과제 범위가 아니며, 없는 것이 결함이 아니다.
- 미확정 구조 연결 2건(Green PM 017, Green PT 002)은 unresolved로 유지

## 데이터베이스 8종
| DB | 레코드 | 자료가 있는 물질 |
|---|---:|---:|
| ChEMBL | 30,924 | 197 / 320 |
| CTD chem-gene | 31,803 | 147 / 320 |
| CTD chem-disease | 91,070 | 147 / 320 |
| AOP-Wiki | AOP 604, 고유 KE 1,611, KER 2,393 | 해당 없음 |
| PubChem BioAssay | 66,003 | 214 / 320 |
| ClinPGx | 3,653 | 42 / 320 |
| ClinicalTrials.gov | 7,404 (고유 NCT 6,396) | 71 / 320 |
| Reactome | 1,621 UniProt-pathway; 2,889 pathway hierarchy rows | pathway layer |
| WikiPathways | 17,898 gene-pathway rows | pathway layer |

## Pathway layer
- Scoped nodes: 534 UniProt, 4,494 gene-symbol, and 327 chemical nodes (5,355 total; `data/pathway_target_nodes.csv`).
- Collected rows: CTD 32,568 gene-pathway and 6,095 chemical-pathway; Reactome 1,621 UniProt-pathway and 2,889 hierarchy; WikiPathways 17,898 gene-pathway. Read from their respective `data/pathway_*.csv` files.
- Shared pathways: 80/154 active-compound/stressor pairs have at least one shared pathway; 1,350 pair-to-pathway rows across 187 distinct pathways (`experiment/results/pathway_overlap.csv`, `pathway_common_pathways.csv`).

## Disease layer
- CTD MeSH C10/F03 scope: 4,218 diseases; direct disease-gene associations: 1,639 rows (`data/disease_scope.csv`, `data/disease_genes_direct.csv`).
- Disease-gene-pathway joins: 57,806 rows across 537 genes (`data/disease_gene_pathways.csv`).
- AOP 10 MIE 667: 12 proteins, 3 mapped in the existing human UniProt layer (`experiment/results/disease_overlap.csv`).

## 선택한 경로
- **AOP 10**: MIE 667 → KE 64 → KE 669 → KE 682 → KE 616 → **AO 613 (epileptic seizure)**
- KER 근거 등급: High 4건, Moderate 1건
- MIE 667에 기재된 단백질 12개

## 활성 판정
- MIE 667 단백질에 ChEMBL 기록이 있는 물질 **46종** → 활성 기록 있음 **22종**, 제외 **24종**
- 제외 기준: 농도형 지표(IC50/Ki/Kd/EC50/AC50)에서 `standard_relation` 이 `>` 또는 `>=`
  (시험한 농도까지 반응이 없었다는 뜻이므로 결합 근거가 아니다)
- 제외된 24종에 오피오이드 7종과 바르비투르산염 3종(amobarbital, butalbital, butobarbital)이 포함된다
- 근거: `experiment/results/mie667_membership.csv`
- 종별 내역: 활성 22종 중 16종은 래트 accession P62813 단독 기록으로 active가 되었고, 사람 accession(P14867 GABRA1 또는 P31644 GABRA5) 기록이 있는 것은 6종뿐이다. 종은 `experiment/results/evidence_table.csv`의 `species` 및 `target_id` 열에서 읽는다.
- 표 2에는 accession별 종을 보여 주는 `Species` 열을 넣고, 종 정보를 하드코딩하지 말고 기존 evidence CSV에서 읽는다.

## INCB 물질끼리의 쌍 (같은 방향)
- 쌍 231개, 모두 공통 노드 1개 이상
- 공통 노드 값 17가지(최소 1, 최대 29), 1위 동점 2쌍
- 1위(동점 2쌍, 각 29): **Diazepam × Flunitrazepam**, **Diazepam × Zolpidem**. 두 쌍을 함께 쓴다(한 쌍만 쓰면 틀린다)
- 2위 Diazepam × Midazolam 23, 3위 Diazepam × Triazolam 20
- 표 4 는 `shared_active` 숫자 내림차순 상위 15행이며, 두 29쌍이 모두 들어가야 한다 (7.0b)
- 근거표 553행 (`evidence_table.csv`)

## 교차쌍 — 최종 결과
- AOP 10의 대표 stressor 7종 × 활성 INCB 22종 = **154쌍**
- 공유 활성 GABA-A UniProt이 있는 칸 **6개뿐이고 모두 Fipronil 행**이다
- Fipronil × Alprazolam / Diazepam / Flunitrazepam / Triazolam / Zolpidem: **P14867, P31644** (각 2개)
- Fipronil × Pentobarbital: **P14867** (1개)
- P14867 = human GABRA1, P31644 = human GABRA5. 두 쪽 모두 Homo sapiens 기록이다
- 나머지 stressor 6종은 GABA-A 활성 일치가 없다. Picrotoxin과 RDX는 ChEMBL 활성 0행이고,
  RDX는 구조 미확정이라 조회하지 못했다 (조회했으나 없음 ≠ 조회 못 함)

## 가산점
- 정신·신경: CTD 425행(direct 175, inferred 250), 고유 질환 53개, 16/22종.
  ClinicalTrials 조건 328개, 15/22종. 둘 중 하나라도 있는 물질 19/22종, 없는 물질 3종
- 개인차: ClinPGx 주석 136행, 7/22종, 유전자 17개.
  CYP2C19 38 · CYP3A4 30 · VDR 12 · CYP3A5 11 · UGT2B15 11

# 4. 보고서 구조와 쪽 예산

상한은 20쪽, 목표는 **14쪽 이하**다. 같은 내용이면 짧은 쪽이 낫다.

| 절 | 내용 | 쪽 | 그림·표 |
|---|---|---:|---|
| Abstract | 문제, 물질 수와 DB 수, 연결 방법, 최종 조합, 가장 큰 한계. 각 한 문장 | 0.5 | — |
| 1. Introduction | 혼합 독성을 단일 물질 자료로 판단하기 어려운 이유, 이 보고서가 답하는 질문 | 1 | — |
| 2. Data sources | DB별로 무엇을 왜 뽑았는지 | 1.5 | 표 1 |
| 3. Linking method | 식별자 정규화, 활성 판정 규칙, 실선과 점선의 구분 | 2 | fig1 |
| 4.1 The pathway | AOP 10과 MIE 667 | 1 | fig2 |
| 4.2 Which substances bind | 46종 → 22종, 제외 사유 | 1 | 표 2 |
| 4.3 Cross-group pairs | 154 pairs compared across MIE protein, CYP/UGT, CTD gene, and direct disease-gene axes; explain that the six Fipronil pairs match the six compounds with human accessions; show AO seizure genes separately and do not rank pairs by overlap | 2 | fig3; fig7; `cross_pair_gene_overlap.csv`; `cross_pair_gene_overlap_summary.md` |
| 4.4 Same-group pairs | INCB 물질끼리의 공통 노드. 조합 분석 공통 MIE 노드 대부분이 래트 기록 기반임을 밝힌다. 순위·동점 문장은 `kit.top_shared_pairs()` 의 값으로만 쓴다 | 0.75 | fig5; 표 4 |
| 4.5 Evidence coverage | stressor별 자료량 차이 | 0.75 | fig4 |
| 4.6 Pathway and disease layers | Pathway nodes and source rows, disease-gene joins, top shared-pathway table | 1.5 | fig8; `pathway_common_pathways.csv`; `disease_overlap_summary.md` |
| 4.7 Metabolism overlap | CYP/UGT associations and shared-enzyme pairs; distinguish receptor sharing | 1 | `metabolism_overlap.csv`; `metabolism_summary.md` |
| 5. Bonus analyses | 정신질환 연관, 개인별 차이 | 1.5 | fig6 |
| 6. Attempts and improvements | `attempt_log.md`에서 | 1 | 표 3 |
| 7. Limitations | `caveats.md`에서 | 1 | — |
| 8. Conclusion | 가장 방어 가능한 주장 하나와 다음 검증 한 가지 | 0.5 | — |
| References | R1~R6 | 1 | — |
| Total | Planned sections, tables, and figures | 18 | max 20 pages |

# 5. 그림

`experiment/results/figures/` 의 PNG를 그대로 넣는다. 새로 그리지 않는다.
캡션은 `figures.md` 의 문장을 쓰고, 그림 하나당 해석은 **한 문장**만 쓴다.
그림에서 읽을 수 있는 값을 본문에 다시 나열하지 않는다.

# 6. 용어 (한 개념에 한 이름)

AOP · AOP network · MIE(molecular initiating event) · KE(key event) · KER(key event relationship) ·
AO(adverse outcome) · node · shared node · interaction · additive · synergistic · antagonistic ·
observed(DB가 기록한 관계) · inferred(분석자가 제안한 연결)

## 7.0b 순위·동점 문장은 계산해서 쓴다

"최상위", "동점", "2위" 같은 말은 CSV 를 정렬해 나온 값으로만 쓴다. 눈으로 읽은 표의 첫 줄을 최상위라고 쓰지 않는다.

    pairs, f = kit.top_shared_pairs(15)          # experiment/results/pair_shared_nodes.csv, shared_active 기준
    kit.para(doc, f"... {f['n_tied_at_top']} pairs tie at the top with {f['top_value']:.0f} shared active nodes, "
                  f"ahead of {f['runner_up_value']:.0f} ...")

- 표도 같은 정렬로 만든다: `kit.table_from_csv(..., sort_by="shared_active", limit=15)`.
  **표 행을 손으로 타이핑하지 않는다.** CSV 값은 문자열이라 그냥 정렬하면 `9` 가 `29` 보다 위로 간다.
- `limit` 때문에 동점 행이 잘리면 도구가 `[WARN]` 을 찍는다. 그때는 `limit` 을 올려 동점을 모두 넣는다.
  **본문이 말하는 동점 쌍이 표에 없으면 모순이다.** `save_and_check` 가 최상위 동점 쌍이 문서에 다 있는지 검사한다.
- 다른 CSV 의 순위도 같은 방법으로 쓴다: `kit.rank_facts(kit.read_csv(경로), 열이름)`.

# 7. 판단 규칙

- 종 혼재를 일반론으로만 쓰지 않는다. 이 MIE 667 활성 판정에서는 22종 중 16종이 래트 P62813 기록만으로 active가 되었고, 사람 accession 기록은 6종에 있다. Fipronil 교차쌍 6쌍이 이 6종과 일치하는 것은 기록된 accession의 종 차이를 반영하며, 생물학적 선택을 뜻하지 않는다. 종은 `evidence_table.csv`의 `species` 열에서 확인한다.

## 7.0 물질의 분류는 분류표에서만 읽는다

물질의 약리 분류(오피오이드, 벤조디아제핀, 바르비투르산염, 자극제, 살충제 …)는 수집한 DB 자료에 들어 있지 않다.
기억으로 분류를 붙이면 틀린다. 분류는 `data/substance_classes.csv` 의 `pharmacological_class`,
`chemical_class`, `mechanism_note` 열에서만 읽고, 문장에 직접 타이핑하지 않는다.

    kit.class_of("COCAINE")                      # 'CNS stimulant and local anaesthetic'
    kit.class_of("FIPRONIL", "chemical_class")   # 'phenylpyrazole'

- 분류표에 없는 물질이면 `kit.class_of` 가 멈춘다. 그때는 `data/substance_classes_curated.csv` 에 행을 추가하고
  `python -X utf8 data/build_substance_classes.py` 를 실행해 분류표를 다시 만든다. 추측해서 쓰지 않는다.
- 물질을 묶어 부를 때도 분류표의 말을 쓴다. 예: 코카인은 자극제·국소마취제이며 **오피오이드가 아니다.**
- 분류표의 `class_source` 가 밝히듯 이 분류는 DB 추출이 아니라 분석자 큐레이션이다. 보고서에서 분류를 근거로
  내세울 때는 출처를 `data/substance_classes.csv` 로 적는다.
- `save_and_check` 가 본문을 문장 단위로 훑어 물질 이름과 어긋난 분류어가 같은 문장에 있으면 FAIL 로 알린다.


- 기본 판단: 공통 노드에 많이 연결되는 조합일수록 상호작용 가능성이 높다고 본다.
  공통 노드 수와 그 노드가 나온 DB를 함께 쓴다.
- **결론을 바꾸지 않는다.** 최종 조합은 **Fipronil × GABA-A 작용 약물(벤조디아제핀 4종, Zolpidem, Pentobarbital)**이고,
  방향은 **길항(antagonistic)** 이다. 피프로닐은 GABA-A 염화물 통로를 차단해 발작을 일으키고,
  벤조디아제핀 4종과 Zolpidem(Z-약물)은 조절 부위에서, Pentobarbital(바르비투르산염)은 별도 결합 부위에서 GABA-A 수용체 기능을 강화할 수 있다. 약물별 작용 부위와 양상은 서로 다르며, 이 기전 설명만으로 실제 혼합 노출에서 효과가 상쇄된다고 단정하지 않는다.
  과제 정의상 상호작용에는 독성 증가뿐 아니라 효과 감소(해독)도 포함된다.
- 상승·상가·길항 분류는 혼합 관측치나 방향 정보가 있을 때만 한다.
  이 저장소에는 혼합 투여 관측치가 없으므로, 방향은 문헌(R1, R3, R5)으로만 말하고
  강도는 말하지 않는다.
- UniProt이 같다고 결합 부위가 같은 것은 아니다. 부위와 방향은 DB가 아니라 문헌에서 온다.
  보고서에서 이 점을 명시한다.
- 점수가 같거나 노드가 한 DB에서만 나오면 순위를 만들지 않고 "구분할 수 없다"고 쓴다.
- 같은 논문을 인용한 DB 두 곳은 독립 근거 두 건이 아니다.
- 반례와 결측을 지지 근거와 나란히 쓴다. 제외된 24종, 자료가 없는 3종, 조회하지 못한 RDX를
  결과 절 안에서 언급한다.
- 그림에서 실선은 DB가 기록한 관계, 점선은 분석자가 제안한 연결이다.

- Shared-pathway counts reflect research volume, not biological relevance; do not use them to rank combinations.
- The 117 CYP evidence rows use `activity_call=reported`; interpret them as recorded substrate, inhibition, or other enzyme relationships, not binding-affinity evidence. Do not infer concentration or clinical impact.
- CYP/UGT overlap and GABA-A receptor overlap are distinct mechanisms; their directions may differ. Database-recorded overlap alone does not establish a net interaction.
- The disease layer uses CTD alone. Its 537 direct genes are a strict subset of the 2,572 genes in the existing CTD pathway table because the original CTD `gene_symbol` was blank and that table supplied the GeneID-to-symbol crosswalk; genes absent from the crosswalk were excluded (for example, BDNF).
- The interrupted direct-gene scan spans A2M through MDK but does not cover every symbol in that alphabetic interval. SCN1A, SLC6A4, OPRM1, SNCA, and PSEN1 are beyond the boundary; BDNF, APOE, and CYP3A4 are within it but absent from the direct set. Absence from this layer means outside or missing from its collection filters, not absence of disease association.
- Disease-associated proteins were not collected directly; disease genes were cross-referenced at gene level to the existing UniProt layer.

# 8. 문헌

`references.md` 의 R1~R6만 인용한다. 본문에는 `[R1]` 형태로 쓰고,
References 절에서 저자·연도·DOI 또는 PMID를 적는다. 블로그와 출처 불명 자료는 쓰지 않는다.
문헌은 방향(길항)과 결합 부위를 말할 때만 쓰고, 수치를 대신하지 않는다.

# 9. 분량과 문체

- 영문으로 쓴다. 표와 그림을 먼저 두고 본문은 해석 한두 문장만 쓴다.
- 문단은 3문장 이하. 절 사이를 잇는 문장, 방금 쓴 문단을 요약하는 문장은 쓰지 않는다.
- 확정 어조는 자료로 확인된 내용에만 쓴다. DB에서 나온 사실은 평서문으로,
  기전 설명은 `suggests`, `is consistent with`, `may` 로 쓴다.
- 과장하는 형용사(significant, remarkable, striking)를 쓰지 않는다.
- 분량이 넘으면 문장을 줄이고 표와 그림으로 옮긴다. 절을 통째로 지우지 않는다.

# 10. 출력 — 어떻게 만드는가

`report/build_report.py` 를 작성하고 **저장소 루트에서 실행해서** `report/report.docx` 를 만든다.

    python -X utf8 report/build_report.py

스크립트만 쓰고 끝내지 않는다. 실행이 `RESULT: FAIL` 로 끝나면 FAIL 항목을 고치고 다시 실행한다.

그다음 저장된 파일을 독립적으로 다시 점검한다. 이 명령도 `RESULT: PASS` 여야 끝난다.

    python -X utf8 skill/network-analysis-report/docx_kit.py report/report.docx

**그림 크기 규칙:** 그림은 본문 폭(A4, 여백 25.4mm → 159mm)을 넘으면 안 된다. `kit.figure` 가 폭 160mm·높이 105mm
상한 안에서 비율을 유지해 넣고, `save_and_check` 가 저장 직전에 넘치는 그림을 다시 줄인다. 그러므로 그림 크기를
build_report.py 에서 따로 정하지 않는다(`width=`/`height=` 를 쓰지 않는다).

## 나눠 쓰기 — 한 번에 전체를 쓰지 않는다

보고서 전체를 한 번의 도구 호출에 담으면 호출이 실패하거나 잘리기 쉽고, 그때 답변에 보고서를 쏟아내는
실패가 반복됐다. `report/build_report.py` 는 아래 순서로 **여러 번에 나눠** 쓴다.

1. 파일 쓰기 도구로 `report/build_report.py` 를 새로 만든다: import, CSV 읽기, `kit.new_document`, Abstract,
   1절, 2절까지. 마지막 줄은 `# --- next section ---` 로 둔다.
2. 편집 도구로 `# --- next section ---` 줄을 "다음 절 코드 + `# --- next section ---`" 로 바꾼다.
   **한 번에 한 절씩** 3절, 4절(소절이 길면 4.1~4.3, 4.4~4.6 두 번), 5절, 6절, 7절, References 순서로 반복한다.
3. 마지막 편집에서 `# --- next section ---` 를 `kit.save_and_check(doc)` 로 바꾼다.
4. 실행한다. 에러가 나면 에러가 난 줄만 편집 도구로 고쳐 다시 실행한다. 파일 전체를 다시 쓰지 않는다.

## build_report.py 의 뼈대

아래 뼈대를 그대로 쓰고, `...` 자리에 4절 구조대로 영문 문장을 채운다.

```python
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "skill" / "network-analysis-report"))
import docx_kit as kit

# 숫자는 CSV 에서 읽는다. 문장에 직접 타이핑하지 않는다.
members = kit.read_csv("experiment/results/mie667_membership.csv")
n_mie = len(members)                                          # 46
n_active = sum(r["call"] == "included" for r in members)      # 22
pairs = kit.read_csv("experiment/results/aop10_stressor_incb_cross_pairs.csv")
shared = [r for r in pairs if int(r["n_shared_active_mie_uniprot"]) > 0]   # 6쌍

doc = kit.new_document(
    "Neurotoxic Mixture Candidates among INCB-Controlled Substances",
    "Linking ChEMBL, CTD, AOP-Wiki, PubChem, ClinPGx and ClinicalTrials.gov through AOP 10")

kit.heading(doc, "Abstract")
kit.para(doc, f"... {n_active} of {n_mie} substances ... {len(shared)} of {len(pairs)} cross-group pairs ...")

kit.heading(doc, "1. Introduction")
kit.para(doc, "...")

kit.heading(doc, "2. Data sources")
kit.table(doc, ["Database", "What was extracted", "Records", "Substances covered"],
          [["ChEMBL", "...", "30,924", "197 / 320"], ...],
          caption="Databases used and what was extracted from each.",
          source="data/SOURCES.md")

kit.heading(doc, "3. Linking method")
kit.figure(doc, "fig1", interpretation="...한 문장...")
# 4.1 -> fig2, 4.3 -> fig3 and fig7, 4.4 -> fig5, 4.5 -> fig4, 4.6 -> fig8, 5 -> fig6

from build_report import add_table2
kit.heading(doc, "4.2 Which substances bind")
add_table2(doc, kit)  # Includes Species from evidence_table.csv.

kit.table_from_csv(doc, "experiment/results/aop10_stressor_incb_cross_pairs.csv",
                   ["stressor_name", "incb_name", "shared_active_mie_uniprot"],
                   caption="The six cross-group pairs that share an active GABA-A target.",
                   headers=["Stressor", "INCB substance", "Shared UniProt"],
                   where=lambda r: int(r["n_shared_active_mie_uniprot"]) > 0)

...
kit.references(doc, ["[R1] Mohamed F, et al. ... 2004;42(7). DOI: 10.1081/CLT-200041784.", ...])
| `save_and_check(doc)` | Shrinks any figure wider than the text width, then checks the saved report: eight figures, figure width, Figure/Table numbering, no zero line spacing, prohibited terms or Korean, required terms, and page count (measured with LibreOffice/Word when available, estimated otherwise) |
```

## docx_kit 함수

| 함수 | 하는 일 |
|---|---|
| `new_document(title, subtitle)` | A4, 여백 1인치, Calibri 11pt, 줄간격 1.0 문서를 만든다 |
| `heading(doc, text, level=1)` | 절 제목 (level 2 = 4.1 같은 소절) |
| `para(doc, text)` | 본문 문단. `**굵게**` 만 해석한다 |
| `bullets(doc, items)` | 글머리표 목록 |
| `figure(doc, "fig1"~"fig8", caption=None, interpretation=None)` | PNG 를 실제로 삽입하고 `Figure n.` 캡션(기본값은 `figures.md` 문장)을 붙인다. 높이 105mm 상한 |
| `table(doc, header, rows, caption, source)` | `Table n.` 번호·캡션·출처가 붙은 표 (11pt) |
| `table_from_csv(doc, rel_path, columns, caption, headers=, where=, limit=, sort_by=, descending=True)` | CSV 열을 그대로 표로. `sort_by` 는 숫자 정렬 |
| `read_csv(rel_path)` | CSV 를 dict 목록으로 (BOM 처리) |
| `sort_rows(rows, key)` | 숫자 열로 정렬 (문자열 정렬 방지) |
| `rank_facts(rows, key)` | 최상위 값·동점 행 수·2위 값을 돌려준다. 순위 문장은 이 값으로만 쓴다 |
| `top_shared_pairs(n=15)` | 4.4절용 상위 쌍과 순위 사실 (`pair_shared_nodes.csv`) |
| `fmt(n)` | 천 단위 쉼표 |
| `class_of(name, field='pharmacological_class')` | 물질의 약리·화학 분류를 `data/substance_classes.csv` 에서 읽는다 |
| `references(doc, refs)` | References 절 |
| `save_and_check(doc)` | Shrinks any figure wider than the text width, then checks the saved report: eight figures, figure width, Figure/Table numbering, no zero line spacing, prohibited terms or Korean, required terms, and page count (measured with LibreOffice/Word when available, estimated otherwise) |

- 그림·표 번호는 도구가 등장 순서대로 붙인다. 본문에서 가리킬 때는 4절 표의 순서
  (fig1 -> Figure 1, fig2 -> Figure 2, fig3 -> Figure 3, fig5 -> Figure 4, fig4 -> Figure 5, fig6 -> Figure 6, fig7 -> Figure 7, fig8 -> Figure 8) follows section 4 order.
- 표를 그림으로 만들지 않는다. 새 그림을 그리지 않는다.
- 쪽수가 20쪽을 넘거나 추정 18쪽을 넘으면 9절대로 문장을 줄이고 다시 실행한다. 글자 크기·여백·줄간격을 조여서 맞추지 않는다.

## 답변에 쓸 것 (10줄 이내)

- 저장한 파일 경로, 두 점검 명령의 `RESULT` 줄
- 필수 6항목이 들어간 절 번호를 한 줄로 (예: `①2 ②3 ③4.3 ④References ⑤6 ⑥PASS`), 하지 못한 항목과 이유
- **보고서 내용을 요약하거나 절 내용을 옮기지 않는다.** 답변에 영어 문단이 있으면 실패다.

필수 6항목: ① 사용한 DB에서 추출한 정보 ② 서로 다른 데이터를 연결한 방법
③ 최종 조합과 그렇게 본 이유 ④ DB 밖 문헌 ⑤ 시도·실수·개선 ⑥ 영문 20쪽 이하

# 11. 재현과 개선

- 같은 저장소로 다시 작성해도 **최종 조합(Fipronil × GABA-A 작용 약물(벤조디아제핀 4종, Zolpidem, Pentobarbital)), 방향(길항),
  22종이라는 분석 대상, 154쌍 중 6쌍**이라는 핵심 결론이 유지되어야 한다.
- 문체가 어색하거나 결론이 달라지면 `report/` 의 보고서를 직접 고치지 말고
  이 파일의 규칙을 고쳐 다시 생성한다.
