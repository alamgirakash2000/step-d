"""Step 12, first part. Draw the sample for the second check by people.

One entry is one covered drug code in one list that matches exactly one rule and has no flag. An entry is drawn in proportion to its weight
in the main number: enrolled people of the list divided by its covered codes. 200 entries come from rules marked yes and 60 from rules marked no.
The same rule text and product drawn twice is read once and counts twice (hits).
The script draws the sample again and compares it with the one that Ripha and I read.
"""
import csv
from collections import defaultdict

import numpy as np
from common import RAW, RESULTS, read_csv, read_table_in_zip
from matching_rules import NO_RULE_B_OR_D
from step11_final_numbers import READING
from step4_match import PART_B_OR_D
from step6_rules_to_check import text_key

SEED, SIZE = 20261227, {"yes": 200, "no": 60}
KEY = READING / "second_check" / "key_do_not_open_before_both_finished.csv"


def entries():
    """All entries of the 43 lists with their weight."""
    lists = {r["formulary_id"].zfill(8): r for r in read_csv(RESULTS / "lists.csv")}
    use = {r["formulary_id"].zfill(8) for r in read_csv(RESULTS / "main_count_by_list.csv")}
    covered, flag, out = defaultdict(set), defaultdict(set), defaultdict(set)
    folder = RAW / "plan_file" / next(iter(lists.values()))["plan_file_date"]
    for r in read_table_in_zip(next(folder.glob("basic*.zip")), "|"):
        f = r["FORMULARY_ID"].zfill(8)
        if f in use:
            covered[f].add(r["RXCUI"])
            if r["STEP_THERAPY_YN"] == "Y":
                flag[f].add(r["RXCUI"])
    rules = {r["rule_id"]: r for r in read_csv(RESULTS / "rules.csv")}
    group = {k for k, r in rules.items() if r["rule_type"] == "prior authorization" and PART_B_OR_D.search(r["rule_text"])}
    matches = read_csv(RESULTS / "matches.csv")
    printed = {m["rxcui"] for m in matches if m["reason"] == NO_RULE_B_OR_D}
    keep = []
    for m in matches:
        f = m["formulary_id"].zfill(8)
        if f not in use:
            continue
        if (m["outcome"] == "one rule" and m["rule_id"] in group) or m["reason"] == NO_RULE_B_OR_D or (m["outcome"] == "no rule" and m["rxcui"] in printed):
            out[f].add(m["rxcui"])
        elif m["outcome"] == "one rule" and m["rxcui"] not in flag[f]:
            keep.append((f, m))
    people = sum(int(lists[f]["enrollment"]) for f in use)
    rows = [{"mark": "yes" if m["prerequisite_mark"] == "yes" else "no", "list": f, "rxcui": m["rxcui"], "rule_id": m["rule_id"],
             "text": text_key(rules[m["rule_id"]]), "product": m["brand"] or m["ingredients"],
             "weight": 100 * int(lists[f]["enrollment"]) / people / len(covered[f] - out[f])} for f, m in keep]
    return sorted(rows, key=lambda r: (r["mark"], r["list"], r["rule_id"], r["rxcui"]))


def draw(rows, size):
    """Systematic draw in proportion to the weight."""
    ends = np.cumsum([r["weight"] for r in rows])
    step = ends[-1] / size
    start = np.random.default_rng(SEED).uniform(0, step)
    return [rows[i] for i in np.searchsorted(ends, start + step * np.arange(size))]


def main():
    rows, drawn = entries(), {}
    for mark, size in SIZE.items():
        for r in draw([x for x in rows if x["mark"] == mark], size):
            first = drawn.setdefault((mark, r["text"], r["product"]), {**r, "hits": 0})
            first["hits"] += 1
    mine = sorted((r["mark"], r["list"], r["rxcui"], r["rule_id"], r["hits"]) for r in drawn.values())
    with open(KEY, encoding="utf-8-sig", newline="") as h:
        read = sorted((r["mark"], r["list"].zfill(8), r["rxcui"], r["rule_id"], int(r["hits"])) for r in csv.DictReader(h))
    print(len(rows), "entries,", len(mine), "different rules drawn, the same as the sample that was read:", mine == read)


if __name__ == "__main__":
    main()
