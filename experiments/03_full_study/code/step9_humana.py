"""Step 9. The AI reading of the Humana rules, as fixed in PROTOCOL.md: first the test on the 300 rules checked by people, then Humana.

Humana prints no yes/no mark, so its rules have to be read. Input in reading/ai/: test_answers.csv and humana_answers.csv, each with two
separate AI readings and a third reading where the two differ. An AI answer is right when it and the final answer of the two people are
both YES or both not YES. If fewer than 90% are right, Humana is left out.

Corrected share of a Humana list = (codes with the flag + p x codes with an AI answer YES + q x codes with another AI answer) / covered
codes, where p is the share of the AI answers YES in the test, and q the share of the other AI answers, that people marked YES.
The other lists are corrected as in step 8. The 95% interval draws the companies, the 300 rules by insurer mark, and the test again.
"""
import json
import random
from collections import Counter, defaultdict
from common import RAW, RESULTS, read_csv, read_table_in_zip, write_csv
from matching_rules import NO_RULE_B_OR_D
from step4_match import PART_B_OR_D
from step8_check_of_rules import DRAWS, READING, SEED, answers, codes_by_list, kappa

AI = READING / "ai"
LOWEST = 90  # percent right in the test


def final_ai(row):
    """The answer of both readings, or of the third reading where the two differ."""
    return row["reading_a"] if row["reading_a"] == row["reading_b"] else row["reading_c"]


def humana_lists(ai):
    """For each Humana list: company, people, covered codes, codes with the flag, codes with AI answer YES, codes with another AI answer."""
    lists = {r["slug"]: r for r in read_csv(RESULTS / "lists.csv") if r["insurer"] == "Humana" and not r["same_drug_list_as"]}
    slug_of = {r["formulary_id"].zfill(8): s for s, r in lists.items()}
    covered, flag = defaultdict(set), defaultdict(set)
    folder = RAW / "plan_file" / next(iter(lists.values()))["plan_file_date"]
    for r in read_table_in_zip(next(folder.glob("basic*.zip")), "|"):
        s = slug_of.get(r["FORMULARY_ID"].zfill(8))
        if s:
            covered[s].add(r["RXCUI"])
            if r["STEP_THERAPY_YN"] == "Y":
                flag[s].add(r["RXCUI"])
    group = {r["rule_id"] for r in read_csv(RESULTS / "rules.csv") if r["rule_type"] == "prior authorization" and PART_B_OR_D.search(r["rule_text"])}
    matches = read_csv(RESULTS / "matches.csv")
    printed = {m["rxcui"] for m in matches if m["reason"] == NO_RULE_B_OR_D}
    out, asks = defaultdict(set), defaultdict(lambda: defaultdict(set))
    for m in matches:
        s = m["slug"]
        if s not in lists:
            continue
        if (m["outcome"] == "one rule" and m["rule_id"] in group) or m["reason"] == NO_RULE_B_OR_D or (m["outcome"] == "no rule" and m["rxcui"] in printed):
            out[s].add(m["rxcui"])
        elif m["outcome"] == "one rule":
            asks[s][ai[m["rule_id"]] == "YES"].add(m["rxcui"])
    rows = []
    for s, x in lists.items():
        keep = covered[s] - out[s]
        rows.append((x["parent_company"], int(x["enrollment"]), len(keep), len(keep & flag[s]),
                     len((asks[s][True] & keep) - flag[s]), len((asks[s][False] & keep) - flag[s]), x["formulary_id"]))
    return rows


