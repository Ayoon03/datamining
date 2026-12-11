"""Collect only ClinPGx and ClinicalTrials.gov data for the INCB master list."""
from __future__ import annotations

import argparse
import collections
import csv
import datetime as dt
import functools
import hashlib
import io
import json
import os
import re
import sys
import time
import unicodedata
import zipfile
from pathlib import Path
from urllib.parse import urlencode

import requests

ROOT = Path(__file__).resolve().parents[1]
BULK = "https://api.clinpgx.org/v1/download/file/data/"
TRIALS = "https://clinicaltrials.gov/api/v2/studies"
csv.field_size_limit(20_000_000)
KST = dt.timezone(dt.timedelta(hours=9))
VERSION = "incb-clinical-v1"
TRIAL_FILTER_VERSION = "intervention-identity-v2"
AMBIGUOUS_ACRONYMS = {"det", "dma", "doc", "pma", "pmma", "stp", "dom", "tma", "hhc", "mpa", "dob", "mda", "pce", "php", "pcpy", "tcp", "pcp", "spa"}
COMMON = ["record_type", "record_key", "ids_code", "substance_name", "inchikey", "pubchem_cid", "master_mapping_status", "query_status", "source_url", "retrieved"]
PGX_FIELDS = COMMON + ["clinpgx_id", "matched_drug", "match_basis", "annotation_type", "annotation_id", "gene", "variant", "genotype_allele", "drug_response_annotation", "evidence_level", "evidence_level_note", "phenotype_category", "phenotype", "pmid", "significance", "annotation_notes", "query_terms", "record_count", "download_url", "source_release", "source_sha256", "identity_caveat", "error"]
CT_FIELDS = COMMON + ["nct_id", "condition", "outcome", "status", "brief_title", "has_results", "matched_interventions", "matched_terms", "query_terms", "query_url", "api_data_timestamp", "page_number", "page_token", "next_page_token", "page_count", "expected_total", "server_count", "matched_count", "excluded_count", "outcome_scope", "identity_caveat", "error"]
IDENTITY_CAVEAT = "Drug-name/CID association; master identity and stereochemistry not independently reverified. Salts/formulations may be included."


def now():
    return dt.datetime.now(KST).isoformat(timespec="seconds")


def js(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))


def key(*parts):
    return hashlib.sha256(js(parts).encode("utf-8")).hexdigest()


@functools.lru_cache(maxsize=65536)
def norm(value):
    # Keep stereochemical signs and prefixes; only normalize spacing/dash glyphs.
    return re.sub(r"\s+", " ", unicodedata.normalize("NFKC", value).casefold().translate(str.maketrans({"–": "-", "−": "-", "’": "'"}))).strip()


def master_aliases(chemical):
    raw = [chemical["substance_name"]]
    try:
        for source_row in json.loads(chemical.get("note", "{}")).get("source_rows", []):
            raw.append(source_row.get("substance_name", ""))
            query = source_row.get("source_query_key", "")
            if query and not re.fullmatch(r"[\d;-]+", query):
                raw.append(query)
            for other in re.split(r";|,\s+", source_row.get("source_other_names", "")):
                if other and not other.isdigit() and "following" not in other.casefold() and ":" not in other:
                    raw.append(other)
            if source_row.get("source_other_names") == "GHB":
                raw.append(source_row["source_chemical_name"].replace("γ", "gamma"))
    except (ValueError, TypeError):
        pass
    aliases = []
    footnotes = {"LEVOMETHORPHAN2": "LEVOMETHORPHAN", "LEVORPHANOL2": "LEVORPHANOL", "RACEMETHORPHAN4": "RACEMETHORPHAN", "RACEMORPHAN4": "RACEMORPHAN"}
    for value in raw:
        for part in re.split(r";|,\s+", value):
            part = re.sub(r"\s+[67]$", "", footnotes.get(part.strip(), part.strip()))
            part = part.replace(" and its stereochemical variants", "")
            suffix = re.fullmatch(r"(.+?)\s+\(([^()]+)\)", part)
            aliases.extend([suffix[1], *re.split(r",\s*", suffix[2])] if suffix else [part])
    return sorted({a.strip() for a in aliases if a.strip()}, key=lambda a: (norm(a), a))


def split_drugs(value):
    # Drug columns use ';' in summary tables, CSV quoting/comma in variant tables.
    if ";" in value:
        return [x.strip().strip('"') for x in value.split(";") if x.strip()]
    # Unquoted locant commas such as 3,4-MDMA and N,N-dimethyl... are part
    # of a chemical name, unlike comma+space separators between drug names.
    if not value.lstrip().startswith('"'):
        return [x.strip() for x in re.split(r",\s+", value) if x.strip()]
    return [x.strip().strip('"') for x in next(csv.reader([value], skipinitialspace=True)) if x.strip()]


class Journal:
    """An append-only CSV acts as both output and restart journal."""
    def __init__(self, path, fields):
        self.path, self.fields = path, fields
        self.seen = set()
        self.completed = set()
        self.rows = []
        if path.exists() and path.stat().st_size:
            with path.open(encoding="utf-8-sig", newline="") as f:
                reader = csv.DictReader(f)
                if reader.fieldnames != fields:
                    raise RuntimeError(f"Refusing to alter incompatible CSV schema: {path}")
                for row in reader:
                    if None in row or any(v is None for v in row.values()):
                        raise RuntimeError(f"Incomplete CSV row in {path}; manual recovery required")
                    self.rows.append(row)
                    self.seen.add(row["record_key"])
                    if row["record_type"] in {"query_complete", "no_annotation", "no_results"} and row["query_status"] == "complete":
                        self.completed.add(row["inchikey"])
        new_file = not path.exists() or path.stat().st_size == 0
        self.file = path.open("a", encoding="utf-8", newline="")
        self.writer = csv.DictWriter(self.file, fieldnames=fields, extrasaction="raise")
        if new_file:
            self.writer.writeheader()
            self.file.flush()

    def append(self, row):
        if row["record_key"] in self.seen:
            return False
        if not row.get("source_url") or not row.get("retrieved"):
            raise ValueError("Every row must include source_url and retrieved")
        self.writer.writerow(row)
        self.file.flush()  # Each record becomes visible immediately, even mid-page.
        self.seen.add(row["record_key"])
        self.rows.append({k: str(row.get(k, "")) for k in self.fields})
        if row["record_type"] in {"query_complete", "no_annotation", "no_results"} and row["query_status"] == "complete":
            os.fsync(self.file.fileno())
            self.completed.add(row["inchikey"])
        return True

    def close(self):
        self.file.close()


