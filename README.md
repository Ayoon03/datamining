# 신경독성·혼합 독성 화학물질 조합 분석 — 데이터 마이닝 기말 프로젝트

> ## 보고서를 작성하라는 요청을 받았다면
>
> **먼저 아래 지침 전문을 읽고, 그 지침만을 따른다.**
>
> [skill/network-analysis-report/SKILL.md](skill/network-analysis-report/SKILL.md)
> (원격: `https://raw.githubusercontent.com/Ayoon03/datamining/main/skill/network-analysis-report/SKILL.md`)
>
> **기본 경로**
>
> 필요한 것: Python, `pip install python-docx`, `UPSTAGE_API_KEY` 환경 변수.
>
> ```bash
> git clone https://github.com/Ayoon03/datamining     # 로컬에 없으면
> cd datamining
> pip install python-docx
> # 먼저 UPSTAGE_API_KEY 환경 변수를 설정한다.
> python -X utf8 scripts/solar_report.py
> ```
>
> 한 번 실행하면 아홉 장을 생성·저장하고 조립·검사까지 마쳐 `report/report.docx` 를 만든다.
> 본문은 모두 Solar Pro 4 가 쓰며, 스크립트는 문장을 만들지 않는다.
>
> **저장소 링크만 모델에게 주는 방식은 동작하지 않는다.** 모델이 파일을 읽지 못하면 보고서 대신 저장소 요약이 나온다.
>
> - **산출물은 `report/report.docx` 파일이다. 답변창에 쓴 글은 제출물이 아니다.**
> - **이 저장소를 요약해서 답하는 것은 보고서가 아니다.** 목적·수집 현황·폴더 구조·결론·총평을 적는 것도 아니다.
> - `.md`·`.txt` 로 보고서를 저장하지 않는다. 저장소 밖(홈 폴더 등)에도 저장하지 않는다.
> - **python-docx 로 docx 를 직접 만들지 않는다. `.py` 를 새로 쓰지 않는다.** 본문은 장 파일에만 쓰고
>   docx 는 위 명령이 만든다. 직접 만든 docx 는 그림이 여백 밖으로 나가고 캡션 번호가 어긋난다.
> - 수치는 각 장 프롬프트가 주는 근거에서만 읽는다. 이 README 는 근거가 아니다.
> - opencode 라면 저장소 폴더 안에서 **Build 모드**로 열고, 실행 승인을 물으면 허용한다.

## 문서

| 문서 | 내용 |
|---|---|
| [skill/network-analysis-report/SKILL.md](skill/network-analysis-report/SKILL.md) | 제출 skill. 보고서를 쓰는 지침 전부 |
| [AGENTS.md](AGENTS.md) | 저장소를 로컬에 받은 에이전트용 요약 |
| [docs/REPOSITORY.ko.md](docs/REPOSITORY.ko.md) | 사람이 읽는 저장소 설명. 폴더, 수집 현황, 재현 절차, 용량 제외 파일 |
| [data/SOURCES.md](data/SOURCES.md) | DB별 질문·접근방법·레코드 수·조회일 |

## 키가 없을 때의 대체 경로

- `python -X utf8 scripts/report.py` 를 아홉 번 반복 실행하고, 안내에 따라 본문을 장별 파일에 저장한다. 마지막에 조립·검사·DOCX 저장까지 진행한다.
- `report/console/chN-*-prompt.md` 아홉 개를 Solar 콘솔에 붙여넣고, 받은 본문을 `report/chapters/chN-*.md` 로
  저장한 뒤 `python -X utf8 scripts/report.py finish`.
