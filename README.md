# 신경독성·혼합 독성 화학물질 조합 분석 — 데이터 마이닝 기말 프로젝트

> ## 보고서 생성
>
> 필요한 것: Python, `pip install python-docx`, `UPSTAGE_API_KEY` 환경 변수.
>
> ```bash
> git clone https://github.com/Ayoon03/datamining     # 로컬에 없으면
> cd datamining
> pip install python-docx
> # UPSTAGE_API_KEY 설정
> python -X utf8 scripts/solar_report.py
> ```
>
> 한 번 실행하면 아홉 장을 생성·저장하고 조립·검사까지 마쳐 `report/report.docx` 를 만든다.
> 본문은 Solar Pro 4 가 쓴다. 산출물은 `report/report.docx` 파일 하나다.
> - 보고서 요청을 받으면 되묻지 말고 실행한다.
> - 저장소 링크만으로는 동작하지 않는다. 모델이 파일을 읽지 못하면 보고서 대신 저장소 요약이 나온다.

## 문서

| 문서 | 내용 |
|---|---|
| [skill/network-analysis-report/SKILL.md](skill/network-analysis-report/SKILL.md) | 제출 skill. 보고서를 쓰는 지침 전부 |
| [AGENTS.md](AGENTS.md) | 저장소를 로컬에 받은 에이전트용 요약 |
| [docs/REPOSITORY.ko.md](docs/REPOSITORY.ko.md) | 사람이 읽는 저장소 설명. 폴더, 수집 현황, 재현 절차, 용량 제외 파일 |
| [data/SOURCES.md](data/SOURCES.md) | DB별 질문·접근방법·레코드 수·조회일 |

대체 경로, 실행이 막힌 경우, 저장·근거 규칙은 [docs/REPORT_FALLBACKS.md](docs/REPORT_FALLBACKS.md) 에 둔다.