def base_row(chemical, kind, source, identity=""):
    return {"record_type": kind, "ids_code": chemical["ids_code"], "substance_name": chemical["substance_name"], "inchikey": chemical["inchikey"], "pubchem_cid": chemical["pubchem_cid"], "master_mapping_status": chemical["mapping_status"], "query_status": "ok", "source_url": source, "retrieved": now(), "identity_caveat": identity or IDENTITY_CAVEAT}


def record_error(journal, chemical, url, message):
    stamp = time.time_ns()
    row = base_row(chemical, "error", url)
    row.update(record_key=key(chemical["inchikey"], "error", stamp), query_status="failed", error=message)
    journal.append(row)
    print(js({"error": chemical["substance_name"], "detail": message[:300]}), flush=True)


class Client:
    def __init__(self):
        self.session = requests.Session()
        self.session.headers["User-Agent"] = "INCB-academic-data-collection/1.0 (Python requests; rate limited)"
        self.last_request = 0.0
        self.calls = 0

    def get(self, url, params=None, on_error=None):
        prepared = requests.Request("GET", url, params=params).prepare().url
        for attempt in range(1, 4):
            time.sleep(max(0, 0.65 - (time.monotonic() - self.last_request)))
            self.last_request = time.monotonic()
            self.calls += 1
            try:
                response = self.session.get(url, params=params, timeout=(15, 90))
                response.raise_for_status()
                return response
            except requests.RequestException as exc:
                message = f"HTTP attempt {attempt}/3: {type(exc).__name__}: {exc}"
                if on_error:
                    on_error(prepared, message)
                code = exc.response.status_code if exc.response is not None else None
                if attempt == 3 or (code and 400 <= code < 500 and code not in {408, 429}):
                    raise
                retry_after = exc.response.headers.get("Retry-After", "") if exc.response is not None else ""
                delay = min(60, float(retry_after)) if retry_after.isdigit() else 2 ** attempt
                time.sleep(delay)


def download_archive(client, name, on_error=None):
    url = BULK + name + ".zip"
    response = client.get(url, on_error=on_error)
    archive = zipfile.ZipFile(io.BytesIO(response.content))
    created = [p for p in archive.namelist() if re.fullmatch(r"CREATED_\d{4}-\d{2}-\d{2}\.txt", p)]
    if len(created) != 1:
        raise ValueError(f"Missing/unexpected release marker in {name}")
    meta = {"download_url": url, "source_release": created[0][8:-4], "source_sha256": hashlib.sha256(response.content).hexdigest()}
    tables = {}
    for member in archive.namelist():
        if member.endswith(".tsv") and member not in {"summary_ann_history.tsv", "study_parameters.tsv"}:
            tables[member] = list(csv.DictReader(io.StringIO(archive.read(member).decode("utf-8-sig")), delimiter="\t"))
    print(js({"download": name, "release": meta["source_release"], "counts": {n: len(v) for n, v in tables.items()}}), flush=True)
    return tables, meta


def chemical_mapping(masters, chemicals):
    by_name, by_cid = collections.defaultdict(list), collections.defaultdict(list)
    for drug in chemicals:
        by_name[norm(drug["Name"])].append(drug)
        for cid in re.findall(r"\b\d+\b", drug.get("PubChem Compound Identifiers", "")):
            by_cid[cid].append(drug)
    result = {}
    for chemical in masters:
        aliases = master_aliases(chemical)
        matches = {}
        for alias in aliases:
            for drug in by_name[norm(alias)]:
                matches[drug["PharmGKB Accession Id"]] = (drug, "exact_primary_name")
        for drug in by_cid[chemical["pubchem_cid"]]:
            matches[drug["PharmGKB Accession Id"]] = (drug, "exact_pubchem_cid")
        # Bulk generic/trade synonym fields contain identity conflicts (e.g. heroin
        # aliases under morphine); deliberately use only primary names + exact CID.
        aliases = sorted(set(aliases + [d["Name"] for d, _ in matches.values()]), key=lambda a: (norm(a), a))
        result[chemical["inchikey"]] = {"aliases": aliases, "matches": list(matches.values())}
    return result


