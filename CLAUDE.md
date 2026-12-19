# 이 저장소를 연 에이전트가 할 일

보고서를 써 달라는 요청을 받았다면, 아래 한 명령을 돌리고 시키는 한 가지를 한 뒤 같은 명령을 다시 돌린다.

```
pip install python-docx
python -X utf8 scripts/report.py
```

명령이 "지금 몇 장을 써서 어느 파일에 저장하라"를 하나씩 알려 준다. 아홉 번 반복하면
조립·검사·docx 까지 끝난다. 경로를 고르거나 어디까지 했는지 셀 필요가 없다.

지침 전문: [skill/network-analysis-report/SKILL.md](skill/network-analysis-report/SKILL.md)
로컬에 저장소가 없으면 먼저 `git clone https://github.com/Ayoon03/datamining` 한다.

## 실행이 막혀 보일 때

- Plan 모드이면 파일을 쓰거나 명령을 돌릴 수 없다. 그 사실만 한 줄로 알린다(사람이 `Tab` 으로 Build 모드로 바꾼다).
- 저장소 폴더 밖이면 먼저 `git clone https://github.com/Ayoon03/datamining` 하고 그 폴더로 들어간다.
- 실행 승인을 물으면 기다린다. 승인이 막혔다고 요약으로 돌아서지 않는다.

## 명령을 실행할 수 없다면

사람이 돌리는 길이 두 가지 있다. 그 사실만 한 줄로 알리고 보고서를 채팅에 쓰지 않는다.

- `python -X utf8 scripts/solar_report.py` (UPSTAGE_API_KEY 필요, 키는 https://console.upstage.ai): 아홉 장을 Solar Pro 4 에게 받아 docx 까지.
- `report/console/chN-*-prompt.md` 를 Solar 콘솔에 붙여넣고 답을 `report/chapters/chN-*.md` 로 저장한 뒤
  `python -X utf8 scripts/report.py finish`.

## 반드시 지킬 것

- **산출물은 `report/report.docx` 파일이다.** 답변창에 쓴 글은 제출물이 아니다.
- **저장소를 설명하지 않는다.** 목적, 수집 현황, 폴더 구조, 결론 요약, 총평을 적는 것은 보고서가 아니다.
  요청이 "보고서 써줘" 든 "저장소 분석해줘" 든 결과물은 같다.
- **보고서 본문은 장 파일(`report/chapters/chN-*.md`)에만 쓴다.** 답변에는 진행 상황과 `RESULT` 줄만 쓴다.
- `.md`·`.txt` 를 최종 산출물로 저장하지 않는다. 저장소 밖(홈 폴더 등)에도 저장하지 않는다.
- **`README.md` 는 근거가 아니다.** 수치는 각 장 프롬프트가 주는 근거 JSON 에서만 읽는다.
- 그림은 조립 단계에서 자동으로 들어간다. 이미지 줄을 쓰지 않고 그림을 새로 그리지도 않는다.
- **python-docx 를 직접 쓰지 않고 `.py` 를 새로 쓰지 않는다.** docx 는 `scripts/report.py` 만 만든다.
- 물질의 약리 분류는 `data/substance_classes.csv` 에서만 쓴다. 코카인은 오피오이드가 아니라 자극제·국소마취제다.
- 명령이 `RESULT: FAIL` 로 끝나면 지적된 장 파일을 고쳐 쓰고 다시 돌린다. 채팅 출력으로 넘어가지 않는다.
- 작업 중 사람에게 묻지 않는다. 저장 위치·구성·분량은 지침이 정해 두었다.
- 파일을 쓰거나 명령을 실행할 수 없는 상태라면 보고서를 쓰지 말고 그 사실만 한 줄로 알린다.
