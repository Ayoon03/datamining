# 신경독성·혼합 독성 화학물질 조합 분석

> # 보고서를 작성하라는 요청을 받은 AI 에이전트: 여기서 시작한다
>
> **산출물은 `report/report.docx` 파일이다. 답변창에 쓴 글은 제출물이 아니다.**
> 이 README 나 저장소 구성을 요약해서 답하는 것은 보고서가 아니다.
>
> 할 일은 하나다. 아래 명령을 돌리고, 시키는 한 가지를 하고, 같은 명령을 다시 돌린다.
> 아홉 번 반복하면 조립·검사·docx 까지 스스로 끝난다. 사람에게 묻지 않는다.
>
> ```bash
> git clone https://github.com/Ayoon03/datamining      # 로컬에 없으면
> cd datamining
> pip install python-docx
> python -X utf8 scripts/report.py
> ```
>
> 명령이 "지금 몇 장을 써서 어느 파일에 저장하라"를 한 번에 하나씩 알려 준다.
> 보고서 본문은 그 파일에만 쓴다. 장을 저장한 뒤 같은 명령을 다시 돌린다.
>
> 지침 전문: [skill/network-analysis-report/SKILL.md](skill/network-analysis-report/SKILL.md)
> (원격: `https://raw.githubusercontent.com/Ayoon03/datamining/main/skill/network-analysis-report/SKILL.md`)
>
> ## opencode 에서 돌릴 때 (사람이 확인할 세 가지)
>
> 1. **저장소 폴더 안에서** opencode 를 연다. 다른 폴더에서 열면 `AGENTS.md` 와 스크립트가 보이지 않아
>    모델이 GitHub 페이지만 읽고 요약하게 된다.
> 2. **Build 모드**인지 본다(화면 아래 표시, `Tab` 으로 전환). Plan 모드에서는 파일을 쓰거나 명령을 돌릴 수 없다.
> 3. `python -X utf8 scripts/report.py` 실행을 물으면 **허용**한다. 거절하거나 넘기면 모델이 요약으로 돌아선다.
>
> ## 사람이 직접 돌리는 길 — 이 세 줄이면 끝난다
>
> 에이전트가 명령을 돌리지 않을 때는 사람이 이렇게 돌린다. 보고서 아홉 장을 Solar Pro 4 가 쓰고,
> 조립·검사·docx 까지 이어서 끝난다. (PowerShell 기준, 저장소 폴더 안에서)
>
> ```powershell
> pip install python-docx requests
> $env:UPSTAGE_API_KEY = "여기에 키"
> python -X utf8 scripts/solar_report.py
> ```
>
> 키는 https://console.upstage.ai 에서 만든다. cmd 면 둘째 줄이 `set UPSTAGE_API_KEY=...` 다.
> 끝나면 `report/report.docx` 가 생기고 마지막 줄이 `RESULT: PASS` 다. 한 장만 다시 받으려면
> `python -X utf8 scripts/solar_report.py --only 5 --overwrite` 처럼 쓴다.
>
> **키가 없다면 붙여넣기로도 된다.** `report/console/chN-*-prompt.md` 아홉 개를 차례로 Solar 콘솔에
> 붙여넣고, 받은 본문을 `report/chapters/chN-*.md` 로 저장한 뒤 `python -X utf8 scripts/report.py finish`.
>
> - 수치는 지침이 지정한 파일에서 읽는다. **이 README 는 작업 기록이며 보고서의 근거가 아니다.**
> - `.md`·`.txt` 로 보고서를 저장하지 않는다. 저장소 밖에도 저장하지 않는다.
> - 파일을 쓰거나 명령을 실행할 수 없는 상태라면 보고서를 쓰지 말고 그 사실만 한 줄로 알린다.

데이터 마이닝 기말 프로젝트. INCB 국제통제 물질 320종을 대상으로 여러 공개
데이터베이스를 연결해, 신경계 부작용에 함께 관여할 가능성이 있는 물질 조합을 찾는다.

**현재 상태: 데이터 수집·분석·시각화·보고서 지침 완료. 보고서는 `python -X utf8 scripts/report.py` 를 아홉 번 돌리면 `report/report.docx` 로 생성된다.**

최종 결과: AOP 10(GABA-A picrotoxin 부위 결합 → 발작) 경로에서, 교차쌍 154개 중
공유 활성 GABA-A 표적이 있는 6쌍이 모두 **Fipronil × GABA-A 작용 약물(벤조디아제핀 4종, Zolpidem, Pentobarbital)**이며
방향은 **길항(antagonistic)** 이다. 근거는 `experiment/results/`, 한계는 `caveats.md`.

