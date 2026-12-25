"""Download every public input of STEP-D into data/raw.

1. Medicare's monthly plan file: only the drug and plan tables, read out of the large zip.
2. Medicare enrollment by plan.
3. The insurers' 2026 prior authorization documents listed in data/sources.csv.
4. RxNorm names for every drug code that has prior authorization or step therapy.

Files that are already saved are skipped, so a second run only fills the gaps.
"""
import csv, hashlib, html, io, json, re, threading, time, urllib.error, urllib.parse, urllib.request, zipfile
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

try:  # use the certificate store of the computer, because one insurer site does not send its full certificate chain
    import truststore
    truststore.inject_into_ssl()
except ImportError:
    pass

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
CATALOG = "https://data.cms.gov/data.json"
DATASET = "Monthly Prescription Drug Plan Formulary and Pharmacy Network Information"
SEPTEMBER = "https://data.cms.gov/sites/default/files/2026-09/903ba816-d276-4c17-9b5a-0224bbd4e949/2026_20260916.zip"
ENROLL = ("https://www.cms.gov/data-research/statistics-trends-and-reports/medicare-advantagepart-d-contract-and-"
          "enrollment-data/monthly-enrollment-plan/monthly-enrollment-plan-{ym}")
RXNAV = "https://rxnav.nlm.nih.gov/REST/rxcui/{id}/historystatus.json"
AGENT = {"User-Agent": "Mozilla/5.0 (compatible; research-download/1.0)", "Accept": "*/*"}
LOG_FIELDS = ["group", "name", "status", "bytes", "sha256", "url", "final_url", "retrieved_utc", "message"]
RX_PER_SECOND = 12
problems = []


def say(text):
    print(f"[{datetime.now():%H:%M:%S}] {text}", flush=True)


