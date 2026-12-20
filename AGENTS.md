```bash
pip install python-docx
# UPSTAGE_API_KEY 설정
python -X utf8 scripts/solar_report.py
```

한 번 실행하면 아홉 장 생성·저장·조립·검사까지 끝나 `report/report.docx` 가 나온다. 본문은 Solar Pro 4 가 쓴다.
보고서 요청을 받으면 되묻지 말고 위 명령을 실행한다.
산출물은 `report/report.docx` 파일이다.
실행 뒤 답변에 다음 원문 출력을 그대로 옮긴다:
- `solar_report.py` 출력의 마지막 줄(RESULT: PASS 여부)
- `python -X utf8 scripts/report.py status` 출력
대체 경로와 실행이 막힌 경우: [docs/REPORT_FALLBACKS.md](docs/REPORT_FALLBACKS.md)
