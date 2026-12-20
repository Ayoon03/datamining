# -*- coding: utf-8 -*-
"""docx 가 나올 때까지 에이전트가 되풀이해서 돌리는 하나의 명령.

    python -X utf8 scripts/report.py           지금 할 일 한 가지
    python -X utf8 scripts/report.py finish    지금 바로 조립 + 검사 + docx
    python -X utf8 scripts/report.py status    어느 장까지 썼는지
    python -X utf8 scripts/report.py reset     쓴 장을 지우고 처음부터
    python -X utf8 scripts/report.py console   아홉 장 프롬프트를 파일로 (Solar 콘솔에 붙여넣기용)

왜 이렇게 하는가. 보고서 전체를 한 번에 시키는 방식으로 여러 번 실패했다. 지침을 다 읽고,
큰 CSV 를 뒤지고, 긴 스크립트를 한 번에 쓰고, 명령 세 개를 순서대로 돌리는 일은 한 줄짜리
요청에서 끝까지 가지 못한다. 중간에 막히면 모델이 즉흥적으로 움직여 저장소 요약이 채팅에
나오는 결과가 됐다. 그래서 절차를 이 스크립트 안으로 옮겼다. 에이전트는 이 명령을 돌리고,
한 가지 일을 하고, 같은 명령을 다시 돌린다. 경로를 고르지 않고, 어디까지 했는지 세지 않고,
언제 조립할지 정하지 않고, 큰 JSON 을 열지 않는다. 마지막 장이 들어오면 이 스크립트가
스스로 조립하고 검사해 docx 를 만든다.
"""
from __future__ import annotations

import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

import argparse  # noqa: E402
import json  # noqa: E402
import subprocess  # noqa: E402
from pathlib import Path  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))

import chapter_prompt  # noqa: E402

BUNDLE = ROOT / "skill" / "network-analysis-report" / "references" / "evidence-bundle.json"
CHAPTERS = ROOT / "report" / "chapters"
OUT = ROOT / "report" / "report.docx"
PY = [sys.executable, "-X", "utf8"]
RULE = "=" * 72


def say(*lines):
    for line in lines:
        print(line)


def run(script: str, *args) -> int:
    return subprocess.call([*PY, str(ROOT / "scripts" / script), *[str(a) for a in args]],
                           cwd=str(ROOT))


def check_copy_status() -> bool:
    """Print the repository-copy status before any report action. Return whether to stop."""
    say(RULE)
    if not (ROOT / ".git").exists():
        say("이 폴더는 Git 클론이 아닙니다.",
            "어디서든 `git clone https://github.com/Ayoon03/datamining` 으로 새로 받은 뒤,",
            "그 폴더에서 이 명령을 다시 실행하세요.", RULE)
        return False

    try:
        head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=str(ROOT),
                              capture_output=True, text=True, timeout=10)
    except (OSError, subprocess.TimeoutExpired):
        say("Git 사본 상태를 확인할 수 없어 확인을 건너뛰고 계속합니다.", RULE)
        return True
    if head.returncode != 0:
        say("Git 사본 상태를 확인할 수 없어 확인을 건너뛰고 계속합니다.", RULE)
        return True
    current = head.stdout.strip()

    try:
        fetched = subprocess.run(["git", "fetch", "--quiet", "origin", "main"],
                                 cwd=str(ROOT), capture_output=True, text=True,
                                 timeout=20)
    except (OSError, subprocess.TimeoutExpired):
        say("원격 최신 커밋을 확인할 수 없어 확인을 건너뛰고 계속합니다.", RULE)
        return True
    if fetched.returncode != 0:
        say("원격 최신 커밋을 확인할 수 없어 확인을 건너뛰고 계속합니다.", RULE)
        return True

    try:
        counts = subprocess.run(["git", "rev-list", "--left-right", "--count",
                                 "HEAD...FETCH_HEAD"], cwd=str(ROOT),
                                capture_output=True, text=True, timeout=10)
    except (OSError, subprocess.TimeoutExpired):
        say("원격 최신 커밋을 확인할 수 없어 확인을 건너뛰고 계속합니다.", RULE)
        return True
    if counts.returncode != 0:
        say("원격 최신 커밋을 확인할 수 없어 확인을 건너뛰고 계속합니다.", RULE)
        return True
    ahead, behind = (int(value) for value in counts.stdout.split())
    if behind:
        say("이 사본은 원격 main 보다 %d개 커밋 뒤처져 있습니다." % behind,
            "`git pull` 한 뒤 다시 실행하세요.", RULE)
        return False
    if ahead:
        say("사본은 원격 main 보다 %d개 커밋 앞서 있습니다 (현재 %s)." %
            (ahead, current[:12]), RULE)
        return True

    say("사본 최신: %s" % current[:12], RULE)
    return True


def ensure_python_docx() -> bool:
    try:
        import docx  # noqa: F401
        return True
    except ImportError:
        say("python-docx 를 설치한다 ...")
        subprocess.call([sys.executable, "-m", "pip", "install", "-q", "python-docx"])
    try:
        import docx  # noqa: F401, F811
        return True
    except ImportError:
        say("STOP: python-docx 를 쓸 수도 설치할 수도 없다. .md 로 대신 저장하지 않는다.")
        return False


