"""Step 11. The corrected main number, with every rule text weighted by the drug codes and people that it covers.

It replaces the correction of step 8, which gave every checked rule the same weight (see Changes in PROTOCOL.md).
Weight of a text in a list = covered codes of the list that match this text and have no flag / all covered codes of the list. The main
number is the flag share plus the weights of all texts that really ask for a different drug first, averaged by enrolled people.
 - Texts read by people: the final answer of the two people.
 - Texts with the largest weights (reading/weighted/): one AI reading.
 - All other texts: the weighted share in the random sample of 150 texts marked yes and 150 marked no.
The 95% interval draws the parent companies again and the random sample again. Humana has no marks, and all its texts were read by AI.
"""
import json
import random
from collections import defaultdict
from common import RAW, RESULTS, read_csv, read_table_in_zip, write_csv
from matching_rules import NO_RULE_B_OR_D
from step4_match import PART_B_OR_D
from step6_rules_to_check import text_key
from step8_check_of_rules import DRAWS, READING, SEED, answers

W = READING / "weighted"
MEASURES = {"ask": "ask for a different drug first", "more": "ask for more than the FDA label", "all": "cover all uses of the drug", "both": "cover all uses and ask for more than the label"}


def settled(r):
    return r["reading_a"] if r["reading_a"] == r["reading_b"] else r["reading_c"]


def known_answers(rules):
    """What is known for each text: {(mark, text): {measure: True or False}}, for people and AI, and the texts of the random sample."""
    ripha, alamgir, done = (answers(f) for f in ("answers_ripha_as_given.csv", "answers_alamgir_as_given.csv", "settled.csv"))
    label = {int(r["no"]): settled(r) in ("B", "C") for r in read_csv(READING / "label" / "label_answers.csv")}
    known, sample = {}, {"yes": [], "no": []}
    for r in read_csv(RESULTS / "rules_to_check_key.csv"):
        i = int(r["no"])
        first, uses = ripha[i] if ripha[i] == alamgir[i] else done[i]
        ask, more = first == "YES", label.get(i, False)
        key = (r["insurer_mark"], text_key(rules[r["rule_id"]]))
        known[key] = {"ask": ask, "all": ask and uses == "ALL", "more": ask and more, "both": ask and uses == "ALL" and more}
        sample[r["insurer_mark"]].append(key)
    people = set(known)
    for mark in ("yes", "no"):
        got = {r["id"]: r for r in read_csv(W / f"answers_{mark}.csv")}
        for r in read_csv(W / f"rules_{mark}.csv"):
            key = (mark, text_key(rules[r["rule_id"]]))
            if key in people:
                continue
            a = got[r["id"]]
            ask, more = a["first"] == "YES", a.get("cat", "") in ("B", "C")
            known[key] = {"ask": ask, "all": ask and a["uses"] == "ALL", "more": ask and more, "both": ask and a["uses"] == "ALL" and more}
    return known, sample, people


def weights(kind=None):
    """For each list: company, people, covered codes, flag codes, and codes by text. `kind` keeps only cancer drugs or only other drugs."""
    lists = {r["formulary_id"].zfill(8): r for r in read_csv(RESULTS / "lists.csv")}
    use = {r["formulary_id"].zfill(8) for r in read_csv(RESULTS / "main_count_by_list.csv")}
    use |= {f for f, r in lists.items() if r["insurer"] == "Humana" and not r["same_drug_list_as"]}
    cancer = {r["rxcui"]: r["cancer_drug"] for r in read_csv(RESULTS / "drug_classes.csv")}
    keep = (lambda c: True) if kind is None else (lambda c: cancer.get(c) == {"cancer": "yes", "other": "no"}[kind])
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
    texts = defaultdict(lambda: defaultdict(int))
    left = []
    for m in matches:
        f = m["formulary_id"].zfill(8)
        if f not in use:
            continue
        if (m["outcome"] == "one rule" and m["rule_id"] in group) or m["reason"] == NO_RULE_B_OR_D or (m["outcome"] == "no rule" and m["rxcui"] in printed):
            out[f].add(m["rxcui"])
        elif m["outcome"] == "one rule" and m["rxcui"] not in flag[f] and keep(m["rxcui"]):
            left.append((f, m))
    for f, m in left:
        humana = lists[f]["insurer"] == "Humana"
        key = ("humana", m["rule_id"]) if humana else ("yes" if m["prerequisite_mark"] == "yes" else "no", text_key(rules[m["rule_id"]]))
        texts[f][key] += 1
    rows = []
    for f in sorted(use):
        c = {x for x in covered[f] - out[f] if keep(x)}
        rows.append({"company": lists[f]["parent_company"], "people": int(lists[f]["enrollment"]), "covered": len(c), "flag": len(c & flag[f]), "texts": dict(texts[f])})
    return rows, rules


