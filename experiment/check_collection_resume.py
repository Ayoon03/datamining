"""Re-run the complete collector and verify every committed CSV is unchanged."""
import hashlib
import json
import sqlite3
import subprocess
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def fingerprint():
    with sqlite3.connect(ROOT / "data/collection_state.sqlite") as db:
        names = [r[0] for r in db.execute("SELECT name FROM outputs ORDER BY name")]
    result = {}
    for name in names:
        path = ROOT / "data" / name
        with path.open("rb") as f:
            digest = hashlib.file_digest(f, "sha256").hexdigest()
        result[name] = {"bytes": path.stat().st_size, "sha256": digest}
    return result


def main():
    before = fingerprint()
    subprocess.run([sys.executable, "-u", "-X", "utf8", "data/collect_all.py"], cwd=ROOT, check=True)
    after = fingerprint()
    changed = [name for name in sorted(set(before) | set(after)) if before.get(name) != after.get(name)]
    result = {"checked_at": datetime.now().astimezone().isoformat(),
              "status": "PASS" if not changed else "FAIL", "changed_csv_files": changed,
              "before": before, "after": after}
    (ROOT / "data/collection/collection_resume_validation.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    assert not changed, f"Completed-run resume changed CSVs: {changed}"
    with (ROOT / "experiment/attempt_log.md").open("a", encoding="utf-8") as f:
        f.write(f"| {result['checked_at']} 전체 수집기 재실행 검증 | {len(after)}개 수집 CSV의 SHA-256·바이트 수 불변 | 완료 항목 재실행으로 중복 행이 생기지 않음 | 중단 복구 테스트와 완료 후 재실행 검증을 함께 보관 | 완료 |\n")
    print(f"RESUME PASS: {len(after)} CSV files unchanged", flush=True)


if __name__ == "__main__":
    main()
