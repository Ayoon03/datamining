"""Bounded, scripted endpoint/schema discovery; all network requests occur here."""
import csv
import gzip
import json
import time
from datetime import datetime
from pathlib import Path
import requests

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data/raw/discovery"
OUT.mkdir(parents=True, exist_ok=True)
session = requests.Session()
session.headers["User-Agent"] = "INCB-course-data-collector/1.0 (public-data educational research)"


def fetch(name, url, params=None, whole=False):
    for attempt in range(4):
        try:
            time.sleep(1)
            with session.get(url, params=params, timeout=(20, 90), stream=True) as response:
                response.raise_for_status()
                if whole:
                    path = OUT / name
                    with path.open("wb") as f:
                        for chunk in response.iter_content(1024 * 1024):
                            f.write(chunk)
                    body = path.read_bytes()
                else:
                    body = next(response.iter_content(65536), b"")
                    (OUT / name).write_bytes(body)
                entry = dict(name=name, status=response.status_code, source_url=response.url,
                             retrieved=datetime.now().astimezone().isoformat(),
                             content_type=response.headers.get("Content-Type", ""),
                             content_length=response.headers.get("Content-Length", ""),
                             bytes_saved=len(body), error="")
                break
        except Exception as exc:
            print(name, "attempt", attempt + 1, type(exc).__name__, str(exc)[:150], flush=True)
            if attempt < 3:
                time.sleep(2 ** attempt)
            else:
                entry = dict(name=name, status="failed", source_url=url,
                             retrieved=datetime.now().astimezone().isoformat(),
                             content_type="", content_length="", bytes_saved=0, error=str(exc))
                body = b""
    path = ROOT / "data/source_discovery.csv"
    exists = path.exists()
    with path.open("a", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(entry))
        if not exists:
            writer.writeheader()
        writer.writerow(entry)
        f.flush()
    print(json.dumps(entry, ensure_ascii=False), flush=True)
    return body


def main():
    with (ROOT / "data/chemicals_master.csv").open(encoding="utf-8-sig") as f:
        item = next(csv.DictReader(f))
    base = "https://www.ebi.ac.uk/chembl/api/data/"
    body = fetch("chembl_molecule.json", base + "molecule.json", {
        "molecule_structures__standard_inchi_key": item["inchikey"], "limit": 10}, True)
    if body:
        molecules = json.loads(body)["molecules"]
        if molecules:
            body = fetch("chembl_activity.json", base + "activity.json", {
                "molecule_chembl_id": molecules[0]["molecule_chembl_id"], "limit": 2}, True)
            acts = json.loads(body).get("activities", []) if body else []
            if acts:
                fetch("chembl_target.json", base + "target/" + acts[0]["target_chembl_id"] + ".json", whole=True)
                if acts[0].get("document_chembl_id"):
                    fetch("chembl_document.json", base + "document/" + acts[0]["document_chembl_id"] + ".json", whole=True)
    for name in ("CTD_chemicals.tsv.gz", "CTD_chem_gene_ixns.tsv.gz", "CTD_chemicals_diseases.tsv.gz"):
        fetch(name + ".prefix", "https://ctdbase.org/reports/" + name)
    fetch("aop-wiki-xml.gz", "https://aopwiki.org/downloads/aop-wiki-xml.gz", whole=True)
    fetch("pubchem_assays.json", "https://pubchem.ncbi.nlm.nih.gov/rest/pug/compound/cid/" + item["pubchem_cid"] + "/assaysummary/JSON", whole=True)


if __name__ == "__main__":
    main()