def collect_pgx(masters, journal, client, mapping, bundles, recheck=False):
    summary, summary_meta = bundles["summaryAnnotations"]
    variant, variant_meta = bundles["variantAnnotations"]
    annotations = collections.defaultdict(list)
    alleles = collections.defaultdict(list)
    pmids = collections.defaultdict(set)
    for item in summary["summary_ann_alleles.tsv"]:
        alleles[item["Summary Annotation ID"]].append(item)
    for item in summary["summary_ann_evidence.tsv"]:
        if item["PMID"]:
            pmids[item["Summary Annotation ID"]].add(item["PMID"])
    for item in summary["summary_annotations.tsv"]:
        for drug in split_drugs(item["Drug(s)"]):
            annotations[norm(drug)].append(("summary", item, summary_meta))
    for table in ("var_drug_ann.tsv", "var_pheno_ann.tsv", "var_fa_ann.tsv"):
        for item in variant[table]:
            for drug in split_drugs(item["Drug(s)"]):
                annotations[norm(drug)].append((table[:-4], item, variant_meta))
    for i, chemical in enumerate(masters, 1):
        cid = chemical["inchikey"]
        if cid in journal.completed and not recheck:
            continue
        mapped = mapping[cid]
        try:
            found = {}
            for alias in mapped["aliases"]:
                for kind, item, meta in annotations[norm(alias)]:
                    aid = item.get("Summary Annotation ID") or item["Variant Annotation ID"]
                    found[(kind, aid)] = (alias, item, meta)
            record_keys = set()
            for (kind, aid), (alias, item, meta) in sorted(found.items()):
                is_summary = kind == "summary"
                texts = alleles[aid] if is_summary else [{"Genotype/Allele": item.get("Alleles", ""), "Annotation Text": item["Sentence"]}]
                if not texts:
                    raise ValueError(f"Summary {aid} has no allele-level annotation text")
                for allele in texts:
                    url = item["URL"] if is_summary else "https://www.clinpgx.org/variantAnnotation/" + aid
                    row = base_row(chemical, "annotation", url)
                    row.update(meta)
                    row.update(record_key=key(VERSION, cid, kind, aid, allele["Genotype/Allele"], allele["Annotation Text"]), clinpgx_id=";".join(d["PharmGKB Accession Id"] for d, _ in mapped["matches"]), matched_drug=alias, match_basis=";".join(sorted({basis for _, basis in mapped["matches"]})) or "exact_master_name_in_annotation", annotation_type=kind, annotation_id=aid, gene=item["Gene"], variant=item["Variant/Haplotypes"], genotype_allele=allele["Genotype/Allele"], drug_response_annotation=allele["Annotation Text"], evidence_level=item.get("Level of Evidence", ""), evidence_level_note="ClinPGx summary annotation level" if is_summary else "Not assigned to individual publication-level variant annotations", phenotype_category=item.get("Phenotype Category", ""), phenotype=item.get("Phenotype(s)", item.get("Phenotype", "")), pmid=";".join(sorted(pmids[aid])) if is_summary else item.get("PMID", ""), significance=item.get("Significance", ""), annotation_notes=item.get("Notes", ""), query_terms=js(mapped["aliases"]))
                    journal.append(row)
                    record_keys.add(row["record_key"])
            count = len(record_keys)
            previous = [r for r in journal.rows if r["inchikey"] == cid and r["query_status"] == "complete"]
            if previous and previous[-1]["record_count"] == str(count) and {norm(a) for a in json.loads(previous[-1]["query_terms"])} == {norm(a) for a in mapped["aliases"]}:
                continue
            row = base_row(chemical, "query_complete" if count else "no_annotation", summary_meta["download_url"])
            row.update(record_key=key(VERSION, cid, "complete", count, sorted({norm(a) for a in mapped["aliases"]})), query_status="complete", query_terms=js(mapped["aliases"]), record_count=count, clinpgx_id=";".join(d["PharmGKB Accession Id"] for d, _ in mapped["matches"]), match_basis=";".join(sorted({b for _, b in mapped["matches"]})), drug_response_annotation="" if count else "없음", annotation_notes="No matching summary/variant annotation in the named bulk snapshots and exact-name/CID mapping; not proof of no PGx evidence anywhere." if not count else "One summary row per genotype/allele; individual publication annotations also included. If rechecked, the last complete row supersedes earlier completion counts.", download_url=js({n: m["download_url"] for n, (_, m) in bundles.items()}), source_release=js({n: m["source_release"] for n, (_, m) in bundles.items()}), source_sha256=js({n: m["source_sha256"] for n, (_, m) in bundles.items()}))
            journal.append(row)
            print(js({"clinpgx": f"{i}/{len(masters)}", "chemical": chemical["substance_name"], "annotations": count}), flush=True)
        except Exception as exc:
            record_error(journal, chemical, summary_meta["download_url"], f"{type(exc).__name__}: {exc}")


@functools.lru_cache(maxsize=4096)
def phrase_pattern(alias):
    return re.compile(r"(?<![\w-])" + re.escape(norm(alias)) + r"(?![\w-])")


def phrase_match(alias, text):
    a, t = norm(alias), norm(text)
    for match in phrase_pattern(a).finditer(t):
        # A space after a chemical prefix does not make the derivative its parent.
        if not re.search(r"[a-z0-9]-\s+$", t[:match.start()]):
            return True
    return False


@functools.lru_cache(maxsize=2048)
def more_specific_names(alias, names):
    return tuple(other for other in names if norm(alias) != other and phrase_match(alias, other))


def match_interventions(study, aliases, all_names):
    matched = []
    terms = set()
    own = {norm(a) for a in aliases}
    names = frozenset(all_names)
    interventions = study.get("protocolSection", {}).get("armsInterventionsModule", {}).get("interventions", [])
    for intervention in interventions:
        if intervention.get("type") not in {"DRUG", "BIOLOGICAL", "COMBINATION_PRODUCT", "DIETARY_SUPPLEMENT", "DIAGNOSTIC_TEST"}:
            continue
        labels = [intervention.get("name", ""), *intervention.get("otherNames", [])]
        found = set()
        for label in labels:
            for alias in aliases:
                if norm(alias) in AMBIGUOUS_ACRONYMS:
                    # E.g. PMMA bone cement, DET embryo transfer, DOC docetaxel.
                    # A short ambiguous abbreviation alone is not drug identity.
                    continue
                if norm(alias) == "dmt" and not re.fullmatch(r"(?:(?:intravenous infusion of|inhaled|intravenous|oral|low dose|moderate dose) )?dmt(?: fumarate| infusion| \d+(?:\.\d+)? ?mg(?:/kg)?)?", norm(label)):
                    continue
                if phrase_match(alias, label):
                    # Do not match a parent name inside a more specific INCB drug.
                    shadowed = any(other not in own and phrase_match(other, label) for other in more_specific_names(norm(alias), names))
                    if not shadowed:
                        found.add(alias)
        if found:
            matched.append({"type": intervention.get("type", ""), "name": intervention.get("name", ""), "other_names": intervention.get("otherNames", [])})
            terms.update(found)
    return matched, sorted(terms, key=norm)


def trial_payload(study):
    protocol = study["protocolSection"]
    outcomes = protocol.get("outcomesModule", {})
    return {"nct_id": protocol["identificationModule"]["nctId"], "condition": js(protocol.get("conditionsModule", {}).get("conditions", [])), "outcome": js({"primary": outcomes.get("primaryOutcomes", []), "secondary": outcomes.get("secondaryOutcomes", []), "other": outcomes.get("otherOutcomes", [])}), "status": protocol.get("statusModule", {}).get("overallStatus", ""), "brief_title": protocol["identificationModule"].get("briefTitle", ""), "has_results": str(study.get("hasResults", False)).lower(), "outcome_scope": "Registered outcome measures (primary/secondary/other), not measured results or efficacy conclusions"}


