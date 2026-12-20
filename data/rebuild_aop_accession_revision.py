"""Archive the first AOP outputs and re-emit them with complete UniProt ID syntax.

Only the five explicitly named generated AOP CSVs and their checkpoint records
are reset. Original sources, HTTP caches, and other DB outputs remain untouched.
This one-time repair is itself resumable and must run after the main collector.
"""
import json
import shutil
import sqlite3
from collection_common import Context, DATA, ROOT, now
import collect_aop

NAMES = ["aops.csv", "aop_events.csv", "aop_kers.csv", "aop_stressors.csv", "aop_event_proteins.csv"]


def main():
    ctx = Context()
    archive = (ROOT / "data/collection/aop_accession_format_revision").resolve()
    assert archive.is_relative_to((ROOT / "report").resolve())
    archive.mkdir(exist_ok=True)
    marker = archive / "revision.json"
    state = json.loads(marker.read_text(encoding="utf-8")) if marker.exists() else {}
    try:
        if not state.get("reset_complete"):
            state.update(started=now(), reason="PR:G5EGD2 is a valid UniProt accession; original parser accepted only O/P/Q-prefixed six-character direct PR accessions.")
            backup = archive / "collection_state_before.sqlite"
            if not backup.exists():
                with sqlite3.connect(backup) as target:
                    ctx.db.backup(target)
            for name in NAMES:
                source = (DATA / name).resolve()
                destination = (archive / name).resolve()
                assert source.parent == DATA.resolve() and destination.parent == archive
                if source.exists() and not destination.exists():
                    expected = ctx.db.execute("SELECT offset FROM outputs WHERE name=?", (name,)).fetchone()[0]
                    assert source.stat().st_size == expected
                    source.replace(destination)
                elif not destination.exists():
                    raise RuntimeError(f"No source or backup for {name}")
            old_report = ROOT / "data/collection/collection_aop.json"
            if old_report.exists() and not (archive / old_report.name).exists():
                shutil.copy2(old_report, archive / old_report.name)
            with ctx.db:
                for name in NAMES:
                    ctx.db.execute("DELETE FROM emitted WHERE name=?", (name,))
                    ctx.db.execute("DELETE FROM outputs WHERE name=?", (name,))
                ctx.db.execute("DELETE FROM tasks WHERE stage='aop'")
            state["reset_complete"] = True
            marker.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")
        result = collect_aop.run(ctx)
        state.update(finished=now(), result=result)
        marker.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")
        with (ROOT / "experiment/attempt_log.md").open("a", encoding="utf-8") as f:
            f.write(f"| {now()} AOP UniProt accession 형식 보완 | G5EGD2 같은 유효한 비 O/P/Q accession을 포함해 AOP 결과 재생성 | PR 직접 식별자에 UniProt의 전체 accession 형식을 적용해야 함 | 이전 CSV·상태 DB는 data/collection/aop_accession_format_revision에 보관; 원본 덤프·캐시 재사용, 행별 append 유지 | 완료 |\n")
    finally:
        ctx.close()


if __name__ == "__main__":
    main()