def record(**row):
    path = RAW / "download_log.csv"
    new = not path.exists()
    row["retrieved_utc"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    with open(path, "a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, LOG_FIELDS)
        if new:
            w.writeheader()
        w.writerow({k: row.get(k, "") for k in LOG_FIELDS})
    if row["status"] != "saved":
        problems.append(f"{row['group']}: {row['name']} ({row.get('message', '')})")


def request(url, headers=None, timeout=90, tries=3):
    for attempt in range(1, tries + 1):
        try:
            return urllib.request.urlopen(urllib.request.Request(url, headers={**AGENT, **(headers or {})}), timeout=timeout)
        except urllib.error.HTTPError as e:
            if e.code not in (408, 429, 500, 502, 503, 504) or attempt == tries:
                raise
        except (urllib.error.URLError, TimeoutError, ConnectionError):
            if attempt == tries:
                raise
        time.sleep(3 * attempt)


def save(url, path, group, magic=None):
    """Save one file. `magic` is what its first bytes must be, so that an error page is never kept."""
    if path.exists():
        say(f"already saved  {path.name}")
        return True
    path.parent.mkdir(parents=True, exist_ok=True)
    part = path.with_name(path.name + ".part")
    try:
        digest, size, head = hashlib.sha256(), 0, b""
        with request(url) as r, open(part, "wb") as out:
            final = r.geturl()
            while chunk := r.read(1 << 20):
                head = head or chunk[:1024]
                digest.update(chunk)
                size += len(chunk)
                out.write(chunk)
        if magic and magic not in head:
            raise ValueError(f"not the expected file type, starts with {head[:40]!r}")
        part.replace(path)
        record(group=group, name=path.name, status="saved", bytes=size, sha256=digest.hexdigest(), url=url, final_url=final)
        say(f"saved          {path.name}  {size / 1e6:.1f} MB")
        return True
    except Exception as e:
        part.unlink(missing_ok=True)
        record(group=group, name=path.name, status="failed", url=url, message=f"{type(e).__name__}: {e}"[:200])
        say(f"FAILED         {path.name}  {type(e).__name__}: {e}")
        return False


class RemoteFile(io.RawIOBase):
    """A web file that can be read in pieces, so that a zip of many GB need not be downloaded whole."""

    def __init__(self, url, block=1 << 20):
        with request(url, {"Range": "bytes=0-0"}) as r:
            if r.status != 206:
                raise OSError("the site does not send parts of a file")
            self.size = int(r.headers["Content-Range"].split("/")[1])
        self.url, self.pos, self.block, self.cache = url, 0, block, {}

    def readable(self):
        return True

    def seekable(self):
        return True

    def seek(self, offset, whence=0):
        self.pos = offset + {0: 0, 1: self.pos, 2: self.size}[whence]
        return self.pos

    def tell(self):
        return self.pos

    def _get(self, i):
        if i not in self.cache:
            a = i * self.block
            with request(self.url, {"Range": f"bytes={a}-{min(a + self.block, self.size) - 1}"}) as r:
                if r.status != 206:
                    raise OSError("the site stopped sending parts of the file")
                self.cache[i] = r.read()
            for old in list(self.cache)[:-4]:
                del self.cache[old]
        return self.cache[i]

    def readinto(self, buffer):
        if self.pos >= self.size:
            return 0
        i, skip = divmod(self.pos, self.block)
        piece = self._get(i)[skip:skip + len(buffer)]
        buffer[:len(piece)] = piece
        self.pos += len(piece)
        return len(piece)


def plan_files():
    """Choose the newest 2026 plan file, and keep September as well because the first trial used it."""
    found = {}
    try:
        with request(CATALOG, timeout=180) as r:
            catalog = json.load(r)
        for d in catalog.get("dataset", []):
            # The real catalog has one entry for each month, with the date after the title.
            # Files named 2027_ are for plan year 2027 and are not used.
            if d.get("title", "").strip().lower().startswith(DATASET.lower()):
                for x in d.get("distribution", []):
                    m = re.search(r"/2026_(2026\d{4})\.zip$", x.get("downloadURL") or "")
                    if m:
                        found[m[1]] = x["downloadURL"]
        say(f"Medicare catalog lists {len(found)} plan files for 2026: {', '.join(sorted(found)) or 'none'}")
    except Exception as e:
        record(group="plan file", name="catalog", status="failed", url=CATALOG, message=f"{type(e).__name__}: {e}"[:200])
        say(f"catalog not read ({e}), using September only")
    found.setdefault("20260916", SEPTEMBER)
    return {d: found[d] for d in sorted({"20260916", max(found)})}


def get_plan_tables(date, url):
    folder = RAW / "plan_file" / date
    done = folder / "members.csv"
    if done.exists():
        say(f"already saved  plan file {date}")
        return
    folder.mkdir(parents=True, exist_ok=True)
    try:
        with zipfile.ZipFile(io.BufferedReader(RemoteFile(url), 1 << 20)) as z:
            infos = [i for i in z.infolist() if not i.is_dir()]
            wanted = [i for i in infos if re.search(r"formulary|plan.?info|record|layout|read.?me|geographic", i.filename, re.I)
                      and not re.search(r"pharmacy.?network|pricing|cost", Path(i.filename).name, re.I)]
            wanted = wanted or [i for i in infos if i.compress_size < 60_000_000]
            for i in wanted:
                target = folder / re.sub(r"\s+", "_", Path(i.filename).name.strip())
                data = z.read(i)
                target.write_bytes(data)
                record(group="plan file", name=f"{date}/{target.name}", status="saved", bytes=len(data),
                       sha256=hashlib.sha256(data).hexdigest(), url=url)
                say(f"saved          {date}/{target.name}  {len(data) / 1e6:.1f} MB")
        with open(done, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["file_in_zip", "bytes", "saved"])
            w.writerows([i.filename, i.file_size, "yes" if i in wanted else "no"] for i in infos)
    except Exception as e:
        record(group="plan file", name=date, status="failed", url=url, message=f"{type(e).__name__}: {e}"[:200])
        say(f"FAILED         plan file {date}: {type(e).__name__}: {e}")


def get_enrollment(plan_months):
    """Save the newest month, plus the month of each plan file."""
    newest = False
    for month in range(12, 0, -1):
        ym = f"2026-{month:02d}"
        if newest and ym not in plan_months:
            continue
        page = ENROLL.format(ym=ym)
        try:
            with request(page) as r:
                text = r.read().decode("utf-8", "replace")
        except urllib.error.HTTPError as e:
            if e.code == 404:
                say(f"no enrollment page yet for {ym}")
                continue
            record(group="enrollment", name=ym, status="failed", url=page, message=f"HTTP {e.code}")
            continue
        except Exception as e:
            record(group="enrollment", name=ym, status="failed", url=page, message=f"{type(e).__name__}: {e}"[:200])
            continue
        link = re.search(r'href="([^"]+\.zip)"', text)
        if not link:
            record(group="enrollment", name=ym, status="failed", url=page, message="no zip link on the page")
            continue
        newest = save(urllib.parse.urljoin(page, html.unescape(link[1])), RAW / "enrollment" / f"{ym}.zip", "enrollment", b"PK") or newest


def drug_codes():
    codes = set()
    for path in (RAW / "plan_file").glob("*/*"):
        if path.suffix.lower() != ".zip" or not re.search(r"basic.*formulary", path.name, re.I):
            continue
        with zipfile.ZipFile(path) as z:
            for name in z.namelist():
                if not name.lower().endswith((".txt", ".csv")):
                    continue
                with z.open(name) as f:
                    rows = csv.reader(io.TextIOWrapper(f, encoding="latin-1"), delimiter="|")
                    head = [h.strip().upper() for h in next(rows)]
                    rx = head.index("RXCUI")
                    flags = [i for i, h in enumerate(head) if h.startswith(("PRIOR_AUTHORIZATION", "STEP_THERAPY"))]
                    for row in rows:
                        if len(row) == len(head) and any(row[i].strip() == "Y" for i in flags):
                            codes.add(row[rx].strip())
    return codes - {""}


def get_drug_names():
    path = RAW / "rxnorm" / "history_status.jsonl"
    path.parent.mkdir(parents=True, exist_ok=True)
    have = set()
    if path.exists():
        for line in path.read_text(encoding="utf-8").splitlines():
            try:
                have.add(json.loads(line)["rxcui"])
            except (ValueError, KeyError):
                pass
    codes = drug_codes()
    todo = sorted(codes - have)
    say(f"RxNorm names: {len(codes)} drug codes, {len(todo)} still to look up")
    if not codes:
        record(group="rxnorm", name="drug codes", status="failed", message="no drug codes, because the plan file is missing")
        return
    lock, turn, failed, count = threading.Lock(), [time.monotonic()], [], [0]

    def one(code):
        with lock:
            turn[0] = max(turn[0] + 1 / RX_PER_SECOND, time.monotonic())
            wait = turn[0] - time.monotonic()
        time.sleep(max(0, wait))
        try:
            with request(RXNAV.format(id=urllib.parse.quote(code)), timeout=40) as r:
                line = json.dumps({"rxcui": code, "answer": json.load(r)}, separators=(",", ":"))
            with lock:
                out.write(line + "\n")
        except Exception as e:
            failed.append((code, f"{type(e).__name__}: {e}"))
        with lock:
            count[0] += 1
            if count[0] % 500 == 0:
                say(f"RxNorm names: {count[0]} of {len(todo)}")

    with open(path, "a", encoding="utf-8") as out, ThreadPoolExecutor(6) as pool:
        list(pool.map(one, todo))
    if failed:
        record(group="rxnorm", name=f"{len(failed)} drug codes", status="failed", message=failed[0][1][:150])


def main():
    RAW.mkdir(parents=True, exist_ok=True)
    with open(ROOT / "data" / "sources.csv", newline="", encoding="utf-8") as f:
        sources = list(csv.DictReader(f))
    extra = ROOT / "data" / "sources_extra.csv"  # saved for later, not used in the matching test
    if extra.exists():
        with open(extra, newline="", encoding="utf-8") as f:
            for s in csv.DictReader(f):
                word = s["url"].endswith(".docx")
                save(s["url"], RAW / "insurer_documents_extra" / f"{s['slug']}{'.docx' if word else '.pdf'}", "extra document", b"PK" if word else b"%PDF")
                time.sleep(1)
    say(f"insurer documents: {len(sources)}")
    for s in sources:
        save(s["url"], RAW / "insurer_documents" / f"{s['slug']}.pdf", "insurer document", b"%PDF")
        time.sleep(1)
    plans = plan_files()
    for date, url in plans.items():
        get_plan_tables(date, url)
    get_enrollment({f"{d[:4]}-{d[4:6]}" for d in plans})
    get_drug_names()
    saved = sum((RAW / "insurer_documents" / f"{s['slug']}.pdf").exists() for s in sources)
    text = f"insurer documents saved: {saved} of {len(sources)}\nproblems: {len(problems)}\n" + "".join(f"- {p}\n" for p in problems)
    (RAW / "last_run.txt").write_text(text, encoding="utf-8")
    print("\n" + "=" * 60 + "\nDOWNLOAD FINISHED\n" + text, flush=True)


if __name__ == "__main__":
    main()
