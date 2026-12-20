"""Independently count non-comment CTD bulk records without loading them in memory."""
import gzip
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
result = {}
for filename in ("CTD_chemicals.tsv.gz", "CTD_chem_gene_ixns.tsv.gz", "CTD_chemicals_diseases.tsv.gz"):
    path = ROOT / "data/raw" / filename
    with gzip.open(path, "rb") as stream:
        count = sum(1 for line in stream if line.strip() and not line.startswith(b"#"))
    result[filename] = count
    print(filename, count, flush=True)
(ROOT / "data/collection/ctd_bulk_expected_counts.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
