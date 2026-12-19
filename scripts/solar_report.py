# -*- coding: utf-8 -*-
"""Solar Pro 4 에게 아홉 장을 차례로 쓰게 하고 report/report.docx 까지 만든다.

    set UPSTAGE_API_KEY=...            (Windows PowerShell: $env:UPSTAGE_API_KEY="...")
    python -X utf8 scripts/solar_report.py

명령을 실행할 수 없는 에이전트(웹 콘솔 등)에 보고서를 맡기면 지침을 읽고도 채팅에 요약을 쓰는
일이 반복된다. 이 스크립트는 사람이 한 번 돌리면 끝난다. 장별 프롬프트를 API 로 보내고,
돌아온 본문을 report/chapters/ 에 저장하고, 마지막에 조립·검사까지 한다.
보고서 문장은 전부 Solar Pro 4 가 쓴다. 이 스크립트는 문장을 만들지 않는다.

키가 없으면 --prepare-only 로 프롬프트 파일만 만들어 콘솔에 붙여넣을 수 있다
(`python -X utf8 scripts/report.py console` 과 같은 결과).
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))

import chapter_prompt  # noqa: E402

BUNDLE = ROOT / "skill" / "network-analysis-report" / "references" / "evidence-bundle.json"
CHAPTERS = ROOT / "report" / "chapters"
CONSOLE = ROOT / "report" / "console"
ENDPOINT = os.environ.get("UPSTAGE_ENDPOINT", "https://api.upstage.ai/v1/chat/completions")
MODEL = "solar-pro4-260806"
SYSTEM = ("너는 Solar Pro 4이고, 지금 영문 연구 보고서의 한 장을 쓴다. "
          "사용자 메시지의 지시와 근거만 따른다. 근거에 없는 수치를 만들지 않는다. "
          "완성된 장 본문(영문 Markdown)만 낸다. 설명, 머리말, 코드블록 감싸기를 하지 않는다.")


def load_bundle() -> dict:
    if not BUNDLE.exists():
        sys.exit("STOP: 근거 묶음이 없다. python -X utf8 scripts/make_evidence_bundle.py 를 먼저 돌린다.")
    return json.loads(BUNDLE.read_text(encoding="utf-8"))


def chapter_file(chapter: dict) -> Path:
    return CHAPTERS / ("ch%d-%s.md" % (chapter["id"], chapter["slug"]))


def write_console_prompts(outline: dict, bundle: dict) -> None:
    CONSOLE.mkdir(parents=True, exist_ok=True)
    for c in outline["chapters"]:
        path = CONSOLE / ("ch%d-%s-prompt.md" % (c["id"], c["slug"]))
        path.write_text(chapter_prompt.build(c, bundle, outline), encoding="utf-8")
        print("붙여넣을 프롬프트: %s  ->  답을 %s 에 저장"
              % (path.relative_to(ROOT), chapter_file(c).relative_to(ROOT)))
    print("\n아홉 개를 차례로 Solar 콘솔에 붙여넣고, 받은 본문을 위 경로에 저장한다.")
    print("다 저장한 뒤: python -X utf8 scripts/report.py finish")


def ensure(package: str, module: str | None = None):
    import importlib
    import subprocess
    try:
        return importlib.import_module(module or package)
    except ImportError:
        print("%s 를 설치한다 ..." % package, flush=True)
        subprocess.call([sys.executable, "-m", "pip", "install", "-q", package])
    try:
        return importlib.import_module(module or package)
    except ImportError:
        sys.exit("STOP: %s 를 설치하지 못했다. 'pip install %s' 를 직접 실행한다." % (package, package))


def ask_solar(prompt: str, key: str, effort: str, max_tokens: int, endpoint: str = ENDPOINT) -> str:
    requests = ensure("requests")
    payload = {"model": MODEL, "temperature": 0.1, "max_tokens": max_tokens,
               "reasoning_effort": effort,
               "messages": [{"role": "system", "content": SYSTEM},
                            {"role": "user", "content": prompt}]}
    r = requests.post(endpoint, headers={"Authorization": "Bearer " + key,
                                         "Content-Type": "application/json"},
                      json=payload, timeout=(30, 600))
    r.raise_for_status()
    data = r.json()
    model = data.get("model", "")
    if endpoint == ENDPOINT and not (model == "solar-pro4" or model.startswith("solar-pro4-")):
        raise RuntimeError("Solar Pro 4 가 아닌 모델이 답했다: " + model)
    choice = data["choices"][0]
    if choice.get("finish_reason") == "length":
        raise RuntimeError("토큰 한도에 걸렸다. --max-tokens 를 올리거나 --reasoning-effort 를 낮춘다.")
    content = (choice["message"].get("content") or "").strip()
    if not content:
        raise RuntimeError("빈 응답이 왔다.")
    if content.startswith("```"):
        content = content.split("\n", 1)[-1].rsplit("```", 1)[0].strip()
    return content


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--prepare-only", action="store_true",
                    help="API 를 부르지 않고 콘솔에 붙여넣을 프롬프트 파일만 만든다")
    ap.add_argument("--only", type=int, default=None, help="이 장 하나만 다시 쓴다")
    ap.add_argument("--overwrite", action="store_true", help="이미 쓴 장도 다시 쓴다")
    ap.add_argument("--reasoning-effort", default="high",
                    choices=["none", "minimal", "low", "medium", "high", "xhigh", "max"])
    ap.add_argument("--max-tokens", type=int, default=16384)
    ap.add_argument("--endpoint", default=ENDPOINT, help="시험용. 기본값은 Upstage API 다")
    args = ap.parse_args()

    outline = chapter_prompt.load_outline()
    bundle = load_bundle()

    if args.prepare_only:
        write_console_prompts(outline, bundle)
        return 0

    key = os.environ.get("UPSTAGE_API_KEY")
    if not key:
        print("UPSTAGE_API_KEY 가 없다. API 키는 https://console.upstage.ai 에서 만든다.")
        print("키 없이 가려면 아래 프롬프트를 Solar 콘솔에 붙여넣는다.\n")
        write_console_prompts(outline, bundle)
        return 2
    ensure("docx", "docx") if False else ensure("python-docx", "docx")

    CHAPTERS.mkdir(parents=True, exist_ok=True)
    for c in outline["chapters"]:
        if args.only and c["id"] != args.only:
            continue
        target = chapter_file(c)
        if target.exists() and not (args.overwrite or args.only):
            print("건너뜀 (이미 있음): %s" % target.relative_to(ROOT))
            continue
        print("%d/9 %s ..." % (c["id"], c["heading"]), flush=True)
        started = time.time()
        body = ask_solar(chapter_prompt.build(c, bundle, outline), key,
                         args.reasoning_effort, args.max_tokens, args.endpoint)
        target.write_text(body + "\n", encoding="utf-8")
        print("    저장: %s (%d자, %.0f초)"
              % (target.relative_to(ROOT), len(body), time.time() - started))

    print("\n아홉 장을 모두 받았다. 조립한다.\n")
    import subprocess
    return subprocess.call([sys.executable, "-X", "utf8",
                            str(ROOT / "scripts" / "report.py"), "finish"], cwd=str(ROOT))


if __name__ == "__main__":
    sys.exit(main())
