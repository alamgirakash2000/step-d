"""Step 4. Match every drug code with prior authorization to the rules of the insurer's document.

`step4_match.py writing` runs the three lists used for writing the rules. `step4_match.py freeze` records the frozen rules.
Without an argument all lists are matched, and only with the frozen rules.
"""
import hashlib, json, re, sys
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path
from common import RAW, RESULTS, read_csv, write_csv
from matching_rules import Names, Product, load_drugs, match_document

FROZEN = RESULTS / "freeze.txt"
RULES = Path(__file__).with_name("matching_rules.py")
FIELDS = ["insurer", "slug", "formulary_id", "wrote_rules", "rxcui", "drug_name", "brand", "ingredients", "dose_form", "outcome",
          "reason", "name_match", "rule_id", "rule_name", "matched_products", "prerequisite_mark", "step_therapy_flag",
          "cancer_drug", "cancer_decided_by"]
CANCER = re.compile(r"cancer|carcinoma|leukemia|lymphoma|myeloma|tumor|melanoma|sarcoma|glioma|blastoma|neoplas|metasta|myelofibrosis", re.I)


# Drugs that treat other conditions of cancer patients. Their rules name cancer, but they are not cancer drugs.
NOT_CANCER = {"epoetin alfa", "immunoglobulin G"}


def fingerprint():
    return hashlib.sha256(RULES.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def atc_classes():
    out = {}
    for line in (RAW / "rxclass" / "atc.jsonl").read_text(encoding="utf-8").splitlines():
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


def main(mode):
    if mode == "freeze":
        FROZEN.write_text(f"Matching rules frozen on {datetime.now():%Y-%m-%d %H:%M:%S} (local time)\n"
                          f"File: code/matching_rules.py\nSHA-256: {fingerprint()}\n", encoding="utf-8")
        print(FROZEN.read_text(encoding="utf-8"))
        return
    if mode != "writing" and (not FROZEN.exists() or fingerprint() not in FROZEN.read_text(encoding="utf-8")):
        raise SystemExit("the matching rules are not frozen, or they changed after the freeze")
    drugs, atc = load_drugs(), atc_classes()
    names = Names(drugs)
    rules = {r["rule_id"]: r for r in read_csv(RESULTS / "rules.csv")}
    products, b_or_d = defaultdict(list), defaultdict(list)
    for r in rules.values():
        for text in r["products"].split(" | "):
            if r["rule_type"] == "prior authorization":
                products[r["slug"]].append(Product(text, r["rule_id"], names, r["rule_name"]))
            else:
                b_or_d[r["slug"]].append(Product(text, r["rule_id"], names))
    lists = {x["slug"]: x for x in read_csv(RESULTS / "lists.csv")}
    out, used, votes = [], set(), defaultdict(dict)
    for c in read_csv(RESULTS / "pa_codes.csv"):
        x = lists[c["slug"]]
        if mode == "writing" and x["wrote_rules"] == "no":
            continue
        drug = drugs[c["rxcui"]]
        ids, how, reason, hits = match_document(drug, products[c["slug"]], b_or_d[c["slug"]], names)
        if ids:
            used |= {id(p) for p in hits}
        marks = {rules[i]["prerequisite_mark"] for i in ids}
        key = (drug.ingredient_key(), drug.forms[0][0] if drug.forms else None)
        for i in ids:
            votes[key][i] = bool(CANCER.search(rules[i]["rule_text"]))
        out.append({"insurer": x["insurer"], "slug": c["slug"], "formulary_id": c["formulary_id"], "wrote_rules": x["wrote_rules"],
                    "rxcui": c["rxcui"], "drug_name": drug.name, "brand": drug.brand, "ingredients": " / ".join(n for _, n in drug.base),
                    "dose_form": " / ".join(drug.form_names),
                    "outcome": "no rule" if not ids else "one rule" if len(ids) == 1 else "several rules",
                    "reason": reason, "name_match": how if ids else "", "rule_id": " | ".join(ids),
                    "rule_name": " | ".join(rules[i]["rule_name"] for i in ids),
                    "matched_products": " | ".join(dict.fromkeys(p.text for p in hits)) if ids else "",
                    "prerequisite_mark": marks.pop() if len(marks) == 1 else ("differs" if marks else ""),
                    "step_therapy_flag": c["step_therapy_flag"], "key": key})
    for row in out:
        row["cancer_drug"], row["cancer_decided_by"] = cancer(drugs[row["rxcui"]], atc, votes.get(row.pop("key")))
    if mode == "writing":
        for s in sorted({r["slug"] for r in out}):
            print(s, Counter(r["reason"] for r in out if r["slug"] == s))
        print(Counter((r["cancer_drug"], r["cancer_decided_by"]) for r in out))
        return out
    write_csv(RESULTS / "matches.csv", out, FIELDS)
    rows = [{"slug": s, "rule_id": p.rule, "rule_name": rules[p.rule]["rule_name"], "product": p.text,
             "matches_a_drug_code": "yes" if id(p) in used else "no"} for s in lists for p in products[s]]
    write_csv(RESULTS / "products.csv", rows, list(rows[0]))
    print(len(out), "drug codes matched,", len(rows), "products")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "all")