def main():
    ripha, alamgir, done = (answers(f) for f in ("answers_ripha_as_given.csv", "answers_alamgir_as_given.csv", "settled.csv"))
    mark = {int(r["no"]): r["insurer_mark"] for r in read_csv(RESULTS / "rules_to_check_key.csv")}
    person = {i: (ripha[i] if ripha[i] == alamgir[i] else done[i])[0] == "YES" for i in mark}
    test = {int(r["no"]): r for r in read_csv(AI / "test_answers.csv")}
    ai_yes = {i: final_ai(test[i]) == "YES" for i in mark}
    right = sum(ai_yes[i] == person[i] for i in mark)
    same, k = kappa([(test[i]["reading_a"], test[i]["reading_b"]) for i in mark])
    out = [{"what": "test: rules", "value": len(mark)}, {"what": "test: right", "value": right}, {"what": "test: right in %", "value": round(100 * right / len(mark), 1)},
           {"what": "test: same answer of the two AI readings in %", "value": round(100 * same, 1)}, {"what": "test: kappa of the two AI readings", "value": round(k, 2)},
           {"what": "test: right among rules people marked YES", "value": f"{sum(ai_yes[i] for i in mark if person[i])} of {sum(person.values())}"},
           {"what": "test: right among the other rules", "value": f"{sum(not ai_yes[i] for i in mark if not person[i])} of {len(mark) - sum(person.values())}"},
           {"what": "test: passed", "value": "yes" if 100 * right / len(mark) >= LOWEST else "no"}]
    if 100 * right / len(mark) >= LOWEST and (AI / "humana_answers.csv").exists():
        texts = json.loads((AI / "humana_rule_ids.json").read_text(encoding="utf-8"))
        given = {r["text_id"]: final_ai(r) for r in read_csv(AI / "humana_answers.csv")}
        humana = humana_lists({rule: given[t] for t, rules in texts.items() for rule in rules})
        rows = codes_by_list()
        companies = defaultdict(list)
        for r in rows:
            companies[r[0]].append((r, "mark"))
        for r in humana:
            companies[r[0]].append((r, "ai"))
        companies = list(companies.values())

        def number(use, shares):
            return 100 * sum(r[1] * (r[3] + shares[kind][0] * r[4] + shares[kind][1] * r[5]) / r[2] for r, kind in use) / sum(r[1] for r, _ in use)

        def mean(x):
            return sum(x) / len(x)

        by_mark = {m: [i for i in mark if mark[i] == m] for m in ("yes", "no")}
        by_ai = {a: [i for i in mark if ai_yes[i] == a] for a in (True, False)}
        shares = {"mark": [mean([person[i] for i in by_mark[m]]) for m in ("yes", "no")], "ai": [mean([person[i] for i in by_ai[a]]) for a in (True, False)]}
        every = [r for c in companies for r in c]
        rnd, draws, only = random.Random(SEED), [], []
        for _ in range(DRAWS):
            sample = [i for m in ("yes", "no") for i in rnd.choices(by_mark[m], k=len(by_mark[m]))]
            now = {"mark": [mean([person[i] for i in sample if mark[i] == m]) for m in ("yes", "no")],
                   "ai": [mean([person[i] for i in sample if ai_yes[i] == a]) for a in (True, False)]}
            draws.append(number([r for c in rnd.choices(companies, k=len(companies)) for r in c], now))
            only.append(number([(r, "ai") for r in humana], now))
        draws.sort(), only.sort()
        low, high = int(0.025 * DRAWS), int(0.975 * DRAWS) - 1
        kinds = Counter(given.values())
        people = sum(r[1] for r, _ in every)
        out += [{"what": "AI answer YES in the test: share that people marked YES", "value": round(100 * shares["ai"][0], 1)},
                {"what": "other AI answers in the test: share that people marked YES", "value": round(100 * shares["ai"][1], 1)},
                {"what": "Humana: different texts read", "value": len(given)}, {"what": "Humana: texts YES, NO, NOT SURE", "value": f"{kinds['YES']}, {kinds['NO']}, {kinds['NOT SURE']}"},
                {"what": "Humana: lists and people", "value": f"{len(humana)} lists, {sum(r[1] for r in humana)} people"},
                {"what": "Humana: flag alone in %", "value": round(100 * sum(r[1] * r[3] / r[2] for r in humana) / sum(r[1] for r in humana), 2)},
                {"what": "Humana: with the rules, AI answers as given in %", "value": round(number([(r, "ai") for r in humana], {"ai": [1, 0]}), 1)},
                {"what": "Humana: with the rules, corrected in %", "value": f"{number([(r, 'ai') for r in humana], shares):.1f} ({only[low]:.1f} to {only[high]:.1f}, from the test alone)"},
                {"what": "all lists without Humana, corrected in %", "value": round(number([(r, "mark") for r in rows], shares), 1)},
                {"what": "all lists with Humana: lists, companies, people", "value": f"{len(every)} lists, {len(companies)} companies, {people} people"},
                {"what": "all lists with Humana: flag alone in %", "value": round(100 * sum(r[1] * r[3] / r[2] for r, _ in every) / people, 2)},
                {"what": "all lists with Humana, corrected in % (95% interval)", "value": f"{number(every, shares):.1f} ({draws[low]:.1f} to {draws[high]:.1f})"}]
        write_csv(RESULTS / "humana_by_list.csv", [dict(zip(("parent_company", "enrollment", "covered_codes", "flag_alone", "ai_yes", "ai_not_yes", "formulary_id"), r)) for r in humana],
                  ["formulary_id", "parent_company", "enrollment", "covered_codes", "flag_alone", "ai_yes", "ai_not_yes"])
    write_csv(RESULTS / "ai_reading_of_humana.csv", out, ["what", "value"])
    for r in out:
        print(r["what"], "|", r["value"])


if __name__ == "__main__":
    main()
