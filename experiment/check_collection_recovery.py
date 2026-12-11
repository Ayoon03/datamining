"""Offline validation of interrupted append recovery and duplicate protection."""
import csv
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "data"))
import collection_common as common


def main():
    with tempfile.TemporaryDirectory(prefix="collector_check_", dir=ROOT / "experiment") as name:
        root = Path(name)
        common.DATA = root
        common.RAW = root / "raw"
        common.RAW.mkdir()
        (root / "chemicals_master.csv").write_text("inchikey\ntest\n", encoding="utf-8")
        fields = ["value", "source_url", "retrieved"]
        row = {"value": "line 1\nline 2, quoted \"value\"", "source_url": "https://example.invalid/test", "retrieved": "test-date"}
        ctx = common.Context()
        ctx.output("test.csv", fields)
        assert ctx.append("test.csv", "1", row)
        assert not ctx.append("test.csv", "1", row)
        ctx.mark("test", "item", "done", row["source_url"])
        ctx.close()
        committed_size = (root / "test.csv").stat().st_size
        with (root / "test.csv").open("ab") as f:
            f.write(b'"uncommitted partial row')
        ctx = common.Context()
        ctx.output("test.csv", fields)
        assert (root / "test.csv").stat().st_size == committed_size
        assert ctx.skip("test", "item")
        assert not ctx.append("test.csv", "1", row)
        assert ctx.append("test.csv", "2", row)
        ctx.close()
        with (root / "test.csv").open(encoding="utf-8-sig", newline="") as f:
            rows = list(csv.DictReader(f))
        assert len(rows) == 2 and rows[0]["value"] == row["value"]
        print("PASS: per-row append, duplicate skip, quoted/multiline data, partial-write recovery, item resume")


if __name__ == "__main__":
    main()
