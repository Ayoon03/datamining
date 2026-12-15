"""Durable per-row CSV appends, resumable state, cached HTTP, and rate limiting."""
from __future__ import annotations
import csv
import gzip
import hashlib
import io
import json
import os
import sqlite3
import time
from datetime import datetime
from email.utils import parsedate_to_datetime
from pathlib import Path
from urllib.parse import urlparse
import requests

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
RAW = DATA / "raw"
RAW.mkdir(exist_ok=True)


def now():
    return datetime.now().astimezone().isoformat(timespec="seconds")


def js(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))


def digest(value):
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def master(path=None):
    with (path or DATA / "chemicals_master.csv").open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def batches(values, size=25):
    for i in range(0, len(values), size):
        yield values[i:i + size]


class Context:
    def __init__(self, retry_failed=False, master_path=None, prefix="", include_raw=True, record_metadata=True):
        self.retry_failed = retry_failed
        self.master_path = master_path or DATA / "chemicals_master.csv"
        self.prefix = prefix
        self.include_raw = include_raw
        self.record_metadata = record_metadata
        self.lock = (DATA / (prefix + "collection.lock")).open("a+b")
        self.lock.seek(0)
        if os.name == "nt":
            import msvcrt
            try:
                msvcrt.locking(self.lock.fileno(), msvcrt.LK_NBLCK, 1)
            except OSError:
                self.lock.close()
                raise RuntimeError("Another collector is already running in this folder")
        else:
            import fcntl
            fcntl.flock(self.lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        self.db = sqlite3.connect(DATA / (prefix + "collection_state.sqlite"))
        self.db.execute("PRAGMA journal_mode=WAL")
        self.db.execute("PRAGMA synchronous=FULL")
        self.db.executescript("""
          CREATE TABLE IF NOT EXISTS outputs(name TEXT PRIMARY KEY, columns TEXT, offset INTEGER);
          CREATE TABLE IF NOT EXISTS emitted(name TEXT, key TEXT, PRIMARY KEY(name,key));
          CREATE TABLE IF NOT EXISTS tasks(stage TEXT, item TEXT, status TEXT, details TEXT,
                                          PRIMARY KEY(stage,item));
          CREATE TABLE IF NOT EXISTS settings(key TEXT PRIMARY KEY,value TEXT);
        """)
        current = hashlib.sha256(self.master_path.read_bytes()).hexdigest()
        old = self.db.execute("SELECT value FROM settings WHERE key='master_sha256'").fetchone()
        if old and old[0] != current:
            raise RuntimeError("Master changed: use a new collection workspace to avoid mixing inputs")
        self.db.execute("INSERT OR IGNORE INTO settings VALUES('master_sha256',?)", (current,))
        self.db.commit()
        self.handles = {}
        self.session = requests.Session()
        self.session.headers["User-Agent"] = "INCB-course-data-collector/1.0 (public-data educational research)"
        self.last = {}

    def output_name(self, name):
        return self.prefix + name

    def output_path(self, name):
        return DATA / self.output_name(name)

    def output(self, name, columns):
        if name in self.handles:
            return
        columns = list(columns)
        for required in ("source_url", "retrieved", "record_id"):
            if required not in columns:
                columns.append(required)
        name = self.output_name(name)
        path = DATA / name
        old = self.db.execute("SELECT columns,offset FROM outputs WHERE name=?", (name,)).fetchone()
        if old:
            if json.loads(old[0]) != columns:
                raise ValueError(f"Output schema changed: {name}")
            if not path.exists() or path.stat().st_size < old[1]:
                raise ValueError(f"Committed CSV missing/truncated: {name}")
            handle = path.open("r+b")
            # Drop only an uncommitted tail left by an interrupted append.
            handle.truncate(old[1])
            handle.seek(old[1])
        else:
            if path.exists():
                # Collection state is intentionally ignored by Git. Rebuild its
                # output index from durable CSVs when a clone already has them.
                with path.open(encoding="utf-8-sig", newline="") as source:
                    reader = csv.DictReader(source)
                    if reader.fieldnames != columns:
                        raise ValueError(f"Existing output schema mismatch: {name}")
                    keys = []
                    for row in reader:
                        key = row.get("record_id", "")
                        if not key:
                            raise ValueError(f"Existing output lacks record_id: {name}")
                        keys.append(key)
                with self.db:
                    self.db.execute("INSERT INTO outputs VALUES(?,?,?)", (name, js(columns), path.stat().st_size))
                    self.db.executemany("INSERT INTO emitted VALUES(?,?)", ((name, key) for key in keys))
                handle = path.open("r+b")
                handle.seek(0, os.SEEK_END)
            else:
                handle = path.open("w+b")
                buffer = io.StringIO(newline="")
                csv.writer(buffer).writerow(columns)
                handle.write(b"\xef\xbb\xbf" + buffer.getvalue().encode("utf-8"))
                handle.flush()
                os.fsync(handle.fileno())
                self.db.execute("INSERT INTO outputs VALUES(?,?,?)", (name, js(columns), handle.tell()))
            self.db.commit()
        self.handles[name] = (handle, columns)

    def append(self, name, key, row):
        name = self.output_name(name)
        if self.db.execute("SELECT 1 FROM emitted WHERE name=? AND key=?", (name, key)).fetchone():
            return False
        handle, columns = self.handles[name]
        row = dict(row, record_id=key)
        assert row.get("source_url") and row.get("retrieved"), (name, key)
        buffer = io.StringIO(newline="")
        csv.DictWriter(buffer, fieldnames=columns, extrasaction="raise").writerow(row)
        handle.write(buffer.getvalue().encode("utf-8"))
        handle.flush()
        os.fsync(handle.fileno())
        # Offset and identity commit together only after this CSV row is durable.
        with self.db:
            self.db.execute("INSERT INTO emitted VALUES(?,?)", (name, key))
            self.db.execute("UPDATE outputs SET offset=? WHERE name=?", (handle.tell(), name))
        return True

    def count(self, name):
        name = self.output_name(name)
        return self.db.execute("SELECT count(*) FROM emitted WHERE name=?", (name,)).fetchone()[0]

    def skip(self, stage, item):
        row = self.db.execute("SELECT status FROM tasks WHERE stage=? AND item=?", (stage, item)).fetchone()
        return bool(row and not (self.retry_failed and row[0] in ("failed", "partial")))

    def mark(self, stage, item, status, source_url, **details):
        self.output("collection_status.csv", ["stage", "item", "status", "details", "source_url", "retrieved"])
        stamp = now()
        self.append("collection_status.csv", digest(js([stage, item, status, stamp, details])),
                    dict(stage=stage, item=item, status=status, details=js(details), source_url=source_url, retrieved=stamp))
        with self.db:
            self.db.execute("INSERT OR REPLACE INTO tasks VALUES(?,?,?,?)", (stage, item, status, js(details)))

    def error(self, stage, item, url, exc, attempts=4):
        self.output("collection_errors.csv", ["stage", "item", "attempts", "error", "source_url", "retrieved"])
        stamp = now()
        self.append("collection_errors.csv", digest(js([stage, item, url, str(exc), stamp])),
                    dict(stage=stage, item=item, attempts=attempts, error=str(exc), source_url=url, retrieved=stamp))

    def request(self, url, params=None, allow404=False, stage="http", item="", stream=False, headers=None):
        host = urlparse(url).netloc
        interval = 1.0  # serial, at most one request/second per host
        for attempt in range(4):  # initial request + three retries
            time.sleep(max(0, self.last.get(host, 0) + interval - time.monotonic()))
            self.last[host] = time.monotonic()
            response = None
            try:
                response = self.session.get(url, params=params, timeout=(20, 100), stream=stream, headers=headers)
                if response.status_code == 404 and allow404:
                    return response
                response.raise_for_status()
                throttle = response.headers.get("X-Throttling-Control", "")
                if "Red" in throttle or "Yellow" in throttle:
                    self.last[host] = time.monotonic() + 10
                return response
            except requests.RequestException as exc:
                print(f"[{stage}] retry {attempt}/3 {item}: {str(exc)[:180]}", flush=True)
                if attempt == 3:
                    self.error(stage, item, url, exc)
                    exc.collection_retries_exhausted = True
                    raise
                wait = 2 ** (attempt + 1)
                if response is not None:
                    retry = response.headers.get("Retry-After")
                    if retry:
                        try:
                            wait = max(wait, float(retry))
                        except ValueError:
                            wait = max(wait, parsedate_to_datetime(retry).timestamp() - time.time())
                    response.close()
                time.sleep(max(0, wait))

    def get_json(self, url, params=None, allow404=False, stage="http", item=""):
        prepared = requests.Request("GET", url, params=params).prepare().url
        path = RAW / "http" / (digest(prepared) + ".json.gz")
        if path.exists():
            with gzip.open(path, "rt", encoding="utf-8") as f:
                return json.load(f)
        for attempt in range(4):
            response = self.request(url, params, allow404, stage, item)
            try:
                payload = response.json()
                break
            except ValueError as exc:
                response.close()
                if attempt == 3:
                    self.error(stage, item, prepared, exc)
                    raise
                print(f"[{stage}] invalid JSON retry {attempt + 1}/3 {item}", flush=True)
                time.sleep(2 ** (attempt + 1))
        envelope = {"source_url": response.url, "retrieved": now(), "http_status": response.status_code, "payload": payload}
        path.parent.mkdir(exist_ok=True)
        temp = path.with_suffix(".part")
        with gzip.open(temp, "wt", encoding="utf-8") as f:
            json.dump(envelope, f, ensure_ascii=False)
        temp.replace(path)
        return envelope

    def download(self, url, filename, stage):
        path = RAW / filename
        meta = path.with_suffix(path.suffix + ".meta.json")
        if path.exists() and meta.exists():
            return path, json.loads(meta.read_text(encoding="utf-8"))
        part = path.with_suffix(path.suffix + ".part")
        part_meta = path.with_suffix(path.suffix + ".part.meta.json")
        # Range requests resume interrupted downloads; a 200 response restarts safely.
        for attempt in range(4):
            try:
                size = part.stat().st_size if part.exists() else 0
                headers = {"Accept-Encoding": "identity"}
                prior = json.loads(part_meta.read_text(encoding="utf-8")) if part_meta.exists() else {}
                validator = prior.get("etag") or prior.get("last_modified")
                if size and validator:
                    headers["Range"] = f"bytes={size}-"
                    headers["If-Range"] = validator
                response = self.request(url, stage=stage, item=filename, stream=True, headers=headers)
                resume = response.status_code == 206 and size > 0
                part_meta.write_text(json.dumps({"etag": response.headers.get("ETag", ""), "last_modified": response.headers.get("Last-Modified", "")}), encoding="utf-8")
                total = int(response.headers.get("Content-Length", 0)) + (size if resume else 0)
                received = size if resume else 0
                last_print = time.monotonic()
                with response, part.open("ab" if resume else "wb") as f:
                    for chunk in response.iter_content(1024 * 1024):
                        f.write(chunk)
                        f.flush()
                        received += len(chunk)
                        if time.monotonic() - last_print > 15:
                            print(f"[{stage}] download {filename}: {received:,}/{total:,} bytes", flush=True)
                            last_print = time.monotonic()
                    os.fsync(f.fileno())
                if total and received != total:
                    raise IOError(f"Incomplete download {received}/{total}")
                part.replace(path)
                h = hashlib.sha256()
                with path.open("rb") as f:
                    for chunk in iter(lambda: f.read(1024 * 1024), b""):
                        h.update(chunk)
                info = dict(source_url=response.url, retrieved=now(), bytes=received, sha256=h.hexdigest(),
                            last_modified=response.headers.get("Last-Modified", ""), etag=response.headers.get("ETag", ""))
                meta.write_text(json.dumps(info, ensure_ascii=False, indent=2), encoding="utf-8")
                self.output("downloads.csv", ["filename", "bytes", "sha256", "last_modified", "etag", "source_url", "retrieved"])
                self.append("downloads.csv", digest(url + h.hexdigest()), dict(filename=filename, **info))
                print(f"[{stage}] downloaded {filename}: {received:,} bytes", flush=True)
                return path, info
            except requests.HTTPError:
                raise  # request() already performed three retries
            except Exception as exc:
                if getattr(exc, "collection_retries_exhausted", False):
                    raise
                if attempt == 3:
                    self.error(stage, filename, url, exc)
                    raise
                print(f"[{stage}] download retry {attempt + 1}/3: {exc}", flush=True)
                time.sleep(2 ** (attempt + 1))

    def finish(self, stage, files, question, method, urls, details=None):
        counts = {self.output_name(name): self.count(name) for name in files}
        statuses = dict(self.db.execute("SELECT status,count(*) FROM tasks WHERE stage=? GROUP BY status", (stage,)))
        info = dict(stage=stage, finished=now(), rows=counts, item_statuses=statuses, details=details or {})
        if self.record_metadata:
            (ROOT / "report" / f"collection_{stage}.json").write_text(json.dumps(info, ensure_ascii=False, indent=2), encoding="utf-8")
        def md(path, values):
            with path.open("a", encoding="utf-8") as f:
                f.write("| " + " | ".join(str(v).replace("|", "&#124;").replace("\n", "<br>") for v in values) + " |\n")
        if self.record_metadata:
            md(DATA / "SOURCES.md", [stage, question, method + "; " + "; ".join(urls), js(counts), info["finished"], "; ".join("data/" + x for x in files)])
            md(ROOT / "experiment/attempt_log.md", [now() + " " + stage, js(counts) + "; " + js(statuses),
            "원문 측정값·상태 보존; 빈 결과와 실패 구분", "CSV 행별 fsync·중복키·체크포인트; --retry-failed로 실패 재시도",
            "실패/부분 포함" if statuses.get("failed") or statuses.get("partial") else "완료"])
        print(js(info), flush=True)
        return info

    def close(self):
        for handle, _ in self.handles.values():
            handle.close()
        self.db.close()
        if os.name == "nt":
            import msvcrt
            self.lock.seek(0)
            msvcrt.locking(self.lock.fileno(), msvcrt.LK_UNLCK, 1)
        self.lock.close()