def estimate(rows, known, sample, measure, seed=SEED):
    """The number, its interval, the difference from the flag with its interval, and the part of the weight that was read."""
    total = defaultdict(float)
    for r in rows:
        for k, n in r["texts"].items():
            total[k] += r["people"] * n / r["covered"]
    rest = {m: [(total[k], known[k][measure]) for k in sample[m] if k not in FIRM and total.get(k)] for m in sample}
    prepared = defaultdict(lambda: [0.0, 0.0, 0.0, {"yes": 0.0, "no": 0.0}])
    read = every = 0.0
    for r in rows:
        c, w = prepared[r["company"]], r["people"] / r["covered"]
        c[0] += r["people"]
        c[1] += w * r["flag"]
        for k, n in r["texts"].items():
            every += w * n
            if k in FIRM or k in known:
                read += w * n
                c[2] += w * n * known[k][measure]
            else:
                c[3][k[0]] += w * n
    companies = list(prepared.values())

    def share(s):
        t = sum(w for w, _ in s)
        return sum(w for w, a in s if a) / t if t else 0.0

    def number(cs, p):
        people = sum(c[0] for c in cs)
        extra = sum(c[2] + p["yes"] * c[3]["yes"] + p["no"] * c[3]["no"] for c in cs)
        return 100 * (sum(c[1] for c in cs) + extra) / people, 100 * extra / people

    value, difference = number(companies, {m: share(rest[m]) for m in rest})
    rnd, a, b = random.Random(seed), [], []
    for _ in range(DRAWS):
        p = {m: share(rnd.choices(rest[m], k=len(rest[m]))) if rest[m] else 0.0 for m in rest}
        x, y = number(rnd.choices(companies, k=len(companies)), p)
        a.append(x), b.append(y)
    a.sort(), b.sort()
    low, high = int(0.025 * DRAWS), int(0.975 * DRAWS) - 1
    flag = 100 * sum(c[1] for c in companies) / sum(c[0] for c in companies)
    return {"lists": len(rows), "companies": len(companies), "people": sum(r["people"] for r in rows), "flag_alone": round(flag, 2), "value": round(value, 1), "low": round(a[low], 1), "high": round(a[high], 1),
            "difference": round(difference, 1), "difference_low": round(b[low], 1), "difference_high": round(b[high], 1), "weight_read_in_percent": round(100 * read / every, 1)}


def main():
    global FIRM
    rows, rules = weights()
    known, sample, people = known_answers(rules)
    FIRM = {k for k in known if k not in people} | {(m, text_key(rules[r["rule_id"]])) for m in ("yes", "no") for r in read_csv(W / f"rules_{m}.csv")}
    ids = json.loads((READING / "ai" / "humana_rule_ids.json").read_text(encoding="utf-8"))
    for r in read_csv(READING / "ai" / "humana_answers.csv"):
        first, uses = (r["reading_a"], r["uses_a"]) if r["reading_a"] == r["reading_b"] else (r["reading_c"], r["uses_c"])
        for rule in ids[r["text_id"]]:
            known[("humana", rule)] = {"ask": first == "YES", "all": first == "YES" and uses == "ALL"}
            FIRM.add(("humana", rule))
    out = []
    for kind, name in ((None, "all drugs"), ("other", "other drugs"), ("cancer", "cancer drugs")):
        r = rows if kind is None else weights(kind)[0]
        main43 = [x for x in r if "Humana" not in x["company"]]
        for m, text in MEASURES.items():
            out.append({"drugs": name, "lists_used": "43 lists", "only_rules_that": text, **estimate(main43, known, sample, m)})
        for m in ("ask", "all"):
            out.append({"drugs": name, "lists_used": "43 lists and Humana", "only_rules_that": MEASURES[m], **estimate(r, known, sample, m)})
    write_csv(RESULTS / "final_numbers.csv", out, list(out[0]))
    for r in out:
        print(f"{r['drugs']:12} | {r['lists_used']:20} | {r['only_rules_that']:48} | flag {r['flag_alone']} | {r['value']} ({r['low']} to {r['high']}) | difference {r['difference']} ({r['difference_low']} to {r['difference_high']}) | read {r['weight_read_in_percent']}%")


if __name__ == "__main__":
    main()
