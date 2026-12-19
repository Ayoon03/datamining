---
description: 영문 보고서를 report/report.docx 파일로 만든다 (채팅 출력 금지)
agent: build
---
이 저장소의 `network-analysis-report` 스킬로 영문 보고서를 만든다.

1. 저장소가 없으면 `git clone https://github.com/Ayoon03/datamining` 후 그 폴더에서 작업한다. 루트에서 `python -X utf8 make_report.py` 를 실행해 다음 할 일을 확인한다.
2. skill 도구로 `network-analysis-report` 를 불러온다. skill 도구가 없으면 `skill/network-analysis-report/SKILL.md` 전문을 읽는다. 그 지침을 끝까지 따른다.
3. 결과물은 `report/report.docx` 파일 하나다. 보고서 영문 문장은 **파일 쓰기/편집 도구의 내용으로만** 쓴다. 답변(채팅)에 보고서 문장·절·표를 한 줄도 쓰지 않는다.
4. `report/build_report.py` 는 SKILL.md 10절의 "나눠 쓰기" 순서대로 절 단위로 나눠 쓴다. 한 번의 도구 호출에 보고서 전체를 담지 않는다.
5. 저장소 루트에서 `python -X utf8 make_report.py` 를 실행한다(빌드와 점검을 함께 한다). `RESULT: PASS` 가 나올 때까지 `build_report.py` 를 고쳐 다시 실행한다. 에러가 나도 채팅 출력이나 .md/.txt 저장으로 넘어가지 않는다.
6. 물질의 약리 분류는 `data/substance_classes.csv`(`kit.class_of`)에서만 읽는다. 기억으로 분류하지 않는다.
7. 그림은 저장소의 fig1~fig8 을 `kit.figure` 로만 넣는다. 새 그림을 그리지 않는다. 글자는 모두 11pt(도구 기본값)다. 사람에게 묻지 않는다.
8. 마지막 답변은 10줄 이내: 저장 경로, `RESULT` 줄, 하지 못한 항목(있으면). 보고서 내용 요약을 쓰지 않는다.

$ARGUMENTS
