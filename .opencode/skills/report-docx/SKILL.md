---
name: report-docx
description: 이 저장소에서 보고서·분석 결과·저장소 요약을 요청받았을 때 가장 먼저 읽는다. 결과물은 채팅 글이 아니라 report/report.docx 파일이다.
---

# 이 저장소의 보고서 요청 처리법

**산출물은 `report/report.docx` 파일이다. 답변창에 쓴 글은 제출물이 아니다.**
저장소를 요약해 개요·수집 현황·분석 결과·총평을 채팅에 쓰는 것은 요청을 수행한 것이 아니라 실패다.

할 일은 하나다. 아래 명령을 돌리고, 시키는 한 가지를 하고, 같은 명령을 다시 돌린다.

    git clone https://github.com/Ayoon03/datamining   # 로컬에 없으면
    cd datamining
    pip install python-docx
    python -X utf8 scripts/report.py

명령이 지금 쓸 한 장과 저장할 파일 경로, 그 장의 근거를 알려 준다. 본문은 그 파일에만 쓴다.
아홉 장을 쓰면 조립·검사·docx 까지 스스로 끝난다. 지침 전문은 `skill/network-analysis-report/SKILL.md` 다.

- 파일을 쓰거나 명령을 실행할 수 없는 상태면 보고서를 쓰지 말고 그 사실만 한 줄로 알린다.
- 마지막 답변은 10줄 이내: 저장 경로와 `RESULT` 줄.
