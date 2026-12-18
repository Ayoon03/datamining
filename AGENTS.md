# 이 저장소에서 보고서를 만들라는 요청을 받았다면

1. **먼저 `network-analysis-report` 스킬을 불러온다.** skill 도구가 있으면 그것으로 불러오고,
   없으면 `skill/network-analysis-report/SKILL.md` 파일 전문을 직접 읽는다. 그 지침만 따른다.
2. **결과물은 `report/report.docx` 파일 하나다.** `report/build_report.py` 를 작성하고
   저장소 루트에서 `python -X utf8 report/build_report.py` 로 **실행해서** 만든다.
3. **보고서 본문을 채팅(답변)에 출력하지 않는다.** 영문 문장은 `report/build_report.py` 안에만 쓴다.
   답변에는 저장 경로와 스크립트 점검 출력(`RESULT: PASS`)과 점검표만 쓴다.
4. **`.md`·`.txt` 로 보고서를 저장하지 않는다.** 저장소 밖(홈 폴더 등)에도 저장하지 않는다.
5. 스크립트가 에러나 `RESULT: FAIL` 로 끝나면 `build_report.py` 를 고쳐 다시 실행한다.
   에러를 이유로 채팅 출력이나 Markdown 으로 넘어가지 않는다.
6. 작업 중 사람에게 묻지 않는다. 저장 위치·구성은 지침이 정해 두었다.
