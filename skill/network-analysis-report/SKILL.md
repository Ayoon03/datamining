---
name: network-analysis-report
description: 이 저장소의 추출 자료와 분석 결과만 근거로 영문 보고서(20쪽 이하)를 작성한다. 저장소를 받아 보고서를 만들거나 다시 만들 때 가장 먼저 읽는다.
---

# 이 스킬이 하는 일

저장소에 이미 들어 있는 DB 추출 자료와 분석 결과를 근거로 **영문 보고서**를 쓴다.
새로 수집하거나 계산하지 않는다. 근거가 없는 내용은 지어내지 말고 빠진 것을 목록으로 돌려준다.

## 결과물은 파일이다

**보고서 본문을 답변에 출력하지 않는다.** 아래 두 파일을 저장소에 저장하는 것이 이 작업의 결과물이다.

| 파일 | 무엇 |
|---|---|
| `report/build_report.py` | python-docx로 보고서를 조립하는 스크립트 |
| `report/report.docx` | 그 스크립트를 실행해 만든 보고서 |

답변에는 저장한 경로와 10절의 점검표만 쓴다. 본문을 채팅에 길게 풀어 쓰면 이 작업은 실패한 것이다.
자세한 작성 방법은 10절에 있다. **10절을 먼저 읽고 시작한다.**

# 1. 먼저 읽을 파일

| 읽을 것 | 무엇이 들어 있나 |
|---|---|
| `README.md` | 저장소 구성 |
| `data/SOURCES.md` | DB별 질문·접근방법·레코드 수·조회일 |
| `experiment/results/network_summary.md` | 네트워크와 쌍 비교 결과 |
| `experiment/results/stressor_summary.md` | 교차쌍 결과 (최종 조합의 근거) |
| `experiment/results/bonus_summary.md` | 가산점 분석 2종 |
| `experiment/results/caveats.md` | 한계와 반례 |
| `experiment/results/figures/figures.md` | 그림 6장의 캡션과 출처 CSV |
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
- 미확정 구조 연결 2건(Green PM 017, Green PT 002)은 unresolved로 유지

## 데이터베이스 6종
| DB | 레코드 | 자료가 있는 물질 |
|---|---:|---:|
| ChEMBL | 30,924 | 197 / 320 |
| CTD chem-gene | 31,803 | 147 / 320 |
| CTD chem-disease | 91,070 | 147 / 320 |
| AOP-Wiki | AOP 604, 고유 KE 1,611, KER 2,393 | 해당 없음 |
| PubChem BioAssay | 66,003 | 214 / 320 |
| ClinPGx | 3,653 | 42 / 320 |
| ClinicalTrials.gov | 7,404 (고유 NCT 6,396) | 71 / 320 |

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

## INCB 물질끼리의 쌍 (같은 방향)
- 쌍 231개, 모두 공통 노드 1개 이상
- 공통 노드 값 17가지(최소 1, 최대 29), 1위 동점 2쌍
- 상위: Diazepam × Flunitrazepam 29 · Diazepam × Midazolam 23 · Diazepam × Triazolam 20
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
| 4.3 Cross-group pairs | 154쌍 중 6쌍, 전부 Fipronil | 2 | fig3 |
| 4.4 Same-group pairs | INCB 물질끼리의 공통 노드 | 1 | fig5 |
| 4.5 Evidence coverage | stressor별 자료량 차이 | 1 | fig4 |
| 5. Bonus analyses | 정신질환 연관, 개인별 차이 | 1.5 | fig6 |
| 6. Attempts and improvements | `attempt_log.md`에서 | 1 | 표 3 |
| 7. Limitations | `caveats.md`에서 | 1 | — |
| 8. Conclusion | 가장 방어 가능한 주장 하나와 다음 검증 한 가지 | 0.5 | — |
| References | R1~R6 | 1 | — |

# 5. 그림

`experiment/results/figures/` 의 PNG를 그대로 넣는다. 새로 그리지 않는다.
캡션은 `figures.md` 의 문장을 쓰고, 그림 하나당 해석은 **한 문장**만 쓴다.
그림에서 읽을 수 있는 값을 본문에 다시 나열하지 않는다.

# 6. 용어 (한 개념에 한 이름)

AOP · AOP network · MIE(molecular initiating event) · KE(key event) · KER(key event relationship) ·
AO(adverse outcome) · node · shared node · interaction · additive · synergistic · antagonistic ·
observed(DB가 기록한 관계) · inferred(분석자가 제안한 연결)

# 7. 판단 규칙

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

`report/build_report.py` 를 작성하고 **실행해서** `report/report.docx` 를 만든다.
스크립트만 쓰고 끝내지 않는다. 실행이 실패하면 오류를 고치고 다시 실행한다.

## 스크립트 작성 방법

- `python-docx` 를 쓴다. 없으면 설치한다 (`pip install python-docx`).
- 본문 문장은 스크립트 안에 둔다. **숫자는 `experiment/results` 의 CSV에서 읽어
  f-string 으로 끼워 넣는다.** 숫자를 문장에 직접 타이핑하지 않는다.
  자료가 바뀌면 보고서도 따라 바뀌어야 한다.
- 그림은 파일을 그대로 삽입한다. 새로 그리지 않는다.

      from docx.shared import Inches
      doc.add_picture(str(FIG / "fig1_db_connection_map.png"), width=Inches(6.0))

  캡션은 그림 바로 아래에 이탤릭 9.5pt로 넣고, 문장은 `figures.md` 의 것을 쓴다.
- 표는 `doc.add_table` 로 만들고 스타일을 지정한다. 표를 그림으로 만들지 않는다.
- 쪽수를 줄이려면 본문 폰트 10.5pt, 여백 1인치, 표 글자 9.5pt를 쓴다.
- 다 만든 뒤 쪽수를 확인한다. 20쪽을 넘으면 9절대로 문장을 줄이고 다시 만든다.

## 답변에 쓸 것

- 저장한 파일 경로와 쪽수
- 점검표: 보고서 필수 6항목이 각각 어느 절에 있는지,
  하지 못한 항목과 그 이유

필수 6항목: ① 사용한 DB에서 추출한 정보 ② 서로 다른 데이터를 연결한 방법
③ 최종 조합과 그렇게 본 이유 ④ DB 밖 문헌 ⑤ 시도·실수·개선 ⑥ 영문 20쪽 이하

# 11. 재현과 개선

- 같은 저장소로 다시 작성해도 **최종 조합(Fipronil × GABA-A 작용 약물(벤조디아제핀 4종, Zolpidem, Pentobarbital)), 방향(길항),
  22종이라는 분석 대상, 154쌍 중 6쌍**이라는 핵심 결론이 유지되어야 한다.
- 문체가 어색하거나 결론이 달라지면 `report/` 의 보고서를 직접 고치지 말고
  이 파일의 규칙을 고쳐 다시 생성한다.
