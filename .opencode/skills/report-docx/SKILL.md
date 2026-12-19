---
name: report-docx
description: 이 저장소에서 보고서·분석 결과·저장소 요약을 요청받았을 때 가장 먼저 읽는다. 결과물은 채팅 글이 아니라 report/report.docx 파일이다.
---

# 이 저장소의 보고서 요청 처리법

이 파일은 **길잡이**다. 실제 지침은 저장소 루트의 `skill/network-analysis-report/SKILL.md` 에 있다.
(설정에 따라 그 스킬이 목록에 보이지 않을 수 있어서 이 길잡이를 둔다.)

1. **`skill/network-analysis-report/SKILL.md` 전문을 파일 읽기 도구로 읽는다.** 그 지침만 따른다.
   같은 폴더의 `docx_kit.py`, `references.md` 도 그 지침이 가리키는 대로 쓴다.
2. 결과물은 **`report/report.docx` 파일 하나**다. 저장소 루트에서 `python -X utf8 make_report.py` 를
   실행하면 다음에 할 일을 알려 준다. `report/build_report.py` 를 쓰고 다시 실행해서 만든다.
   저장소 링크만 받았다면 먼저 `git clone https://github.com/Ayoon03/datamining` 한다.
3. **저장소를 요약해 채팅에 쓰지 않는다.** 프로젝트 개요·수집 현황·분석 결과·총평을 답변에 적는 것은
   요청을 수행한 것이 아니라 실패다. 보고서 문장은 `report/build_report.py` 안에만 쓴다.
4. 파일을 쓰거나 명령을 실행할 수 없는 상태(Plan 모드 등)면 보고서를 쓰지 말고
   파일을 쓸 수 있는 모드가 필요하다는 사실만 한 줄로 알린다.
5. 마지막 답변은 10줄 이내: 저장 경로와 점검 결과(`RESULT: PASS`).