def collect_trials(masters, journal, client, mapping):
    version = {}
    try:
        version = client.get("https://clinicaltrials.gov/api/v2/version").json()
    except Exception as exc:
        record_error(journal, masters[0], "https://clinicaltrials.gov/api/v2/version", str(exc))
    all_names = {norm(a) for v in mapping.values() for a in v["aliases"]}
    fields = "NCTId,BriefTitle,OverallStatus,ConditionsModule,OutcomesModule,ArmsInterventionsModule,HasResults"
    for i, chemical in enumerate(masters, 1):
        cid = chemical["inchikey"]
        if cid in journal.completed:
            continue
        aliases = mapping[cid]["aliases"]
        query_aliases = [a for a in aliases if norm(a) not in AMBIGUOUS_ACRONYMS]
        expression = " OR ".join('"' + a.replace('"', " ") + '"' for a in query_aliases)
        if not expression:
            record_error(journal, chemical, TRIALS, "No unambiguous query term; cannot establish drug identity from acronym alone")
            continue
        params = {"query.intr": expression, "pageSize": 1000, "countTotal": "true", "format": "json", "fields": fields, "sort": "LastUpdatePostDate:desc"}
        query_url = TRIALS + "?" + urlencode(params)
        page_token, page_number, expected = "", 0, None
        server_ids, matched_ids, tokens = set(), set(), set()
        try:
            while True:
                page_params = dict(params)
                if page_token:
                    page_params["pageToken"] = page_token
                response = client.get(TRIALS, params=page_params, on_error=lambda u, e: record_error(journal, chemical, u, e))
                data = response.json()
                if "studies" not in data or not isinstance(data["studies"], list):
                    raise ValueError("Missing studies array; refusing to record no_results")
                # v2 supplies totalCount on page 1; later pages may omit it.
                total = data.get("totalCount", expected)
                if not isinstance(total, int):
                    raise ValueError("Missing totalCount; cannot reconcile complete pagination")
                if expected is None:
                    expected = total
                if expected != total:
                    raise ValueError(f"Result set changed during pagination: {expected} -> {total}")
                page_number += 1
                for study in data["studies"]:
                    nct = study["protocolSection"]["identificationModule"]["nctId"]
                    if not re.fullmatch(r"NCT\d{8}", nct):
                        raise ValueError(f"Invalid trial identifier: {nct}")
                    if nct in server_ids:
                        raise ValueError(f"Duplicate NCT across pages: {nct}; retry entire chemical on next run")
                    server_ids.add(nct)
                    interventions, terms = match_interventions(study, aliases, all_names)
                    if not interventions:
                        continue
                    matched_ids.add(nct)
                    row = base_row(chemical, "trial", "https://clinicaltrials.gov/study/" + nct)
                    row.update(trial_payload(study))
                    row.update(record_key=key(VERSION, cid, nct), matched_interventions=js(interventions), matched_terms=js(terms), query_terms=js(aliases), query_url=query_url, api_data_timestamp=version.get("dataTimestamp", ""), page_number=page_number)
                    journal.append(row)
                next_token = data.get("nextPageToken", "")
                page = base_row(chemical, "page_checkpoint", response.url)
                page.update(record_key=key(VERSION, TRIAL_FILTER_VERSION, cid, "page", query_url, page_token, version.get("dataTimestamp", ""), expected), query_terms=js(aliases), query_url=query_url, api_data_timestamp=version.get("dataTimestamp", ""), page_number=page_number, page_token=page_token, next_page_token=next_token, page_count=len(data["studies"]), expected_total=expected, server_count=len(server_ids), matched_count=len(matched_ids), excluded_count=len(server_ids) - len(matched_ids))
                journal.append(page)
                if not next_token:
                    break
                if next_token in tokens or not data["studies"]:
                    raise ValueError("Repeated cursor/empty page with continuation token")
                tokens.add(next_token)
                page_token = next_token
            if len(server_ids) != expected:
                raise ValueError(f"Count mismatch: totalCount={expected}, unique fetched={len(server_ids)}")
            row = base_row(chemical, "query_complete" if matched_ids else "no_results", query_url)
            row.update(record_key=key(VERSION, TRIAL_FILTER_VERSION, cid, "complete", query_url), query_status="complete", query_terms=js(aliases), query_url=query_url, api_data_timestamp=version.get("dataTimestamp", ""), page_number=page_number, expected_total=expected, server_count=len(server_ids), matched_count=len(matched_ids), excluded_count=len(server_ids) - len(matched_ids), outcome_scope="Registered outcome measures; empty matches mean none under the recorded search and intervention-name filter.")
            if not matched_ids:
                row["outcome"] = "없음"
            journal.append(row)
            print(js({"clinicaltrials": f"{i}/{len(masters)}", "chemical": chemical["substance_name"], "api_total": expected, "matched": len(matched_ids), "pages": page_number}), flush=True)
        except Exception as exc:
            record_error(journal, chemical, query_url, f"{type(exc).__name__}: {exc}")


def read_master():
    with (ROOT / "data/chemicals_master.csv").open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    if len(rows) != 320 or len({x["inchikey"] for x in rows}) != 320:
        raise ValueError("Expected the supplied master to contain 320 unique InChIKeys")
    return rows


def audit_trial_identity(masters):
    """Repair classifications in our own trial CSV after stricter identity audit.

    Keep every original observation as an excluded/superseded journal row;
    never delete evidence or touch any other data file. Re-query changed terms.
    Run only while the collector is stopped. New collection remains append-only.
    """
    import tempfile
    path = ROOT / "data/clinicaltrials.csv"
    with path.open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    bundle, _ = download_archive(Client(), "chemicals")
    mapping = chemical_mapping(masters, bundle["chemicals.tsv"])
    all_names = {norm(a) for v in mapping.values() for a in v["aliases"]}
    changed = set()
    excluded = collections.Counter()
    for row in rows:
        aliases = mapping[row["inchikey"]]["aliases"]
        if row["query_status"] == "complete" and row["record_type"] in {"query_complete", "no_results"}:
            old = {norm(x) for x in json.loads(row["query_terms"])}
            if old != {norm(a) for a in aliases}:
                changed.add(row["inchikey"])
        if row["record_type"] != "trial":
            continue
        original = json.loads(row["matched_interventions"])
        interventions = [{"name": x["name"], "type": x["type"], "otherNames": x["other_names"]} for x in original]
        study = {"protocolSection": {"armsInterventionsModule": {"interventions": interventions}}}
        matches, terms = match_interventions(study, aliases, all_names)
        if not matches:
            row["record_type"] = "excluded_trial"
            row["query_status"] = "excluded"
            row["record_key"] = key(row["record_key"], "excluded", TRIAL_FILTER_VERSION)
            row["error"] = "Identity audit: unsupported intervention type, ambiguous acronym without full chemical name, or substituted derivative; excluded from trial dataset."
            changed.add(row["inchikey"])
            excluded[row["substance_name"]] += 1
    for row in rows:
        if row["inchikey"] in changed and row["record_type"] in {"query_complete", "no_results", "page_checkpoint"}:
            row["record_type"] = "superseded_" + row["record_type"]
            row["query_status"] = "superseded"
    if changed:
        # Atomic replacement of only our own CSV after fully preparing its repair.
        fd, temporary = tempfile.mkstemp(prefix="incb-clinical-audit-", suffix=".csv", dir=ROOT / "scripts")
        try:
            with os.fdopen(fd, "w", encoding="utf-8", newline="") as f:
                writer = csv.DictWriter(f, fieldnames=CT_FIELDS)
                writer.writeheader()
                writer.writerows(rows)
                f.flush()
                os.fsync(f.fileno())
            os.replace(temporary, path)
        finally:
            if os.path.exists(temporary):
                os.unlink(temporary)
    print(js({"identity_audit_excluded": dict(excluded), "chemicals_to_requery": len(changed)}), flush=True)


