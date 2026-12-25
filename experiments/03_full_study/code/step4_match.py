"""Step 4. Match every drug code with prior authorization to the rules of the insurer's document.

`step4_match.py freeze` records the frozen rules. Without an argument all lists are matched, and only with the frozen rules.
"""
import hashlib, json, re, sys
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime
from pathlib import Path
from common import RAW, RESULTS, read_csv, write_csv
from matching_rules import Drug, Names, Product, load_drugs, match_document

WORKERS = 10
FROZEN = RESULTS / "freeze.txt"
RULES = Path(__file__).with_name("matching_rules.py")
# Some documents print the Part B or D drugs as an ordinary rule group. The text of that rule says so.
PART_B_OR_D = re.compile(r"may be covered under (Medicare )?Part B or (Part )?D", re.I)
FIELDS = ["insurer", "slug", "formulary_id", "rxcui", "drug_name", "brand", "ingredients", "dose_form", "outcome",
          "reason", "name_match", "rule_id", "rule_name", "matched_products", "prerequisite_mark", "step_therapy_flag",
          "cancer_drug", "cancer_decided_by"]
CANCER = re.compile(r"cancer|carcinoma|leukemia|lymphoma|myeloma|tumor|melanoma|sarcoma|glioma|blastoma|neoplas|metasta|myelofibrosis", re.I)


# Drugs that treat other conditions of cancer patients. Their rules name cancer, but they are not cancer drugs.
NOT_CANCER = {"epoetin alfa", "immunoglobulin G"}


