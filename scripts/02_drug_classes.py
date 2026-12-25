"""Save the ATC classes of every ingredient from RxClass (National Library of Medicine). Saved answers are skipped."""
import json, time, urllib.parse
from concurrent.futures import ThreadPoolExecutor
from importlib import import_module
from pathlib import Path

d = import_module("01_download")
OUT = d.RAW / "rxclass" / "atc.jsonl"
URL = "https://rxnav.nlm.nih.gov/REST/rxclass/class/byRxcui.json?rxcui={id}&relaSource=ATC"


def main():
    OUT.parent.mkdir(parents=True, exist_ok=True)
    want = set()
    for line in (d.RAW / "rxnorm" / "history_status.jsonl").read_text(encoding="utf-8").splitlines():
        h = json.loads(line)["answer"].get("rxcuiStatusHistory", {})
        want |= {x["ingredientRxcui"] for x in (h.get("derivedConcepts") or {}).get("ingredientConcept", [])}
        want |= {x["baseRxcui"] for x in (h.get("definitionalFeatures") or {}).get("ingredientAndStrength", [])}
    have = {json.loads(x)["rxcui"] for x in OUT.read_text(encoding="utf-8").splitlines()} if OUT.exists() else set()
    todo = sorted(want - have)
    print(f"{len(want)} ingredients, {len(todo)} to look up", flush=True)

    def one(code):
        time.sleep(0.4)
        try:
            with d.request(URL.format(id=urllib.parse.quote(code)), timeout=40) as r:
                return json.dumps({"rxcui": code, "answer": json.load(r)}, separators=(",", ":"))
        except Exception as e:
            print("failed", code, e, flush=True)

    with open(OUT, "a", encoding="utf-8") as f, ThreadPoolExecutor(4) as pool:
        for line in pool.map(one, todo):
            if line:
                f.write(line + "\n")


if __name__ == "__main__":
    main()
