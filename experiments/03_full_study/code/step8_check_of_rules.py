"""Step 8. The check of 300 rules: agreement of the two readers, and the main number after correction.

Input in reading/: answers_ripha_as_given.csv and answers_alamgir_as_given.csv (never changed after the reading), and settled.csv
(no, different_drug_first, all_or_some) with one final answer for each rule where the two readers differed.
Agreement is always counted on the answers as given. NOT SURE counts as not asking for an earlier drug.

Corrected share of a list = (codes with the flag + p x codes marked yes + q x codes marked no) / covered codes, where p is the share of
the 150 sampled yes rules, and q the share of the 150 sampled no rules, that really ask for a different earlier drug. The average is
weighted by enrolled people. The 95% interval draws the parent companies again, and the 150 yes and the 150 no rules again.
"""
import random
from collections import Counter, defaultdict
from common import RESULTS, read_csv, write_csv
from matching_rules import NO_RULE_B_OR_D
from step4_match import PART_B_OR_D

READING = RESULTS.parent / "reading"
SEED, DRAWS = 20261225, 10000


def answers(name):
    return {int(r["no"]): (r["different_drug_first"], r["all_or_some"]) for r in read_csv(READING / name)}


def kappa(pairs):
    n, seen = len(pairs), sum(x == y for x, y in pairs) / len(pairs)
    one, two = Counter(x for x, _ in pairs), Counter(y for _, y in pairs)
    chance = sum(one[k] * two[k] for k in one) / n ** 2
    return seen, (seen - chance) / (1 - chance)


def codes_by_list():
    """For each list of the main count: company, people, covered codes, codes with the flag, codes marked yes, codes marked no."""
    lists = {r["formulary_id"].zfill(8): r for r in read_csv(RESULTS / "main_count_by_list.csv")}
    group = {r["rule_id"] for r in read_csv(RESULTS / "rules.csv") if r["rule_type"] == "prior authorization" and PART_B_OR_D.search(r["rule_text"])}
    matches = read_csv(RESULTS / "matches.csv")
    printed = {m["rxcui"] for m in matches if m["reason"] == NO_RULE_B_OR_D}
    flag = {(r["formulary_id"].zfill(8), r["rxcui"]) for r in read_csv(RESULTS / "step_therapy_codes.csv")}
    marked = defaultdict(Counter)
    for m in matches:
        f = m["formulary_id"].zfill(8)
        left_out = (m["outcome"] == "one rule" and m["rule_id"] in group) or m["reason"] == NO_RULE_B_OR_D or (m["outcome"] == "no rule" and m["rxcui"] in printed)
        if f in lists and (f, m["rxcui"]) not in flag and not left_out and m["outcome"] == "one rule":
            marked[f][m["prerequisite_mark"]] += 1
    rows = [(r["parent_company"], int(r["enrollment"]), int(r["covered_codes"]), int(r["flag_alone"]), marked[f]["yes"], marked[f]["no"]) for f, r in lists.items()]
    if any(int(r["flag_or_insurer_rule"]) != row[3] + row[4] for r, row in zip(lists.values(), rows)):
        raise SystemExit("the codes do not add up to the main count")
    return rows


def main_number(rows, p, q):
    return 100 * sum(w * (f + p * y + q * n) / c for _, w, c, f, y, n in rows) / sum(r[1] for r in rows)


def main():
    ripha, alamgir = answers("answers_ripha_as_given.csv"), answers("answers_alamgir_as_given.csv")
    mark = {int(r["no"]): r["insurer_mark"] for r in read_csv(RESULTS / "rules_to_check_key.csv")}
    done = answers("settled.csv") if (READING / "settled.csv").exists() else {}
    agree, k = kappa([(ripha[i][0], alamgir[i][0]) for i in mark])
    both = [i for i in mark if ripha[i][0] == alamgir[i][0] == "YES"]
    agree2, k2 = kappa([(ripha[i][1], alamgir[i][1]) for i in both])
    final = {i: ripha[i] if ripha[i] == alamgir[i] else done.get(i) for i in mark}
    still_open = [i for i in mark if final[i] is None]
    rows = codes_by_list()
    companies = defaultdict(list)
    for r in rows:
        companies[r[0]].append(r)
    companies = list(companies.values())

    def corrected(asks):
        yes, no = [asks[i] for i in mark if mark[i] == "yes"], [asks[i] for i in mark if mark[i] == "no"]
        rnd, draws = random.Random(SEED), []
        for _ in range(DRAWS):
            p, q = sum(rnd.choices(yes, k=len(yes))) / len(yes), sum(rnd.choices(no, k=len(no))) / len(no)
            draws.append(main_number([r for c in rnd.choices(companies, k=len(companies)) for r in c], p, q))
        draws.sort()
        value = main_number(rows, sum(yes) / len(yes), sum(no) / len(no))
        return sum(yes), sum(no), round(value, 1), round(draws[int(0.025 * DRAWS)], 1), round(draws[int(0.975 * DRAWS) - 1], 1)

    one_yes = {i: "YES" in (ripha[i][0], alamgir[i][0]) for i in mark}
    both_yes = {i: ripha[i][0] == alamgir[i][0] == "YES" for i in mark}
    versions = [("only rules that both readers marked YES", both_yes), ("rules that at least one reader marked YES", one_yes)]
    if not still_open:
        versions.insert(0, ("final answers", {i: final[i][0] == "YES" for i in mark}))
    out = [{"what": "rules read by both", "value": len(mark)}, {"what": "same answer: YES, NO or NOT SURE", "value": sum(ripha[i][0] == alamgir[i][0] for i in mark)},
           {"what": "agreement in %", "value": round(100 * agree, 1)}, {"what": "kappa", "value": round(k, 2)},
           {"what": "both YES", "value": len(both)}, {"what": "both YES, same ALL or SOME", "value": sum(ripha[i][1] == alamgir[i][1] for i in both)},
           {"what": "kappa for ALL or SOME", "value": round(k2, 2)}, {"what": "rows still to settle", "value": len(still_open)},
           {"what": "main number as marked by the insurer", "value": round(main_number(rows, 1, 0), 1)}]
    for name, asks in versions:
        y, n, value, low, high = corrected(asks)
        out += [{"what": f"{name}: of 150 marked yes, really ask", "value": y}, {"what": f"{name}: of 150 marked no, really ask", "value": n},
                {"what": f"{name}: main number after correction (95% interval)", "value": f"{value} ({low} to {high})"}]
    if not still_open:
        kinds = Counter(final[i][1] for i in mark if final[i][0] == "YES")
        out += [{"what": "final YES, all uses", "value": kinds["ALL"]}, {"what": "final YES, some uses", "value": kinds["SOME"]}]
    write_csv(RESULTS / "check_of_300_rules.csv", out, ["what", "value"])
    for r in out:
        print(r["what"], "|", r["value"])


if __name__ == "__main__":
    main()
