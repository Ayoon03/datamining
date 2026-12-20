이 문서에는 분석 결과가 없다. 보고서를 쓰는 모델은 이 파일을 읽지 않는다. 수치는 각 장 프롬프트가 주는 근거에서만 읽는다.

# 저장소 설명 — 신경독성·혼합 독성 화학물질 조합 분석
데이터 마이닝 기말 프로젝트다. 공개 데이터베이스를 연결해 신경계 독성과 물질 조합을 분석한다.
분석 결과와 수치는 보고서에서 확인한다.

## 폴더
| 위치 | 내용 |
|---|---|
| `source/` | 원본 자료와 수업 안내 |
| `data/` | DB 추출 CSV와 수집 스크립트 |
| `scripts/` | 수집 및 보고서 절차. `scripts/report.py` 가 보고서 진입점 |
| `experiment/` | 분석·검증 스크립트와 시도 기록 |
| `experiment/results/` | 분석 산출물과 matplotlib 그림 |
| `report/` | 보고서 장 파일과 생성된 docx |
| `skill/network-analysis-report/` | 보고서 작성 지침과 장별 근거 |
## 용량 제외 파일과 재현
용량 때문에 제외: `data/chembl_activities.csv`, `data/ctd_chem_disease.csv`, `data/pubchem_assays.csv`, `data/clinicaltrials.csv`, `data/ctd_chem_gene.csv`, `data/collection_state.sqlite`, `data/raw/`. `.gitignore` 대상이며 `data/collect_all.py` 로 재수집한다. 조회 조건과 URL은 `data/SOURCES.md` 에 있다.
재현: `python -m venv .venv`; `.venv/Scripts/pip install -r requirements.txt`; `.venv/Scripts/python -X utf8 data/collect_all.py`. 완료된 항목은 건너뛰고 수집을 이어 간다.
보고서 생성: `python -X utf8 scripts/report.py`. 결과는 `report/report.docx` 에서 확인한다.