def validate(masters, require_complete=True):
    summary = {}
    master_ids = {x["inchikey"] for x in masters}
    for name, record_type in [("clinpgx", "annotation"), ("clinicaltrials", "trial")]:
        with (ROOT / f"data/{name}.csv").open(encoding="utf-8-sig", newline="") as f:
            rows = list(csv.DictReader(f))
        assert all(None not in r and all(v is not None for v in r.values()) for r in rows), "Malformed CSV"
        assert all(r["source_url"].startswith("https://") and dt.datetime.fromisoformat(r["retrieved"]).tzinfo is not None for r in rows)
        assert all(r["inchikey"] in master_ids for r in rows)
        assert len(rows) == len({r["record_key"] for r in rows}), "Duplicate journal keys"
        records = [r for r in rows if r["record_type"] == record_type]
        completions = {r["inchikey"]: r for r in rows if r["query_status"] == "complete" and r["record_type"] in {"query_complete", "no_results", "no_annotation"}}
        if require_complete:
            assert set(completions) == master_ids, f"{name}: {len(completions)}/320 completed"
        counts = collections.Counter(r["inchikey"] for r in records)
        for cid, complete in completions.items():
            expected = complete["record_count"] if name == "clinpgx" else complete["matched_count"]
            assert counts[cid] == int(expected), f"{name}: stored/complete count mismatch {cid}"
            if name == "clinicaltrials":
                assert complete["expected_total"] == complete["server_count"]
                assert int(complete["server_count"]) == int(complete["matched_count"]) + int(complete["excluded_count"])
        if name == "clinpgx":
            assert all(r["annotation_id"] and r["drug_response_annotation"] for r in records)
            assert all(r["evidence_level"] for r in records if r["annotation_type"] == "summary")
            assert all(r["drug_response_annotation"] == "없음" for r in rows if r["record_type"] == "no_annotation")
        else:
            assert len(records) == len({(r["inchikey"], r["nct_id"]) for r in records})
            all_names = {norm(a) for complete in completions.values() for a in json.loads(complete["query_terms"])}
            pages = collections.defaultdict(list)
            for page in rows:
                if page["record_type"] == "page_checkpoint":
                    pages[page["inchikey"]].append(page)
            for cid, complete in completions.items():
                current_pages = pages[cid]
                assert len(current_pages) == int(complete["page_number"]), "Unexpected page checkpoint count"
                assert sum(int(p["page_count"]) for p in current_pages) == int(complete["server_count"]), "Page counts do not reconcile"
                assert not current_pages[-1]["next_page_token"], "Unfinished cursor"
            for row in records:
                assert re.fullmatch(r"NCT\d{8}", row["nct_id"]) and row["status"]
                assert isinstance(json.loads(row["condition"]), list)
                assert set(json.loads(row["outcome"])) == {"primary", "secondary", "other"}
                assert json.loads(row["matched_interventions"])
                saved = json.loads(row["matched_interventions"])
                reconstructed = {"protocolSection": {"armsInterventionsModule": {"interventions": [{"name": x["name"], "type": x["type"], "otherNames": x["other_names"]} for x in saved]}}}
                assert match_interventions(reconstructed, json.loads(completions[row["inchikey"]]["query_terms"]), all_names)[0], f"Rejected trial identity remains: {row['substance_name']} {row['nct_id']}"
        summary[name] = {"total_rows": len(rows), "records": len(records), "completed_chemicals": len(completions), "chemicals_with_records": len(counts), "chemicals_without_records": sum(r["record_type"] in {"no_results", "no_annotation"} for r in completions.values()), "error_rows": sum(r["record_type"] == "error" for r in rows), "record_types": dict(collections.Counter(r["record_type"] for r in rows)), "first_retrieved": min((r["retrieved"] for r in rows), default=""), "last_retrieved": max((r["retrieved"] for r in rows), default="")}
        if name == "clinpgx":
            summary[name]["annotation_types"] = dict(collections.Counter(r["annotation_type"] for r in records))
        else:
            summary[name]["server_records"] = sum(int(r["server_count"]) for r in completions.values())
            summary[name]["filtered_records"] = sum(int(r["excluded_count"]) for r in completions.values())
            summary[name]["unique_nct_ids"] = len({r["nct_id"] for r in records})
    return summary


