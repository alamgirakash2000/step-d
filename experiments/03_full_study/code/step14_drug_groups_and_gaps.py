"""Step 14. Details for the letter and its supplement, added after the main results were known.

1. The second check by drug group. The 260 entries were drawn for all drugs together, so inside cancer drugs and other drugs every entry
   is weighted again: covered codes of its list divided by covered codes of the group in this list. The formula is the one of step 12.
2. The same numbers for all drugs when a rule and drug drawn twice is drawn again as one unit, to see if the repeats change the intervals.
3. Codes with prior authorization that match no single rule, and how much they could add to the main number at most.
4. The lists that are not in the main count, compared with the 43 lists by two columns of the Medicare file.
5. The mistakes of the language model in the test of 300 rules.
"""
import random
from collections import Counter, defaultdict

from common import RAW, RESULTS, read_csv, read_table_in_zip, write_csv
from step11_final_numbers import READING, weights
from step12_second_check import CHECK, DRAWS, MEASURES, read
from step8_check_of_rules import answers

SEED, ALL_PEOPLE = 20261229, 48520547
GROUPS = {"all drugs": None, "cancer drugs": "cancer", "other drugs": "other"}


def fill(formulary_id):
    return formulary_id.zfill(8)


def company_parts(rows):
    """For each parent company: people, flag, entries marked yes and entries marked no, each times people."""
    c = defaultdict(lambda: [0.0, 0.0, 0.0, 0.0])
    for r in rows:
        w, x = r["people"] / r["covered"], c[r["company"]]
        x[0] += r["people"]
        x[1] += w * r["flag"]
        for (mark, _), n in r["texts"].items():
            x[2 if mark == "yes" else 3] += w * n
    return list(c.values())


def drawn(kind, covered, one_unit=False):
    """The drawn entries of one drug group as (weight, answers). `one_unit` keeps an entry drawn twice together."""
    cancer = {r["rxcui"]: r["cancer_drug"] for r in read_csv(RESULTS / "drug_classes.csv")}
    settled, out = {int(r["no"]): r for r in read(CHECK / "settled_answers.csv")}, {"yes": [], "no": []}
    for k in read(CHECK / "key_do_not_open_before_both_finished.csv"):
        if kind and cancer.get(k["rxcui"]) != {"cancer": "yes", "other": "no"}[kind]:
            continue
        a, f, hits = settled[int(k["no"])], fill(k["list"]), int(k["hits"])
        ask, every, more = a["different_drug_first"] == "YES", a["all_or_some"] == "ALL", a["more_than_label"] == "MORE"
        entry = {"ask": ask, "more": ask and more, "all": ask and every, "both": ask and every and more}
        w = covered[None][f] / covered[kind][f]
        out[k["mark"]] += [(hits * w, entry)] if one_unit else [(w, entry)] * hits
    return out


def estimate(companies, sample, measure):
    """Flag, share and difference with 95% intervals. The draws take the companies and the entries again."""
    entries = {m: [(w, e[measure]) for w, e in sample[m]] for m in sample}

    def part(v):
        return sum(w for w, a in v if a) / sum(w for w, _ in v)

    def number(cs, yes, no):
        people = sum(x[0] for x in cs)
        return 100 * sum(x[1] for x in cs) / people, 100 * sum(x[2] * yes + x[3] * no for x in cs) / people

    flag, extra = number(companies, part(entries["yes"]), part(entries["no"]))
    rnd, a, b = random.Random(SEED), [], []
    for _ in range(DRAWS):
        f, e = number(rnd.choices(companies, k=len(companies)), *(part(rnd.choices(entries[m], k=len(entries[m]))) for m in ("yes", "no")))
        a.append(f + e), b.append(e)
    a.sort(), b.sort()
    low, high = int(0.025 * DRAWS), int(0.975 * DRAWS) - 1
    return {"entries_marked_yes": len(entries["yes"]), "of_them_yes": sum(x for _, x in entries["yes"]), "entries_marked_no": len(entries["no"]), "of_them_yes_in_no": sum(x for _, x in entries["no"]),
            "flag_alone": round(flag, 2), "value": round(flag + extra, 1), "low": round(a[low], 1), "high": round(a[high], 1),
            "difference": round(extra, 1), "difference_low": round(b[low], 1), "difference_high": round(b[high], 1)}


def by_drug_group():
    lists = {fill(r["formulary_id"]): r for r in read_csv(RESULTS / "lists.csv")}
    order = sorted({fill(r["formulary_id"]) for r in read_csv(RESULTS / "main_count_by_list.csv")} | {f for f, r in lists.items() if r["insurer"] == "Humana" and not r["same_drug_list_as"]})
    rows = {kind: weights(kind)[0] for kind in GROUPS.values()}
    covered = {kind: {f: r["covered"] for f, r in zip(order, rows[kind])} for kind in rows}
    main43 = {kind: company_parts([r for r in rows[kind] if "Humana" not in r["company"]]) for kind in rows}
    out = [{"drugs": name, "entry_drawn_twice": "counts twice", "only_rules_that": text, **estimate(main43[kind], drawn(kind, covered), m)} for name, kind in GROUPS.items() for m, text in MEASURES.items()]
    out += [{"drugs": "all drugs", "entry_drawn_twice": "one unit", "only_rules_that": text, **estimate(main43[None], drawn(None, covered, True), m)} for m, text in MEASURES.items()]
    write_csv(RESULTS / "second_check_by_drug_group.csv", out, list(out[0]))
    return out, dict(zip(order, rows[None]))


