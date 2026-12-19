# 이 저장소에서 보고서를 만들라는 요청을 받았다면

**가장 중요한 규칙: 보고서는 `report/report.docx` 파일로만 낸다. 보고서 문장을 채팅(답변)에 한 줄도 쓰지 않는다.**

**저장소를 요약해 답하는 것은 보고서를 쓴 것이 아니다.** "보고서 써줘", "저장소 분석해줘", "결과 정리해줘" 처럼
요청이 어떻게 표현되든, 이 저장소에서 보고서·분석 결과를 요청받으면 결과물은 `report/report.docx` 파일이다.
README 나 `experiment/results/*.md` 를 읽어 프로젝트 개요·수집 현황·분석 결과·총평을 채팅에 쓰면 실패다.
(한 파일의 내용을 묻는 짧은 질문처럼, 보고서와 무관한 질문에는 평소대로 답한다.)

0. **파일을 쓸 수 없는 모드(Plan 모드 등 편집·명령 실행이 막힌 상태)라면 보고서를 쓰지 않는다.**
   채팅에 보고서를 대신 쓰지 말고, 파일을 쓸 수 있는 모드가 필요하다는 사실만 한 줄로 알리고 끝낸다.

1. **저장소 링크만 받았다면 먼저 받는다**: `git clone https://github.com/Ayoon03/datamining` 후 그 폴더에서 작업한다.
   raw 주소에서 글만 읽어 요약하지 않는다. 지침과 도구는 로컬 파일을 읽어야 돈다.
2. **저장소 루트에서 `python -X utf8 make_report.py` 를 실행한다.** 이 스크립트가 다음에 할 일을 알려 준다.
   그다음 `network-analysis-report` 스킬을 불러오거나 `skill/network-analysis-report/SKILL.md` 전문을 읽고 그 지침만 따른다.
   결과물은 `report/report.docx` 파일 하나다. `report/build_report.py` 를 쓰고 `make_report.py` 를 다시 실행해 만든다.
3. **보고서 본문을 채팅(답변)에 출력하지 않는다.** 영문 문장은 `report/build_report.py` 안에만 쓴다.
   마지막 답변은 10줄 이내로 저장 경로와 `RESULT` 줄만 쓴다. 보고서 내용을 요약하지 않는다.
   `build_report.py` 는 SKILL.md 10절의 "나눠 쓰기" 순서대로 절 단위로 여러 번에 나눠 쓴다.
4. **`.md`·`.txt` 로 보고서를 저장하지 않는다.** 저장소 밖(홈 폴더 등)에도 저장하지 않는다.
5. 스크립트가 에러나 `RESULT: FAIL` 로 끝나면 `build_report.py` 를 고쳐 다시 실행한다.
   에러를 이유로 채팅 출력이나 Markdown 으로 넘어가지 않는다.
6. 작업 중 사람에게 묻지 않는다. 저장 위치·구성은 지침이 정해 두었다.
7. 그림은 `kit.figure(doc, "fig1")` ~ `"fig8"` 로만 넣는다. `add_picture` 를 직접 부르거나
   `docx_kit` 함수를 build_report.py 에 다시 만들지 않는다(가로로 긴 그림이 본문 밖으로 나간다).
   저장은 `kit.save_and_check(doc)`, 마지막에 `python -X utf8 skill/network-analysis-report/docx_kit.py report/report.docx` 로 한 번 더 확인한다.
8. 그림을 새로 그리지 않는다. 그림은 `experiment/results/figures/` 의 fig1~fig8 여덟 장뿐이다.
9. 글자는 본문·표·캡션 모두 11pt 다. 글자 크기를 줄여 쪽수를 맞추지 않는다.
10. 물질의 약리 분류(오피오이드·벤조디아제핀·자극제 등)는 `data/substance_classes.csv` 에서만 읽는다.
    `kit.class_of("COCAINE")` 처럼 쓰고 기억으로 분류하지 않는다. 코카인은 오피오이드가 아니라 자극제·국소마취제다.
