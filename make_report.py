"""보고서 생성 진입점. 저장소 루트에서 실행한다.

    python -X utf8 make_report.py

이 스크립트는 보고서를 대신 쓰지 않는다. 지금 무엇이 준비됐고 무엇이 막혔는지 알려 주고,
준비가 되면 report/build_report.py 를 실행해 report/report.docx 를 만든 뒤 점검 결과를 찍는다.

- report/build_report.py 가 없으면: 무엇을 어떻게 써야 하는지 출력하고 종료코드 2 로 멈춘다.
- 있으면: 실행하고, 이어서 저장된 DOCX 를 다시 점검한다. 마지막 줄이 RESULT: PASS 여야 끝이다.
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SKILL = ROOT / "skill" / "network-analysis-report" / "SKILL.md"
KIT = ROOT / "skill" / "network-analysis-report" / "docx_kit.py"
BUILD = ROOT / "report" / "build_report.py"
OUT = ROOT / "report" / "report.docx"
PY = [sys.executable, "-X", "utf8"]

NEXT_STEPS = f"""
다음을 그대로 한다. 사람에게 묻지 않는다.

1. {SKILL.relative_to(ROOT)} 전문을 읽는다. 그 지침만 따른다.
2. 보고서의 영문 문장을 {BUILD.relative_to(ROOT)} 안에 쓴다.
   - 파일 쓰기/편집 도구로 쓴다. 채팅(답변)에 보고서 문장을 쓰지 않는다.
   - 한 번에 전체를 쓰지 말고 절 단위로 나눠 쓴다 (지침 10절의 '나눠 쓰기').
   - 서식·그림·표·검사는 {KIT.relative_to(ROOT)} 가 맡는다. 이 파일은 고치지 않는다.
   - 수치는 experiment/results/ 의 CSV 에서 읽는다. 기억으로 쓰지 않는다.
3. python -X utf8 make_report.py 를 다시 실행한다. RESULT: PASS 가 나올 때까지 고쳐 다시 실행한다.

결과물은 {OUT.relative_to(ROOT)} 파일 하나다. .md 나 .txt 로 대신 저장하지 않는다.
""".rstrip()


def ensure_python_docx() -> bool:
    try:
        import docx  # noqa: F401
        return True
    except ImportError:
        print("[INFO] python-docx 를 설치한다 ...")
        subprocess.call([*PY[:1], "-m", "pip", "install", "-q", "python-docx"])
    try:
        import docx  # noqa: F401, F811
        return True
    except ImportError:
        print("STOP: python-docx 를 쓸 수도 설치할 수도 없다. .md 로 대신 저장하지 않는다.")
        return False


def main() -> int:
    print(f"repo: {ROOT}")
    for need in (SKILL, KIT):
        if not need.exists():
            print(f"STOP: {need.relative_to(ROOT)} 가 없다. 저장소를 다시 받는다 "
                  f"(git clone https://github.com/Ayoon03/datamining).")
            return 2
    if not ensure_python_docx():
        return 2

    if not BUILD.exists():
        print(f"\nSTOP: {BUILD.relative_to(ROOT)} 가 아직 없다. 보고서를 쓰는 일은 이 스크립트가 하지 않는다.")
        print(NEXT_STEPS)
        print("\nRESULT: FAIL — report/build_report.py 를 쓰고 다시 실행한다")
        return 2

    print(f"\n$ python -X utf8 {BUILD.relative_to(ROOT)}")
    rc = subprocess.call([*PY, str(BUILD)], cwd=str(ROOT))
    if rc != 0:
        print(f"\nSTOP: build_report.py 가 실패했다 (종료코드 {rc}). 위 메시지를 읽고 그 줄을 고쳐 다시 실행한다.")
        print("채팅 출력이나 .md 저장으로 넘어가지 않는다.")
        print("\nRESULT: FAIL — build_report.py 를 고쳐 다시 실행한다")
        return 1

    print(f"\n$ python -X utf8 {KIT.relative_to(ROOT)} {OUT.relative_to(ROOT)}")
    rc = subprocess.call([*PY, str(KIT), str(OUT)], cwd=str(ROOT))
    if rc != 0:
        print("\nRESULT: FAIL — 위 FAIL 항목을 고쳐 다시 실행한다")
        return 1
    print(f"\n보고서: {OUT.relative_to(ROOT)}")
    print("RESULT: PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