def gaps(rows):
    main43 = {fill(r["formulary_id"]): int(r["enrollment"]) for r in read_csv(RESULTS / "main_count_by_list.csv")}
    people, match = sum(main43.values()), [r for r in read_csv(RESULTS / "match_by_list.csv") if fill(r["formulary_id"]) in main43]
    with_pa, one = (sum(int(r[k]) for r in match) for k in ("codes_without_part_b_or_d", "matched_without_part_b_or_d"))
    at_most = 100 * sum(main43[fill(r["formulary_id"])] * (int(r["codes_without_part_b_or_d"]) - int(r["matched_without_part_b_or_d"])) / rows[fill(r["formulary_id"])]["covered"] for r in match) / people
    stated = 100 * sum(people_here * (rows[f]["flag"] + sum(n for (mark, _), n in rows[f]["texts"].items() if mark == "yes")) / rows[f]["covered"] for f, people_here in main43.items()) / people
    out = [("43 lists: codes with prior authorization", with_pa), ("43 lists: of them, no single rule found", with_pa - one), ("43 lists: no single rule found in %", round(100 * (with_pa - one) / with_pa, 1)),
           ("43 lists: points that these codes could add to the main number at most", round(at_most, 2)),
           ("43 lists: main number in % if all of them asked for a different drug first", round(stated + at_most, 1))]
    left, missing = read_csv(RESULTS / "lists_not_in_main_count.csv"), read_csv(RESULTS / "to_download_by_hand.csv")
    groups = {"43 lists": main43,
              "Humana": {fill(r["formulary_id"]): int(r["enrollment"]) for r in left if r["insurer"] == "Humana"},
              "lists without a mark, not Humana": {fill(r["formulary_id"]): int(r["enrollment"]) for r in left if r["insurer"] != "Humana" and "no yes or no" in r["why"]},
              "lists without a document": {fill(r["formulary_id"]): int(r["people"]) for r in missing}}
    codes, folder = defaultdict(lambda: defaultdict(set)), RAW / "plan_file" / read_csv(RESULTS / "lists.csv")[0]["plan_file_date"]
    for r in read_table_in_zip(next(folder.glob("basic*.zip")), "|"):
        f = fill(r["FORMULARY_ID"])
        codes["covered"][f].add(r["RXCUI"])
        for name, column in (("flag", "STEP_THERAPY_YN"), ("prior authorization", "PRIOR_AUTHORIZATION_YN")):
            if r[column] == "Y":
                codes[name][f].add(r["RXCUI"])
    for name, g in groups.items():
        total = sum(g.values())
        out += [(f"{name}: number of lists", len(g)), (f"{name}: people in %", round(100 * total / ALL_PEOPLE, 1))]
        out += [(f"{name}: codes with {c} in %, weighted by people", round(100 * sum(n * len(codes[c][f]) / len(codes["covered"][f]) for f, n in g.items()) / total, 2)) for c in ("flag", "prior authorization")]
    six = [r for r in read_csv(RESULTS / "match_by_list.csv") if r["insurer"] == "Humana"]
    humana = [float(r["share_matched_without_part_b_or_d"]) for r in six]
    average = sum(int(r["enrollment"]) * (100 - x) for r, x in zip(six, humana)) / sum(int(r["enrollment"]) for r in six)
    return out + [("Humana: codes with prior authorization and no single rule found, lowest and highest list in %", f"{100 - max(humana):.1f} and {100 - min(humana):.1f}"),
                  ("Humana: the same in %, weighted by people", round(average, 1))]


def model_mistakes():
    ripha, alamgir, done = (answers(f) for f in ("answers_ripha_as_given.csv", "answers_alamgir_as_given.csv", "settled.csv"))
    count = Counter()
    for r in read_csv(READING / "ai" / "test_answers.csv"):
        i = int(r["no"])
        people = (ripha[i] if ripha[i] == alamgir[i] else done[i])[0] == "YES"
        model = (r["reading_a"] if r["reading_a"] == r["reading_b"] else r["reading_c"]) == "YES"
        count[people, model] += 1
    pool = {r["what"]: int(r["number"]) for r in read_csv(RESULTS / "rules_to_check_summary.csv")}
    return [("test of the language model: different rule texts to draw from", pool["rule texts to choose from, marked yes"] + pool["rule texts to choose from, marked no"]),
            ("test of the language model: people YES, model not YES", count[True, False]), ("test of the language model: people not YES, model YES", count[False, True])]


def main():
    groups, rows = by_drug_group()
    for r in groups:
        print(r)
    out = gaps(rows) + model_mistakes()
    write_csv(RESULTS / "gaps_and_mistakes.csv", [{"what": a, "value": b} for a, b in out], ["what", "value"])
    for r in out:
        print(*r, sep=" | ")


if __name__ == "__main__":
    main()
