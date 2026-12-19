"""Download a UniProtKB accession-to-NCBI GeneID crosswalk for pair nodes."""
from __future__ import annotations

import csv
import json
import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DETAIL = ROOT / "experiment" / "results" / "pair_shared_nodes_detail.csv"
ENTRIES = ROOT / "data" / "_uniprot_entries.tsv"
OUT = ROOT / "data" / "uniprot_entrez_crosswalk.csv"
ENTRY_URL = "https://rest.uniprot.org/uniprotkb/search"
RUN_URL = "https://rest.uniprot.org/idmapping/run"
STATUS_URL = "https://rest.uniprot.org/idmapping/status/{job}"
RESULT_URL = "https://rest.uniprot.org/idmapping/results/{job}?format=tsv"


def curl(*args: str) -> str:
    proc = subprocess.run(["curl.exe", "--max-time", "30", "-sS", *args],
                          capture_output=True, text=True)
    if proc.returncode:
        raise RuntimeError(proc.stderr.strip() or f"curl exited {proc.returncode}")
    return proc.stdout


def mapping_batch(accessions: list[str], depth: int = 0) -> tuple[list[dict], dict[str, str]]:
    """Run UniProt ID Mapping; split on transient errors to keep requests small."""
    try:
        response = json.loads(curl(
            "-X", "POST", RUN_URL,
            "--data-urlencode", "from=UniProtKB_AC-ID",
            "--data-urlencode", "to=GeneID",
            "--data-urlencode", "ids=" + ",".join(accessions),
        ))
        job = response["jobId"]
        status = {}
        for _ in range(40):
            time.sleep(1)
            status = json.loads(curl(STATUS_URL.format(job=job)))
            if status.get("jobStatus") == "ERROR":
                raise RuntimeError(str(status.get("errors", status)))
            if status.get("jobStatus") == "FINISHED" or "results" in status:
                break
        else:
            raise TimeoutError(f"ID mapping job {job} did not finish")
        result = curl(RESULT_URL.format(job=job))
        rows = list(csv.DictReader(result.splitlines(), delimiter="\t"))
        mapped = [{"uniprot_accession": r["From"], "entrez_gene_id": r["To"], "mapping_job": job}
                  for r in rows if r.get("From") and r.get("To")]
        return mapped, {acc: job for acc in accessions}
    except Exception:
        if len(accessions) == 1 or depth >= 5:
            raise
        middle = len(accessions) // 2
        left, left_jobs = mapping_batch(accessions[:middle], depth + 1)
        right, right_jobs = mapping_batch(accessions[middle:], depth + 1)
        return left + right, left_jobs | right_jobs


def main() -> None:
    accessions: set[str] = set()
    with DETAIL.open(encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            if row["node_id"].startswith("UNIPROT:"):
                accessions.update(x.strip() for x in row["node_id"][8:].split(";") if x.strip())
    accessions = sorted(accessions)
    if len(accessions) != 97:
        raise ValueError(f"Expected 97 unique pair accessions, found {len(accessions)}")
    query = " OR ".join("accession:" + acc for acc in accessions)
    entries = curl("-G", ENTRY_URL, "--data-urlencode", "query=" + query,
                   "--data-urlencode", "fields=accession,gene_primary,organism_id,organism_name,xref_geneid",
                   "--data-urlencode", "format=tsv", "--data-urlencode", "size=500")
    ENTRIES.write_text(entries, encoding="utf-8")
    mapped, jobs = [], {}
    for i in range(0, len(accessions), 10):
        batch = accessions[i:i + 10]
        batch_rows, batch_jobs = mapping_batch(batch)
        mapped.extend(batch_rows)
        jobs.update(batch_jobs)
        print(f"mapped request {i + 1}-{i + len(batch)}: {len(batch_rows)} GeneID links", flush=True)

    entry_by_accession = {}
    with ENTRIES.open(encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f, delimiter="\t"):
            entry_by_accession[row["Entry"]] = row
    ids_by_accession: dict[str, set[str]] = {}
    job_by_accession = {}
    for row in mapped:
        ids_by_accession.setdefault(row["uniprot_accession"], set()).add(row["entrez_gene_id"])
        job_by_accession[row["uniprot_accession"]] = row["mapping_job"]
    retrieved = datetime.now(timezone.utc).isoformat(timespec="seconds")
    fields = ["uniprot_accession", "entrez_gene_id", "symbol", "organism_id", "organism",
              "mapping_status", "mapping_job", "source_url", "retrieved"]
    with OUT.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        for accession in accessions:
            entry = entry_by_accession.get(accession, {})
            gene_ids = sorted(ids_by_accession.get(accession, set()))
            genes = (entry.get("GeneID", "") or "").rstrip(";").split(";") if entry else []
            for gene_id in gene_ids or [""]:
                writer.writerow({
                    "uniprot_accession": accession,
                    "entrez_gene_id": gene_id,
                    "symbol": entry.get("Gene Names (primary)", ""),
                    "organism_id": entry.get("Organism (ID)", ""),
                    "organism": entry.get("Organism", ""),
                    "mapping_status": "mapped" if gene_id else ("unmapped" if not genes else "no_mapping_result"),
                    "mapping_job": job_by_accession.get(accession, jobs.get(accession, "")),
                    "source_url": RESULT_URL.format(job=job_by_accession.get(accession, jobs.get(accession, "")))
                        if job_by_accession.get(accession, jobs.get(accession, "")) else RUN_URL,
                    "retrieved": retrieved,
                })
    print(f"saved {OUT.name}: {len(accessions)} accessions, {len(mapped)} accession-GeneID links")


if __name__ == "__main__":
    main()