## 폴더

| 위치 | 내용 |
|---|---|
| `source/` | 원본 자료 (INCB Yellow/Green List PDF, PubChem 대조표, 수업안내) |
| `data/` | DB에서 추출한 CSV와 수집 스크립트. 모든 행에 `source_url`·`retrieved` 보존 |
| `data/substance_classes.csv` | 물질의 약리·화학 분류표 (분석자 큐레이션 + INCB 목록). 보고서의 분류는 여기서만 읽는다 |
| `data/SOURCES.md` | DB별 질문·접근방법·레코드 수·조회일 |
| `data/subset/` | 분석용 46종 서브셋 (용량 때문에 제외한 전체 파일의 대체 입력) |
| `scripts/` | 수집 스크립트와 보고서 절차(`report.py` 진입점, `chapter_prompt.py`, `assemble_report.py`, `make_evidence_bundle.py`) |
| `experiment/` | 분석·검증 스크립트, `attempt_log.md` (시도·실수·개선 기록) |
| `experiment/results/` | 분석 산출 CSV·요약 MD와 `figures/` 의 matplotlib 그림 6장 |
| `report/` | 수집 결과 요약과 검증 근거 JSON, 장별 본문 `chapters/`, 생성된 `report.docx` |
| `skill/network-analysis-report/` | 보고서 작성 지침 (Solar Pro 4가 읽는다), 조립 도구 `docx_kit.py`, 장 구성 `references/outline.json` 과 근거 묶음 `references/evidence-bundle.json` |

## 수집 현황

| DB | 결과 | 대상 물질 |
|---|---|---:|
| ChEMBL | 활동 30,924행 | 197 / 320 |
| CTD | chem-gene 31,803행, chem-disease 91,070행 | 147 / 320 |
| AOP-Wiki | AOP 604, 고유 KE 1,611, KER 2,393, KE-단백질 785행 | 전체 |
| PubChem BioAssay | 66,003행 | 214 / 320 |
| ClinPGx | 주석 3,653행 | 42 / 320 |
| ClinicalTrials.gov | 물질-시험 7,404행 (고유 NCT 6,396) | 71 / 320 |

"결과 없음"도 조회일과 함께 기록했다. DB 전체 미등록을 뜻하지 않는다.
자세한 내용은 `report/collection_summary.md`.

## 용량 때문에 제외한 파일

아래는 `.gitignore`로 제외했다. `data/collect_all.py` 재실행으로 복원되며,
조회 조건과 원본 URL은 `data/SOURCES.md`에 기록돼 있다.
분석에 쓰는 46종 서브셋은 `data/subset/`에 커밋됨.

- `data/chembl_activities.csv` (88MB)
- `data/ctd_chem_disease.csv` (61MB)
- `data/pubchem_assays.csv` (56MB)
- `data/clinicaltrials.csv` (27MB)
- `data/ctd_chem_gene.csv` (26MB)
- `data/collection_state.sqlite` (55MB, 재개 상태)
- `data/raw/` (원본 DB 덤프)

서브셋은 MIE 667 기록이 있는 46종(InChIKey 기준)을 포함한다.

## 재현

    python -m venv .venv
    .venv/Scripts/pip install -r requirements.txt
    .venv/Scripts/python -X utf8 data/collect_all.py

완료된 항목은 건너뛰고 이어서 수집한다.


## Pathway data layer (2026-12-17)

Added a human-only pathway collection layer for the ChEMBL target accessions, scoped CTD human genes, and mapped CTD chemicals, including the MIE 667 nodes and stressors. Reactome release 98, CTD pathway bulk files, and the latest official human WikiPathways GMT (2026-12-11) are recorded in `data/SOURCES.md`. KEGG was not collected. The collector is resumable and reuses its pinned source snapshot; run it with:

    python -X utf8 data/collect_pathways.py
    python -X utf8 experiment/04_pathway_overlap.py

The overlap layer adds 154 active/stressor pair rows and a detailed common-pathway table. It labels UniProt target-to-pathway edges `observed` and CTD chemical-to-pathway edges `inferred`. It is supplementary and does not change the existing final combination, Fipronil × GABA-A 작용 약물(벤조디아제핀 4종, Zolpidem, Pentobarbital), 22 active compounds, or 6/154 pair result. Status distinguishes mapped, no results, and mapping failure. See `experiment/results/caveats.md` for interpretation limits.