def fingerprint():
    return hashlib.sha256(RULES.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def atc_classes():
    out = {}
    lines = [x for name in ("atc.jsonl", "atc_other.jsonl") for x in (RAW / "rxclass" / name).read_text(encoding="utf-8").splitlines()]
    for line in lines:
        x = json.loads(line)
        info = (x["answer"].get("rxclassDrugInfoList") or {}).get("rxclassDrugInfo", [])
        out[x["rxcui"]] = {i["rxclassMinConceptItem"]["classId"] for i in info}
    return out


def cancer(drug, atc, votes):
    """Yes when all ATC classes are cancer classes, no when none is. In between, the words of the matched rules decide.
    `votes` holds one answer for each rule on any list that this drug and dose form matched, so a drug gets one answer everywhere.
    """
    if any(n in NOT_CANCER for _, n in drug.base):
        return "no", "set by hand, supportive treatment"
    if any(n == "tretinoin" for _, n in drug.base) and "Oral Capsule" in drug.form_names:
        return "yes", "set by hand, tretinoin capsules are only for leukemia"
    classes = set().union(*[atc.get(i, set()) for i, _ in drug.base]) if drug.base else set()
    hits = {c for c in classes if c.startswith(("L01", "L02"))}
    if classes and hits == classes:
        return "yes", "ATC class L01 or L02"
    if classes and not hits and not any(c.startswith("L04AX") for c in classes):
        return "no", "ATC class"
    why = "words of the rule, because the ATC classes are mixed" if classes else "words of the rule, because there is no ATC class"
    if not votes:
        return "unknown", "no clear ATC class and no matched rule"
    return ("yes" if 2 * sum(votes.values()) >= len(votes) else "no"), why


def match_lists(slugs):
    """Match the codes of some lists. Lists do not depend on each other, so they can run at the same time."""
    drugs = load_drugs()
    names = Names(drugs)
    lists = {x["slug"]: x for x in read_csv(RESULTS / "lists.csv") if x["slug"] in slugs}
    rules, by_document = {}, defaultdict(list)
    for r in read_csv(RESULTS / "rules.csv"):
        rules[r["rule_id"]] = r
        by_document[r["document"]].append(r)
    codes = defaultdict(list)
    for c in read_csv(RESULTS / "pa_codes.csv"):
        codes[c["slug"]].append(c)
    out, items = [], []
    for slug in slugs:
        x, products, b_or_d, used = lists[slug], [], [], set()
        for r in by_document[x["document"]]:
            for text in r["products"].split(" | "):
                if r["rule_type"] == "prior authorization":
                    products.append(Product(text, r["rule_id"], names, r["rule_name"], bool(PART_B_OR_D.search(r["rule_text"]))))
                else:
                    b_or_d.append(Product(text, r["rule_id"], names))
        for c in codes[slug]:
            drug = drugs[c["rxcui"]]
            ids, how, reason, hits = match_document(drug, products, b_or_d, names)
            if ids:
                used |= {id(p) for p in hits}
            marks = {rules[i]["prerequisite_mark"] for i in ids}
            out.append({"insurer": x["insurer"], "slug": slug, "formulary_id": x["formulary_id"],
                        "rxcui": c["rxcui"], "drug_name": drug.name, "brand": drug.brand, "ingredients": " / ".join(n for _, n in drug.base),
                        "dose_form": " / ".join(drug.form_names),
                        "outcome": "no rule" if not ids else "one rule" if len(ids) == 1 else "several rules",
                        "reason": reason, "name_match": how if ids else "", "rule_id": " | ".join(ids),
                        "rule_name": " | ".join(rules[i]["rule_name"] for i in ids),
                        "matched_products": " | ".join(dict.fromkeys(p.text for p in hits)) if ids else "",
                        "prerequisite_mark": marks.pop() if len(marks) == 1 else ("differs" if marks else ""),
                        "step_therapy_flag": c["step_therapy_flag"], "key": (drug.ingredient_key(), drug.forms[0][0] if drug.forms else None),
                        "votes": {i: bool(CANCER.search(rules[i]["rule_text"])) for i in ids}})
        items += [{"slug": slug, "rule_id": p.rule, "rule_name": rules[p.rule]["rule_name"], "product": p.text,
                   "matches_a_drug_code": "yes" if id(p) in used else "no"} for p in products]
    return out, items


def main(mode):
    if mode == "freeze":
        FROZEN.write_text(f"Matching rules frozen on {datetime.now():%Y-%m-%d %H:%M:%S} (local time)\n"
                          f"File: code/matching_rules.py\nSHA-256: {fingerprint()}\n", encoding="utf-8")
        print(FROZEN.read_text(encoding="utf-8"))
        return
    if not FROZEN.exists() or fingerprint() not in FROZEN.read_text(encoding="utf-8"):
        raise SystemExit("the matching rules are not frozen, or they changed after the freeze")
    lists = read_csv(RESULTS / "lists.csv")
    parts = [[x["slug"] for x in lists][i::WORKERS] for i in range(WORKERS)]
    with ProcessPoolExecutor(WORKERS) as pool:
        done = list(pool.map(match_lists, [p for p in parts if p]))
    out = [row for d in done for row in d[0]]
    products = [row for d in done for row in d[1]]
    votes = defaultdict(dict)
    for row in out:
        for i, v in row["votes"].items():
            votes[row["key"]][i] = v
    drugs, atc = load_drugs(), atc_classes()
    order = {x["slug"]: n for n, x in enumerate(lists)}
    out.sort(key=lambda r: (order[r["slug"]], r["rxcui"]))
    products.sort(key=lambda r: order[r["slug"]])
    for row in out:
        row.pop("votes")
        row["cancer_drug"], row["cancer_decided_by"] = cancer(drugs[row["rxcui"]], atc, votes.get(row.pop("key")))
    write_csv(RESULTS / "matches.csv", out, FIELDS)
    write_csv(RESULTS / "products.csv", products, list(products[0]))
    # One answer for each drug code in the plan file, also for codes without prior authorization
    everything = dict(drugs)
    for line in (RAW / "rxnorm" / "other_codes.jsonl").read_text(encoding="utf-8").splitlines():
        x = json.loads(line)
        if x["answer"].get("rxcuiStatusHistory"):
            everything[x["rxcui"]] = Drug(x["rxcui"], x["answer"])
    rows = []
    for code, drug in sorted(everything.items()):
        answer, why = cancer(drug, atc, votes.get((drug.ingredient_key(), drug.forms[0][0] if drug.forms else None)))
        rows.append({"rxcui": code, "drug_name": drug.name, "cancer_drug": answer, "decided_by": why})
    write_csv(RESULTS / "drug_classes.csv", rows, list(rows[0]))
    print(len(out), "drug codes matched,", len(products), "products")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "all")