def finalize(summary):
    """Called explicitly only after collection, validation and restart checks."""
    marker = "<!-- incb-clinical-sources-v1-final -->"
    stamp = now()
    p, t = summary["clinpgx"], summary["clinicaltrials"]
    source_block = f"""\n\n{marker}
### ClinPGx · ClinicalTrials.gov 수집 ({stamp})

| DB | 질문 / 방법 | 레코드수 | 접근일 | 파일 |
| --- | --- | ---: | --- | --- |
| [ClinPGx](https://www.clinpgx.org/downloads) | chemicals의 정확한 CID/대표명 및 master 명칭으로 현행 summaryAnnotations·variantAnnotations 전체 배포본 대조 | 주석 {p['records']}행 / 주석 있는 물질 {p['chemicals_with_records']} / 없음 {p['chemicals_without_records']} / 완료 {p['completed_chemicals']}/320 | {stamp} | data/clinpgx.csv |
| [ClinicalTrials.gov API v2](https://clinicaltrials.gov/data-api/api) | query.intr 명칭 OR 검색, pageSize=1000, countTotal, LastUpdatePostDate:desc; 전체 페이지 수집 후 중재명·otherNames 단어 경계 대조 | 물질–시험 {t['records']}행 / 고유 NCT {t['unique_nct_ids']} / 시험 있는 물질 {t['chemicals_with_records']} / 없음 {t['chemicals_without_records']} / 완료 {t['completed_chemicals']}/320 | {stamp} | data/clinicaltrials.csv |

- 실행 스크립트: `scripts/collect_clinical_sources.py`. `.\\.venv\\Scripts\\python.exe -X utf8 scripts\\collect_clinical_sources.py`로 이어서 수집, `--validate`로 오프라인 검증. 완료 물질은 건너뛰며, 중단 물질은 첫 페이지부터 재조회하고 기존 레코드 키로 중복을 방지한다.
- 분석에는 ClinPGx `record_type=annotation`, ClinicalTrials `record_type=trial`만 사용한다. `no_annotation`/`no_results`는 없음+조회일 근거, `query_complete`는 물질별 완료·합계, `page_checkpoint`는 페이지별 원본/선별 건수, `error`는 재시도 및 최종 실패 이력이다. 모든 행에 `source_url`, 시간대가 있는 `retrieved`를 보존한다.
- 재대조로 완료행이 추가된 경우 물질별 마지막 완료행을 최종 상태·합계로 사용한다. ClinPGx `--source clinpgx --recheck-pgx`는 동일 배포본 파서 검증용이며 기존 주석을 지우지 않고 빠진 레코드와 갱신 완료행만 append한다.
- ClinPGx 원천: `https://api.clinpgx.org/v1/download/file/data/summaryAnnotations.zip`, `variantAnnotations.zip`, `chemicals.zip`. 각 행 또는 완료행에 실제 배포일과 SHA-256을 기록했다. 구형 clinicalAnnotations 파일을 사용하지 않았다. Summary 주석은 유전형별 1행이며, 논문별 variant 주석에는 별도 근거수준이 없어 빈칸과 사유를 기록한다. 낮은 근거수준 및 비유의 결과도 삭제하지 않는다.
- ClinPGx의 generic/trade-name 목록에서 다른 물질 이름이 혼재하는 사례를 확인하여 해당 별칭을 자동 확장하지 않았다. master 명칭, note에 보존된 원본의 source_query_key(비CAS)/source_other_names와 정확한 CID로 확인한 대표명을 사용했다. GHB는 원본의 γ-hydroxybutyric acid 표기도 사용했다. 원본 master의 mapping_status를 보존하며 입체화학·화학적 동일성을 새로 확정한 것은 아니다. 없음은 이 배포본과 매핑 범위에서 주석이 없다는 뜻이다.
- ClinicalTrials `condition`은 JSON 목록, `outcome`은 등록된 primary/secondary/other 평가변수의 measure·description·timeFrame을 보존한 JSON이다. 실측 결과값·치료효과를 의미하지 않으며 `has_results`를 별도로 기록했다. 현재 status를 원문 enum으로 보존한다.
- ClinicalTrials API 검색 {t['server_records']}건 = 중재명 대조 채택 {t['records']}건 + 미일치 제외 {t['filtered_records']}건 (물질별 합계, 동일 시험의 여러 물질 연결 포함). 모든 물질의 unique fetched 수와 totalCount를 대조했다. 중재 설명에만 등장하는 약물, 자동 확장된 검색어만 일치하는 시험은 제외했다. 제형·염·복합제는 이름이 확인되면 포함할 수 있으며, 알려진 더 구체적인 INCB 물질명 내부의 상위명 일치는 제외한다.
- ClinicalTrials에서 DRUG/BIOLOGICAL/COMBINATION_PRODUCT/DIETARY_SUPPLEMENT/DIAGNOSTIC_TEST 중재만 대조했다. PMMA(골시멘트), DET(배아이식), DOC(docetaxel), MPA 등 중의적 약어만의 일치는 제외하고 정식명으로 검색했다. DMT는 질병조절치료·무용치료와 구분했다. 초기 후보의 오연결은 `excluded_trial`, 이전 페이지/완료 상태는 `superseded_*`로 재분류하여 이력을 보존했다. 해당 후보는 분석에 포함하지 않는다. 정식명·중재 유형을 엄격히 요구하므로 약어만 있거나 부정확하게 분류된 실제 시험은 누락될 수 있다.
- 실패 이력: ClinPGx {p['error_rows']}행, ClinicalTrials {t['error_rows']}행. 완료 행은 실패와 구별되며 실패를 없음으로 바꾸지 않는다. 행마다 즉시 append/flush, 물질 완료 시 fsync. 공유 data의 다른 파일은 수정하지 않고 이 출처 문서와 attempt_log는 전체 작업 종료 후 각 1회 append했다.
"""
    attempt_block = f"""\n{marker}
| {stamp} ClinPGx·ClinicalTrials 스키마 확인 | Python 스크립트로 공식 ZIP/API 응답 점검; chemicals TSV 대형 필드 제한 오류 확인 후 상향 | 현행 summaryAnnotations 사용; generic/trade synonym에 물질 혼재 확인 | 대표명/CID 기반 매핑, 근거수준 미부여 명시 | 해결 |
| {stamp} 수집 중 파서·페이지 보정 | MDMA의 3,4-명칭 내부 쉼표를 약물 구분자로 오인한 사례와 후속 API 페이지 totalCount 생략 확인 | 화학명 내부 쉼표와 목록 구분을 구별; 총건수는 첫 페이지 값 유지 | 주석 재대조·누락분 append, 실패 시험은 기존 행 중복 없이 재개; 이전 완료행은 최신 완료행으로 대체 해석 | 해결 |
| {stamp} 임상시험 약어 충돌 검증 | PMMA·DET·DMT·DOC·MPA 등 다른 뜻의 중재 후보 확인 | 검색어 일치만으로 화학물질 동일성을 보장하지 못함 | 자신의 clinicaltrials.csv 후보만 excluded_trial/superseded로 원자적 재분류하고 master 원문 별칭 보강 후 영향 물질 재조회; 원래 관측/오류 이력 보존 | 해결 |
| {stamp} ClinPGx 320물질 수집 | 주석 {p['records']}행; 있음 {p['chemicals_with_records']}, 없음 {p['chemicals_without_records']}; 오류 이력 {p['error_rows']}행 | summary 유전형별 반응과 논문별 variant 주석 구별 | 즉시 append·실패 기록·완료행 기반 재개 | 완료 |
| {stamp} ClinicalTrials 320물질 수집 | 물질–시험 {t['records']}행; 고유 NCT {t['unique_nct_ids']}; 있음 {t['chemicals_with_records']}, 없음 {t['chemicals_without_records']}; 오류 이력 {t['error_rows']}행 | query.intr의 확장검색만으로 직접 약물–시험 연관을 확정할 수 없음 | 중재명/otherNames 후검증; {t['server_records']} API건 중 {t['filtered_records']} 제외; 페이지 합계 대조 | 완료 |
| {stamp} 출력·재실행 검증 | 두 CSV 320/320 완료, URL·조회시각·고유키·물질별 합계·JSON·NCT 검증 | outcome은 등록 평가변수이며 실측 결과와 구별 | 완료 후 재실행 시 CSV SHA-256 불변 확인; 스크립트 --validate 제공 | 완료 |
"""
    for path, block in [(ROOT / "data/SOURCES.md", source_block), (ROOT / "experiment/attempt_log.md", attempt_block)]:
        if marker in path.read_text(encoding="utf-8-sig"):
            print(js({"final_log": str(path), "status": "already_appended"}), flush=True)
            continue
        # Append a single block; never read-modify-rewrite a shared document.
        with path.open("ab", buffering=0) as f:
            f.write(block.encode("utf-8"))
            os.fsync(f.fileno())
        print(js({"final_log": str(path), "status": "appended"}), flush=True)


