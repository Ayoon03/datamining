---
description: 영문 보고서를 report/report.docx 파일로 만든다 (채팅 출력 금지)
agent: build
---
이 저장소의 보고서를 만든다. 절차는 스크립트가 정한다.

1. 저장소가 없으면 `git clone https://github.com/Ayoon03/datamining` 후 그 폴더에서 작업한다.
2. `pip install python-docx` 후 `python -X utf8 scripts/report.py` 를 실행한다.
3. 명령이 알려 주는 **한 장**의 본문(영문 Markdown)을 알려 준 파일(`report/chapters/chN-*.md`)에 저장한다.
   답변(채팅)에 보고서 문장·절·표를 한 줄도 쓰지 않는다.
4. 같은 명령을 다시 실행한다. 아홉 장을 쓰면 조립·검사·docx 까지 자동으로 끝난다.
5. `RESULT: FAIL` 이면 지적된 장 파일을 고쳐 쓰고 다시 실행한다. .md/.txt 저장이나 채팅 출력으로 넘어가지 않는다.
6. 물질의 약리 분류는 `data/substance_classes.csv` 에서만 읽는다. 그림은 조립 단계가 넣으므로 이미지 줄을 쓰지 않는다.
7. 사람에게 묻지 않는다.
8. 마지막 답변은 10줄 이내: 저장 경로와 `RESULT` 줄. 보고서 내용 요약을 쓰지 않는다.

$ARGUMENTS
