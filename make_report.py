# -*- coding: utf-8 -*-
"""`python -X utf8 scripts/report.py` 와 같다. 어느 이름으로 불러도 같은 절차가 돈다.

    python -X utf8 make_report.py            지금 할 일 한 가지
    python -X utf8 make_report.py finish     지금 바로 조립 + 검사 + docx
"""
import runpy
import sys
from pathlib import Path

TARGET = Path(__file__).resolve().parent / "scripts" / "report.py"
sys.argv[0] = str(TARGET)
runpy.run_path(str(TARGET), run_name="__main__")