def inspect_sources():
    session = requests.Session()
    session.headers["User-Agent"] = "INCB-academic-data-collection/1.0"
    for name in ("summaryAnnotations", "chemicals", "variantAnnotations"):
        try:
            r = session.get(BULK + name + ".zip", timeout=(15, 90))
            r.raise_for_status()
            z = zipfile.ZipFile(io.BytesIO(r.content))
            print(json.dumps({"archive": name, "url": r.url, "sha256": hashlib.sha256(r.content).hexdigest(), "files": z.namelist()}, ensure_ascii=False), flush=True)
            for member in z.namelist():
                if member.endswith(".tsv"):
                    rows = list(csv.reader(io.StringIO(z.read(member).decode("utf-8-sig")), delimiter="\t"))
                    print(json.dumps({"file": member, "rows": len(rows) - 1, "head": rows[:2] if member != "chemicals.tsv" else rows[:1]}, ensure_ascii=False), flush=True)
                    if member == "chemicals.tsv":
                        for row in rows[1:]:
                            if row[1].casefold() in {"codeine", "pethidine", "meperidine", "dexamfetamine", "amphetamine", "morphine", "methamphetamine"}:
                                print(json.dumps(dict(zip(rows[0], row)), ensure_ascii=False), flush=True)
                    if member in {"summary_annotations.tsv", "var_drug_ann.tsv", "var_pheno_ann.tsv", "var_fa_ann.tsv"}:
                        drug_col = rows[0].index("Drug(s)")
                        relevant = [r[drug_col] for r in rows[1:] if "methylenedioxymethamphetamine" in r[drug_col].casefold() or "mdma" in r[drug_col].casefold()]
                        print(js({"drug_delimiter_audit": member, "mdma_rows": len(relevant), "values": sorted(set(relevant))}), flush=True)
            time.sleep(0.6)
        except Exception as exc:
            print(json.dumps({"archive": name, "error": str(exc)}), flush=True)
    for url, params in [
        ("https://clinicaltrials.gov/api/v2/version", {}),
        (TRIALS, {"query.intr": '"codeine"', "pageSize": 1, "countTotal": "true", "format": "json", "fields": "NCTId,BriefTitle,OverallStatus,ConditionsModule,OutcomesModule,ArmsInterventionsModule,HasResults", "sort": "LastUpdatePostDate:desc"}),
    ]:
        try:
            r = session.get(url, params=params, timeout=(15, 60))
            print(json.dumps({"url": r.url, "status": r.status_code, "body": r.text[:14000]}, ensure_ascii=False), flush=True)
        except Exception as exc:
            print(json.dumps({"url": url, "error": str(exc)}), flush=True)