def load_bundle():
    if not BUNDLE.exists():
        say("근거 묶음이 없어 새로 만든다.")
        if run("make_evidence_bundle.py") != 0 or not BUNDLE.exists():
            say("", "근거 묶음을 만들지 못했다. 저장소 루트에서 돌리고 있는지 확인한다.",
                "지금 위치: %s" % Path.cwd())
            return None
    return json.loads(BUNDLE.read_text(encoding="utf-8"))


def chapter_file(chapter: dict) -> Path:
    return CHAPTERS / ("ch%d-%s.md" % (chapter["id"], chapter["slug"]))


def written(chapter: dict) -> bool:
    import assemble_report
    return assemble_report.written(chapter)


def finish() -> int:
    if not ensure_python_docx():
        return 2
    say("", RULE, "조립하고 검사해서 docx 를 만든다.", RULE)
    rc = run("assemble_report.py")
    say("", RULE)
    if OUT.exists():
        say("보고서: %s" % OUT.relative_to(ROOT))
        if rc == 0:
            say("RESULT: PASS", "", "이 docx 가 제출물이다. 답변에 보고서 본문을 옮겨 적지 않는다.")
        else:
            say("RESULT: FAIL — 위 FAIL 항목을 고친다.",
                "해당 장의 report/chapters/chN-*.md 를 고쳐 쓰고 이 명령을 다시 돌린다.",
                "채팅 출력이나 .md 저장으로 넘어가지 않는다.")
    else:
        say("docx 가 만들어지지 않았다. 위 메시지를 읽고 고친 뒤 다시 돌린다.", "RESULT: FAIL")
    say(RULE)
    return 0 if (OUT.exists() and rc == 0) else 1


def main() -> int:
    if not check_copy_status():
        return 2

    ap = argparse.ArgumentParser()
    ap.add_argument("action", nargs="?", default="next",
                    choices=["next", "finish", "status", "reset", "console"])
    args = ap.parse_args()

    outline = chapter_prompt.load_outline()
    chapters = outline["chapters"]

    if args.action == "reset":
        for p in sorted(CHAPTERS.glob("ch*.md")):
            p.unlink()
            say("지웠다: %s" % p.name)
        say("처음부터 다시 쓴다: python -X utf8 scripts/report.py")
        return 0

    done = [c for c in chapters if written(c)]

    if args.action == "next" and not done and OUT.exists():
        rejected = OUT.with_name("report.rejected.docx")
        if rejected.exists():
            rejected.unlink()
        OUT.rename(rejected)
        say(RULE,
            "report/report.docx 가 있는데 장 파일이 하나도 없다. 조립 경로를 거치지 않고 만든 파일이다.",
            "그런 파일은 그림이 여백 밖으로 나가고 캡션 번호가 전부 Figure 1. 이 되며 글자 크기가 섞인다.",
            "%s 로 옮겼다. 아래 절차로 다시 만든다." % rejected.relative_to(ROOT),
            "python-docx 를 직접 쓰지 않는다. 새 .py 를 쓰지 않는다. 장 파일만 쓴다.",
            RULE, "")

    todo = [c for c in chapters if not written(c)]

    if args.action == "status":
        say("쓴 장 %d / %d" % (len(done), len(chapters)))
        for c in chapters:
            say("  [%s] %d. %s" % ("v" if c in done else " ", c["id"], c["heading"]))
        return 0

    if args.action == "console":
        bundle = load_bundle()
        if bundle is None:
            return 1
        import solar_report
        solar_report.write_console_prompts(outline, bundle)
        return 0

    if args.action == "finish":
        return finish()

    if not todo:
        say("아홉 장을 모두 썼다.")
        return finish()

    bundle = load_bundle()
    if bundle is None:
        return 1

    chapter = todo[0]
    target = chapter_file(chapter)
    CHAPTERS.mkdir(parents=True, exist_ok=True)

    say(RULE,
        "보고서 진행: 아홉 장 가운데 %d장을 썼다. 지금 쓸 것은 아래 한 장이다." % len(done),
        RULE, "",
        "## 할 일", "",
        "아래 지시에 따라 이 장의 본문(영문 Markdown)을 써서 **다음 파일에 저장한다.**", "",
        "    %s" % target.relative_to(ROOT), "",
        "저장한 뒤 `python -X utf8 scripts/report.py` 를 다시 돌린다. 다음 장을 알려 준다.",
        "답변에 본문을 적지 않는다. 본문이 들어가는 곳은 위 파일뿐이다.",
        "사람에게 묻지 않는다.", "",
        RULE, "")
    print(chapter_prompt.build(chapter, bundle, outline))
    say("", RULE,
        "위 본문을 `%s` 에 저장한 뒤 `python -X utf8 scripts/report.py` 를 다시 돌린다."
        % target.relative_to(ROOT),
        "남은 장: %d개" % (len(todo) - 1),
        RULE)
    return 0


if __name__ == "__main__":
    sys.exit(main())
