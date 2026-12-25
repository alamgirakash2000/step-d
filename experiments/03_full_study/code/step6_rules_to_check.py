"""Step 6. A sample of 300 rules for two people: 150 marked yes and 150 marked no by the insurer.

The mark is taken out of the rule text and goes to a separate key file. The same rule text is used only once, also when several
insurers print it. A file that has answers is never written again. The two columns `all_or_some_uses` are for the second question of
PROTOCOL.md: is the earlier drug asked for in all uses of the drug or only in some uses.
"""
import random, re
from collections import defaultdict
from common import RESULTS, one_line, read_csv, write_csv
from step2_read_documents import MARK

SEED, EACH = 20261225, 150
ANSWERS = ["person_1", "person_1_all_or_some_uses", "person_2", "person_2_all_or_some_uses"]
CHECK, KEY = RESULTS / "rules_to_check.csv", RESULTS / "rules_to_check_key.csv"
HIDE = re.compile(MARK.pattern + r"|Prerequisite\s+Therapy\s+Required\s*(?:N/A)?", re.I)
START = re.compile(r"PA Criteria Criteria Details|Criteria Details|PA Criteria|PA Indication Indicator|Exclusion Criteria")


def text_key(rule):
    """The criteria without the products, the mark, spaces and capital letters."""
    text = HIDE.sub(" ", rule["rule_text"])
    start = START.search(text)
    return re.sub(r"[^a-z0-9]+", "", (text[start.end():] if start else text).lower())


def main():
    if CHECK.exists() and any(r.get(a, "").strip() for r in read_csv(CHECK) for a in ANSWERS):
        print("rules_to_check.csv has answers and was not changed")
        return
    size = {}
    for x in read_csv(RESULTS / "lists.csv"):
        size[x["document"]] = max(size.get(x["document"], 0), int(x["enrollment"]))
    same = defaultdict(list)
    for r in read_csv(RESULTS / "rules.csv"):
        if r["rule_type"] == "prior authorization" and r["prerequisite_mark"] in ("yes", "no"):
            same[text_key(r)].append(r)
    # From rules with the same text take the one of the largest list. When insurers mark the same text differently, leave it out.
    both = [g for g in same.values() if len({r["prerequisite_mark"] for r in g}) > 1]
    pool = [min(g, key=lambda r: (-size[r["document"]], r["rule_id"])) for g in same.values() if len({r["prerequisite_mark"] for r in g}) == 1]
    pool.sort(key=lambda r: r["rule_id"])
    rnd = random.Random(SEED)
    sample = [r for mark in ("yes", "no") for r in rnd.sample([r for r in pool if r["prerequisite_mark"] == mark], EACH)]
    rnd.shuffle(sample)
    write_csv(CHECK, [{"no": i, "insurer": r["insurer"], "rule_name": r["rule_name"], "products": r["products"],
                       "rule_text": one_line(HIDE.sub(" ", r["rule_text"])), **dict.fromkeys(ANSWERS, "")} for i, r in enumerate(sample, 1)],
              ["no", "insurer", "rule_name", "products", "rule_text", *ANSWERS])
    write_csv(KEY, [{"no": i, "rule_id": r["rule_id"], "page": r["page"], "insurer_mark": r["prerequisite_mark"]} for i, r in enumerate(sample, 1)],
              ["no", "rule_id", "page", "insurer_mark"])
    write_csv(RESULTS / "rules_to_check_summary.csv", [
        {"what": "rules with a mark in all documents", "number": sum(len(g) for g in same.values())},
        {"what": "different rule texts", "number": len(same)},
        {"what": "rule texts that insurers mark differently, left out of the sample", "number": len(both)},
        {"what": "rule texts to choose from, marked yes", "number": sum(r["prerequisite_mark"] == "yes" for r in pool)},
        {"what": "rule texts to choose from, marked no", "number": sum(r["prerequisite_mark"] == "no" for r in pool)},
        {"what": "rules in the sample", "number": len(sample)}], ["what", "number"])
    if any(re.search(r"therapy\s+required(?!\s+medical)|require\s+use\s+of\s+a\s+prerequisite", r["rule_text"], re.I) for r in read_csv(CHECK)):
        raise SystemExit("the mark of the insurer is still visible in the sample")
    print("sample saved,", len(sample), "rules")


if __name__ == "__main__":
    main()