def self_test():
    import tempfile
    from unittest.mock import patch

    chemical = {"ids_code": "TEST", "substance_name": "CODEINE", "inchikey": "TEST-KEY", "pubchem_cid": "5284371", "mapping_status": "test"}
    assert master_aliases({**chemical, "substance_name": "ACRYLOYLFENTANYL (ACRYLFENTANYL)"}) == ["ACRYLFENTANYL", "ACRYLOYLFENTANYL"]
    assert master_aliases({**chemical, "substance_name": "LEVORPHANOL2"}) == ["LEVORPHANOL"]
    assert master_aliases({**chemical, "substance_name": "(+)-LYSERGIDE"}) == ["(+)-LYSERGIDE"]
    assert not phrase_match("codeine", "dihydrocodeine")
    assert not phrase_match("amphetamine", "d-amphetamine")
    assert phrase_match("codeine", "Acetaminophen / Codeine phosphate")
    assert split_drugs("3,4-methylenedioxymethamphetamine") == ["3,4-methylenedioxymethamphetamine"]
    assert split_drugs('"3,4-methylenedioxymethamphetamine", "cocaine"') == ["3,4-methylenedioxymethamphetamine", "cocaine"]
    assert split_drugs("codeine;morphine") == ["codeine", "morphine"]
    assert not phrase_match("N,N-dimethyltryptamine", "4-phosphoryloxy- N,N-dimethyltryptamine")

    def study(nct, drug):
        return {"protocolSection": {"identificationModule": {"nctId": nct, "briefTitle": "test"}, "statusModule": {"overallStatus": "COMPLETED"}, "conditionsModule": {"conditions": ["test"]}, "armsInterventionsModule": {"interventions": [{"name": drug, "type": "DRUG"}]}, "outcomesModule": {"primaryOutcomes": [{"measure": "a, b\nc", "timeFrame": "day 1"}]}}, "hasResults": False}

    class FakeResponse:
        def __init__(self, data):
            self.data, self.url = data, TRIALS + "?test=1"

        def json(self):
            return self.data

    class FakeClient:
        def __init__(self, fail=False):
            self.fail, self.calls = fail, 0

        def get(self, url, params=None, on_error=None):
            self.calls += 1
            if url.endswith("/version"):
                return FakeResponse({"dataTimestamp": "2026-12-03T10:00:05"})
            if params.get("pageToken"):
                if self.fail:
                    raise RuntimeError("simulated page 2 failure")
                return FakeResponse({"studies": [study("NCT00000003", "codeine phosphate")]})
            return FakeResponse({"totalCount": 3, "studies": [study("NCT00000001", "codeine"), study("NCT00000002", "dihydrocodeine")], "nextPageToken": "next"})

    mapping = {chemical["inchikey"]: {"aliases": ["codeine"], "matches": []}}
    assert not match_interventions(study("NCT00000001", "Diabetes de-escalation treatment (DET)"), ["DET", "N,N-diethyltryptamine"], set())[0]
    assert not match_interventions(study("NCT00000001", "Disease modifying treatment (DMT)"), ["DMT"], set())[0]
    assert match_interventions(study("NCT00000001", "DMT"), ["DMT"], set())[0]
    with tempfile.TemporaryDirectory(prefix="incb-clinical-test-") as directory:
        path = Path(directory) / "trials.csv"
        journal = Journal(path, CT_FIELDS)
        with patch("builtins.print"):
            collect_trials([chemical], journal, FakeClient(fail=True), mapping)
        assert not journal.completed and sum(r["record_type"] == "error" for r in journal.rows) == 1
        # Confirm record is visible to another reader before closing the writer.
        with path.open(encoding="utf-8", newline="") as f:
            assert sum(r["record_type"] == "trial" for r in csv.DictReader(f)) == 1
        journal.close()
        journal = Journal(path, CT_FIELDS)
        with patch("builtins.print"):
            collect_trials([chemical], journal, FakeClient(), mapping)
        assert chemical["inchikey"] in journal.completed
        trials = [r for r in journal.rows if r["record_type"] == "trial"]
        assert len(trials) == 2 and len({r["nct_id"] for r in trials}) == 2
        assert json.loads(trials[0]["outcome"])["primary"][0]["measure"] == "a, b\nc"
        completed = next(r for r in journal.rows if r["record_type"] == "query_complete")
        assert (completed["expected_total"], completed["matched_count"], completed["excluded_count"]) == ("3", "2", "1")
        journal.close()
    print("SELF-TEST PASS: names, multi-page filtering, failure continuation, immediate append, deduplicated restart, outcome JSON")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--inspect", action="store_true")
    parser.add_argument("--self-test", action="store_true")
    parser.add_argument("--validate", action="store_true")
    parser.add_argument("--finalize", action="store_true", help="Append SOURCES/attempt_log once, only after validation and a byte-identical restart check")
    parser.add_argument("--source", choices=["both", "clinpgx", "clinicaltrials"], default="both")
    parser.add_argument("--recheck-pgx", action="store_true", help="Recheck same-snapshot PGx parsing, append missing annotations and superseding completion counts")
    parser.add_argument("--audit-trials", action="store_true", help="Offline identity repair of own CSV; invalidate changed searches for re-collection")
    args = parser.parse_args()
    if args.inspect:
        inspect_sources()
        return
    if args.self_test:
        self_test()
        return
    masters = read_master()
    if args.audit_trials:
        audit_trial_identity(masters)
        return
    if args.validate or args.finalize:
        summary = validate(masters)
        print(json.dumps(summary, ensure_ascii=False, indent=2))
        if args.finalize:
            import subprocess
            paths = [ROOT / "data/clinpgx.csv", ROOT / "data/clinicaltrials.csv"]
            before = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
            subprocess.run([sys.executable, "-X", "utf8", str(Path(__file__).resolve())], check=True)
            after = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
            assert before == after, "Restart changed a completed CSV"
            print(js({"restart_sha256_unchanged": after}), flush=True)
            finalize(summary)
        return
    names = ["clinpgx", "clinicaltrials"] if args.source == "both" else [args.source]
    journals = {name: Journal(ROOT / f"data/{name}.csv", PGX_FIELDS if name == "clinpgx" else CT_FIELDS) for name in names}
    try:
        pending = {name: [m for m in masters if m["inchikey"] not in journal.completed] for name, journal in journals.items()}
        if args.recheck_pgx and "clinpgx" in pending:
            pending["clinpgx"] = masters
        print(js({"pending": {name: len(items) for name, items in pending.items()}}), flush=True)
        if not any(pending.values()):
            print("All requested chemicals are already complete; no requests or CSV writes.")
            return
        client = Client()
        bundles = {}
        mapping = chemical_mapping(masters, [])
        try:
            first_name = next(name for name, items in pending.items() if items)
            first_chemical = pending[first_name][0]
            bundles["chemicals"] = download_archive(client, "chemicals", on_error=lambda u, e: record_error(journals[first_name], first_chemical, u, e))
            mapping = chemical_mapping(masters, bundles["chemicals"][0]["chemicals.tsv"])
            print(js({"mapped_primary_drugs": sum(bool(x["matches"]) for x in mapping.values()), "master_chemicals": len(masters)}), flush=True)
        except Exception as exc:
            for name, items in pending.items():
                for chemical in items:
                    record_error(journals[name], chemical, BULK + "chemicals.zip", f"Chemical mapping unavailable: {exc}")
        if pending.get("clinpgx"):
            try:
                if "chemicals" not in bundles:
                    raise RuntimeError("Cannot establish ClinPGx no-annotation evidence without the chemical mapping archive")
                for name in ("summaryAnnotations", "variantAnnotations"):
                    bundles[name] = download_archive(client, name, on_error=lambda u, e: record_error(journals["clinpgx"], pending["clinpgx"][0], u, e))
                collect_pgx(masters, journals["clinpgx"], client, mapping, bundles, recheck=args.recheck_pgx)
            except Exception as exc:
                for chemical in pending["clinpgx"]:
                    if chemical["inchikey"] not in journals["clinpgx"].completed:
                        record_error(journals["clinpgx"], chemical, BULK + "summaryAnnotations.zip", f"Bulk source unavailable: {exc}")
        if pending.get("clinicaltrials"):
            collect_trials(masters, journals["clinicaltrials"], client, mapping)
        print(js({"http_requests": client.calls, "completed": {n: len(j.completed) for n, j in journals.items()}}), flush=True)
        if any(len(j.completed) != len(masters) for j in journals.values()):
            raise SystemExit(2)
    finally:
        for journal in journals.values():
            journal.close()


if __name__ == "__main__":
    main()
