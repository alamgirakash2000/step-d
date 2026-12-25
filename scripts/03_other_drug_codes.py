"""Save the RxNorm names and ATC classes of covered drug codes that have no prior authorization and no step therapy.

They are needed to count cancer drugs and other drugs among all covered codes. They go in separate files, because the matching
reads the names in history_status.jsonl and must not change. Saved answers are skipped.
"""
import csv, io, json, threading, time, urllib.parse, zipfile
from concurrent.futures import ThreadPoolExecutor
from importlib import import_module

d = import_module("01_download")
PLAN_FILE = d.RAW / "plan_file" / "20260916"
NAMES, CLASSES = d.RAW / "rxnorm", d.RAW / "rxclass"
CLASS_URL = "https://rxnav.nlm.nih.gov/REST/rxclass/class/byRxcui.json?rxcui={id}&relaSource=ATC"


def saved(path):
    return {json.loads(x)["rxcui"]: json.loads(x)["answer"] for x in path.read_text(encoding="utf-8").splitlines()} if path.exists() else {}


def look_up(codes, url, path):
    """At most 12 requests a second, as in the main download."""
    lock, turn = threading.Lock(), [time.monotonic()]

    def one(code):
        with lock:
            turn[0] = max(turn[0] + 1 / d.RX_PER_SECOND, time.monotonic())
            wait = turn[0] - time.monotonic()
        time.sleep(max(0, wait))
        try:
            with d.request(url.format(id=urllib.parse.quote(code)), timeout=40) as r:
                line = json.dumps({"rxcui": code, "answer": json.load(r)}, separators=(",", ":"))
            with lock:
                f.write(line + "\n")
        except Exception as e:
            print("failed", code, e, flush=True)

    with open(path, "a", encoding="utf-8") as f, ThreadPoolExecutor(6) as pool:
        list(pool.map(one, codes))


def ingredients(answers):
    out = set()
    for a in answers:
        h = a.get("rxcuiStatusHistory") or {}
        out |= {x["ingredientRxcui"] for x in (h.get("derivedConcepts") or {}).get("ingredientConcept", [])}
        out |= {x["baseRxcui"] for x in (h.get("definitionalFeatures") or {}).get("ingredientAndStrength", [])}
    return out


def main():
    codes = set()
    with zipfile.ZipFile(next(PLAN_FILE.glob("basic*.zip"))) as z:
        name = next(n for n in z.namelist() if n.lower().endswith((".txt", ".csv")))
        with z.open(name) as f:
            codes = {r["RXCUI"].strip() for r in csv.DictReader(io.TextIOWrapper(f, encoding="latin-1"), delimiter="|")}
    first, other = NAMES / "history_status.jsonl", NAMES / "other_codes.jsonl"
    todo = sorted(codes - set(saved(first)) - set(saved(other)))
    print(len(codes), "drug codes in the plan file,", len(todo), "names to look up", flush=True)
    look_up(todo, d.RXNAV, other)
    other_classes = CLASSES / "atc_other.jsonl"
    todo = sorted(ingredients(saved(other).values()) - set(saved(CLASSES / "atc.jsonl")) - set(saved(other_classes)))
    print(len(todo), "ingredients to look up", flush=True)
    look_up(todo, CLASS_URL, other_classes)
    print("done", len(saved(other)), "names", len(saved(other_classes)), "ingredients", flush=True)


if __name__ == "__main__":
    main()
