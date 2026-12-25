"""Step 12, second part. The second check by people: 233 rules read by Ripha and Alamgir, each alone, and the final numbers from it.

The formula was written in PROTOCOL.md before the rules were drawn.
Share = flag + (weight of all entries marked yes) x (part of the 200 with YES) + (weight of all entries marked no) x (part of the 60 with YES).
The same with ALL, with MORE, and with ALL and MORE. NOT SURE counts as NO in question 1 and as SAME in question 3.
The 95% interval draws the parent companies again and the two samples again.
"""
import csv
import random
from collections import Counter, defaultdict
from common import RESULTS, read_csv, write_csv
from step11_final_numbers import READING, known_answers, weights
from step6_rules_to_check import text_key

CHECK = READING / "second_check"
DRAWS, SEED = 10000, 20261228
MEASURES = {"ask": "ask for a different drug first", "more": "ask for more than the FDA label", "all": "cover all uses named in the rule", "both": "cover all uses and ask for more than the label"}


def read(path):
    with open(path, encoding="utf-8-sig", newline="") as h:
        return list(csv.DictReader(h))


def entries(answers):
    """The 200 and the 60 drawn entries, each with its four answers. A rule and drug drawn twice counts twice."""
    out = {"yes": [], "no": []}
    for k in read(CHECK / "key_do_not_open_before_both_finished.csv"):
        a = answers[int(k["no"])]
        ask, every, more = a["different_drug_first"] == "YES", a["all_or_some"] == "ALL", a["more_than_label"] == "MORE"
        out[k["mark"]] += [{"ask": ask, "more": ask and more, "all": ask and every, "both": ask and every and more}] * int(k["hits"])
    assert (len(out["yes"]), len(out["no"])) == (200, 60)
    return out


def company_weights():
    """For each parent company of the 43 lists: people, flag, entries marked yes and entries marked no, each times people."""
    c = defaultdict(lambda: [0.0, 0.0, 0.0, 0.0])
    for r in weights()[0]:
        if "Humana" in r["company"]:
            continue
        w, x = r["people"] / r["covered"], c[r["company"]]
        x[0] += r["people"]
        x[1] += w * r["flag"]
        for (mark, _), n in r["texts"].items():
            x[2 if mark == "yes" else 3] += w * n
    return list(c.values())


def estimate(sample, companies, measure, seed=SEED):
    yes, no = ([e[measure] for e in sample[m]] for m in ("yes", "no"))

    def number(cs, py, pn):
        people = sum(x[0] for x in cs)
        return 100 * sum(x[1] for x in cs) / people, 100 * sum(x[2] * py + x[3] * pn for x in cs) / people

    flag, extra = number(companies, sum(yes) / 200, sum(no) / 60)
    rnd, a, b = random.Random(seed), [], []
    for _ in range(DRAWS):
        f, e = number(rnd.choices(companies, k=len(companies)), sum(rnd.choices(yes, k=200)) / 200, sum(rnd.choices(no, k=60)) / 60)
        a.append(f + e), b.append(e)
    a.sort(), b.sort()
    low, high = int(0.025 * DRAWS), int(0.975 * DRAWS) - 1
    return {"only_rules_that": MEASURES[measure], "yes_of_200_marked_yes": sum(yes), "yes_of_60_marked_no": sum(no), "flag_alone": round(flag, 2), "value": round(flag + extra, 1), "low": round(a[low], 1), "high": round(a[high], 1),
            "difference": round(extra, 1), "difference_low": round(b[low], 1), "difference_high": round(b[high], 1)}


def agreement():
    """How often the two people gave the same answer, before they talked, and how often AI gave the answer of the people."""
    a, b = ([r for r in read(CHECK / f"answers_{who}_as_given.csv")] for who in ("ripha", "alamgir"))

    def same(question, pairs):
        n = len(pairs)
        observed = sum(x == y for x, y in pairs) / n
        first, second = Counter(x for x, _ in pairs), Counter(y for _, y in pairs)
        chance = sum(first[k] * second[k] for k in first) / n ** 2
        return {"what": question, "rules": n, "same": round(observed * n), "percent": round(100 * observed, 1), "kappa": round((observed - chance) / (1 - chance), 2)}

    yes = [(x, y) for x, y in zip(a, b) if x["different_drug_first"] == y["different_drug_first"] == "YES"]
    out = [same("two people: different drug first", [(x["different_drug_first"], y["different_drug_first"]) for x, y in zip(a, b)]),
           same("two people: all uses or some, both said YES", [(x["all_or_some"], y["all_or_some"]) for x, y in yes]),
           same("two people: more than the label, both said YES", [(x["more_than_label"], y["more_than_label"]) for x, y in yes])]
    rules = {r["rule_id"]: r for r in read_csv(RESULTS / "rules.csv")}
    known, _, by_people = known_answers(rules)
    key = {int(k["no"]): (k["mark"], text_key(rules[k["rule_id"]])) for k in read(CHECK / "key_do_not_open_before_both_finished.csv")}
    settled = {int(r["no"]): r for r in read(CHECK / "settled_answers.csv")}
    both = [(known[k], settled[n]) for n, k in key.items() if k in known and k not in by_people]
    for name, m, f in (("different drug first", "ask", lambda r: r["different_drug_first"] == "YES"), ("more than the label", "more", lambda r: r["more_than_label"] == "MORE"),
                       ("all uses", "all", lambda r: r["all_or_some"] == "ALL")):
        out.append(same(f"AI and people: {name}", [(x[m], f(r)) for x, r in both]))
    return out


def main():
    companies = company_weights()
    people = sum(x[0] for x in companies)
    print(len(companies), "companies", int(people), "people; weights", *(round(100 * sum(x[i] for x in companies) / people, 2) for i in (1, 2, 3)))
    sample = entries({int(r["no"]): r for r in read(CHECK / "settled_answers.csv")})
    out = [estimate(sample, companies, m) for m in MEASURES]
    write_csv(RESULTS / "second_check_numbers.csv", out, list(out[0]))
    for r in out:
        print(r)
    out = agreement()
    write_csv(RESULTS / "second_check_agreement.csv", out, list(out[0]))
    for r in out:
        print(r)


if __name__ == "__main__":
    main()
