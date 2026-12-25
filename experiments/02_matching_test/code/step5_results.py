"""Step 5. Tables by list, causes of missing matches, the first look at the main result, and the sample for the hand check."""
import random, re
from collections import Counter, defaultdict
from scipy.stats import binomtest
from common import RESULTS, read_csv, write_csv
from matching_rules import NO_RULE_B_OR_D

SEED = 20261224
# Some documents print the Part B or D drugs as an ordinary rule group. The text of that rule says so.
PART_B_OR_D = re.compile(r"may be covered under (Medicare )?Part B or (Part )?D", re.I)


def share(part, whole):
    return round(100 * part / whole, 1) if whole else ""


def save(name, rows):
    write_csv(RESULTS / name, rows, list(rows[0]))


def main():
    lists, matches = read_csv(RESULTS / "lists.csv"), read_csv(RESULTS / "matches.csv")
    products, rules = read_csv(RESULTS / "products.csv"), {r["rule_id"]: r for r in read_csv(RESULTS / "rules.csv")}
    by = defaultdict(list)
    for m in matches:
        by[m["slug"]].append(m)
    # Codes that some document prints only in its Part B or D list
    b_or_d = {m["rxcui"] for m in matches if m["reason"] == NO_RULE_B_OR_D}

    group = {i for i, r in rules.items() if r["rule_type"] == "prior authorization" and PART_B_OR_D.search(r["rule_text"])}
    print("rule groups for Part B or D drugs:", sorted(group))

    def cause(m):
        if m["outcome"] == "one rule":
            return "Part B or D drug, matched to a rule group for such drugs" if m["rule_id"] in group else "one rule"
        if m["reason"] == NO_RULE_B_OR_D:
            return "Part B or D drug, printed as such in this document"
        if m["outcome"] == "no rule" and m["rxcui"] in b_or_d:
            return "Part B or D drug in another insurer's document"
        return m["reason"]

    def numbers(rows, items):
        one = [m for m in rows if m["outcome"] == "one rule"]
        marked = [m for m in one if m["prerequisite_mark"] in ("yes", "no")]
        yes = [m for m in marked if m["prerequisite_mark"] == "yes"]
        part_b = sum(cause(m).startswith("Part B or D") for m in rows)
        return {"drug_codes": len(rows), "matched_to_one_rule": len(one), "share_matched_to_one_rule": share(len(one), len(rows)),
                "part_b_or_d_codes": part_b, "share_without_part_b_or_d_codes": share(sum(cause(m) == "one rule" for m in one), len(rows) - part_b),
                "products": len(items), "products_matched": sum(p["matches_a_drug_code"] == "yes" for p in items),
                "share_of_products_matched": share(sum(p["matches_a_drug_code"] == "yes" for p in items), len(items)),
                "matched_codes_with_a_mark": len(marked), "marked_yes": len(yes), "share_marked_yes": share(len(yes), len(marked)),
                "codes_with_step_therapy_flag": sum(m["step_therapy_flag"] == "Y" for m in rows),
                "share_with_step_therapy_flag": share(sum(m["step_therapy_flag"] == "Y" for m in rows), len(rows)),
                "marked_yes_without_flag": sum(m["step_therapy_flag"] == "N" for m in yes),
                "share_marked_yes_without_flag": share(sum(m["step_therapy_flag"] == "N" for m in yes), len(yes))}

    items = defaultdict(list)
    for p in products:
        items[p["slug"]].append(p)
    rows = []
    for x in lists:
        rows.append({**{k: x[k] for k in ("insurer", "formulary_id", "document_date", "plan_file_date", "document_version",
                                          "plan_file_version", "enrollment", "enrollment_month")},
                     **numbers(by[x["slug"]], items[x["slug"]]), "used_to_write_rules": x["wrote_rules"], "tie_from": x["tie_from"]})
    save("by_list.csv", rows)

    slugs = {x["slug"]: x["wrote_rules"] for x in lists}
    groups = {"lists not used to write the rules": [s for s in slugs if slugs[s] == "no"],
              "the same without Sanford, which has the same drug list as Arizona": [s for s in slugs if slugs[s] == "no" and s != "sanford"],
              "the same without Humana": [s for s in slugs if slugs[s] == "no" and s != "humana"],
              "lists used to write the rules": [s for s in slugs if slugs[s] == "yes"], "all lists": list(slugs)}
    out = []
    for name, g in groups.items():
        n = numbers([m for s in g for m in by[s]], [p for s in g for p in items[s]])
        each = [100 * sum(m["outcome"] == "one rule" for m in by[s]) / len(by[s]) for s in g]  # not rounded, for the 90% count
        out.append({"group": name, "lists": len(g), **n, "mean_of_the_list_shares": round(sum(each) / len(each), 1),
                    "lowest_list_share": round(min(each), 1), "highest_list_share": round(max(each), 1), "lists_at_90_or_more": sum(e >= 90 for e in each)})
    save("measures.csv", out)

    causes = []
    for s in slugs:
        for c, n in Counter(cause(m) for m in by[s]).most_common():
            causes.append({"slug": s, "used_to_write_rules": slugs[s], "cause": c, "drug_codes": n, "share": share(n, len(by[s]))})
    held = [m for s in groups["lists not used to write the rules"] for m in by[s]]
    for c, n in Counter(cause(m) for m in held).most_common():
        causes.append({"slug": "all lists not used to write the rules", "used_to_write_rules": "no", "cause": c, "drug_codes": n,
                       "share": share(n, len(held))})
    save("causes.csv", causes)

    # Measure 1 depends on how the Part B or D drugs are counted.
    n, one = len(held), sum(m["outcome"] == "one rule" for m in held)
    printed = sum(m["reason"] == NO_RULE_B_OR_D for m in held)
    grouped = sum(m["outcome"] == "one rule" and m["rule_id"] in group for m in held)
    part_b = sum(cause(m).startswith("Part B or D") for m in held)
    save("measure1_definitions.csv", [
        {"definition": "as run: a separate Part B or D list is not a rule, a rule group is", "matched": one, "drug_codes": n, "share": share(one, n)},
        {"definition": "every printed Part B or D list counts as a rule", "matched": one + printed, "drug_codes": n, "share": share(one + printed, n)},
        {"definition": "no Part B or D list or group counts as a rule", "matched": one - grouped, "drug_codes": n, "share": share(one - grouped, n)},
        {"definition": "Part B or D drugs left out of both numbers", "matched": one - grouped, "drug_codes": n - part_b,
         "share": share(one - grouped, n - part_b)}])

    main_rows = []
    marked_lists = [s for s in slugs if s != "humana" and any(m["prerequisite_mark"] == "yes" for m in by[s])]
    sets = {"all lists with a mark": marked_lists, "lists with a mark, not used to write the rules": [s for s in marked_lists if slugs[s] == "no"],
            "all lists with a mark, without Sanford": [s for s in marked_lists if s != "sanford"], **{s: [s] for s in marked_lists}}
    for name, g in sets.items():
        yes = [m for s in g for m in by[s] if m["outcome"] == "one rule" and m["prerequisite_mark"] == "yes"]
        for label in ("all drugs", "yes", "no", "unknown"):
            part = [m for m in yes if label in ("all drugs", m["cancer_drug"])]
            if label == "unknown" and not part:
                continue
            no_flag = sum(m["step_therapy_flag"] == "N" for m in part)
            main_rows.append({"lists": name, "number_of_lists": len(g),
                              "drugs": {"yes": "cancer drugs", "no": "other drugs", "unknown": "not decided"}.get(label, label),
                              "marked_yes": len(part), "no_step_therapy_flag": no_flag, "share": share(no_flag, len(part)),
                              "different_drug_codes": len({m["rxcui"] for m in part})})
    save("main_result.csv", main_rows)

    path = RESULTS / "hand_check_100.csv"
    if path.exists() and any(r["correct_match"].strip() for r in read_csv(path)):
        print("hand_check_100.csv has answers and was not changed")
    else:
        pool = [m for m in held if m["outcome"] == "one rule"]
        sample = random.Random(SEED).sample(pool, 100)
        save("hand_check_100.csv", [{"no": i, "insurer": m["insurer"], "formulary_id": m["formulary_id"], "rxcui": m["rxcui"],
                                     "drug_name_rxnorm": m["drug_name"], "rule_id": m["rule_id"], "rule_name": m["rule_name"],
                                     "page": rules[m["rule_id"]]["page"], "products": rules[m["rule_id"]]["products"],
                                     "rule_first_300": rules[m["rule_id"]]["rule_text"][:300], "correct_match": ""}
                                    for i, m in enumerate(sample, 1)])
    answers = [r["correct_match"].strip().lower() for r in read_csv(path)]
    answered, correct = sum(a in ("yes", "no") for a in answers), answers.count("yes")
    limit = round(100 * binomtest(correct, answered).proportion_ci(method="exact").low, 1) if answered else ""
    save("hand_check_summary.csv", [{"rows": len(answers), "answered": answered, "correct": correct,
                                     "share": share(correct, answered) if answered else "", "lower_95_limit": limit}])
    print("results saved")


if __name__ == "__main__":
    main()
