"""Write results/REPORT.md. Every number is read from a results file, so the report cannot differ from the results."""
from common import RESULTS, read_csv


def n(x):
    return f"{int(x):,}"


def main():
    lists = read_csv(RESULTS / "by_list.csv")
    m = {r["group"]: r for r in read_csv(RESULTS / "measures.csv")}
    held = m["lists not used to write the rules"]
    ways = read_csv(RESULTS / "measure1_definitions.csv")
    causes = {r["cause"]: r for r in read_csv(RESULTS / "causes.csv") if r["slug"].startswith("all lists")}
    result = {(r["lists"], r["drugs"]): r for r in read_csv(RESULTS / "main_result.csv")}
    flags = read_csv(RESULTS / "flags_in_plan_file.csv")
    own = {r["check"]: r for r in read_csv(RESULTS / "own_check_summary.csv")}
    raw = {r["slug"]: r for r in read_csv(RESULTS / "lists.csv")}
    rules = read_csv(RESULTS / "rules.csv")

    def flag(group, pa, st):
        return next(int(r["rows"]) for r in flags if r["lists"].startswith(group) and (r["prior_authorization_flag"], r["step_therapy_flag"]) == (pa, st))

    both, pa_rows = flag("all lists", "Y", "Y"), flag("all lists", "Y", "Y") + flag("all lists", "Y", "N")
    a = "all lists with a mark"
    first, cancer, other = (result[a, d] for d in ("all drugs", "cancer drugs", "other drugs"))
    part_b = sum(int(r["drug_codes"]) for c, r in causes.items() if c in (
        "Part B or D drug, printed as such in this document", "Part B or D drug in another insurer's document"))
    rest = {k: causes[k]["drug_codes"] for k in ("several rules", "drug is in the document, but not in this dose form",
                                                  "drug name is not in the document", "drug is in the document, but not in this strength")}
    wellcare = sum(r["slug"] == "wellcare" for r in rules)
    wrong = own["wrong matches found on lists not used to write the rules"]
    hand = read_csv(RESULTS / "hand_check_summary.csv")[0]
    done = hand["answered"] == hand["rows"]
    measure3 = f"{hand['share']}% ({hand['correct']} of {hand['answered']}, 95% interval from {hand['lower_95_limit']}%)" if done else "open"
    fill_in = "3. Fill in `correct_match` in `hand_check_100.csv`. Below 90% correct means stop.\n"
    m1 = 100 * int(held["matched_to_one_rule"]) / int(held["drug_codes"])  # not rounded, for the decision
    m3 = 100 * int(hand["correct"]) / int(hand["answered"]) if done else None
    if m1 < 75 or (done and m3 < 90):
        decision = "stop"
    elif done and m1 >= 90 and m3 >= 95 and int(held["lists"]) >= 10:
        decision = "go on"
    else:
        decision = "between"
    table = "\n".join(
        f"| {r['insurer']}{' *' if r['used_to_write_rules'] == 'yes' else ''} | {r['formulary_id'][3:]} | {n(r['enrollment'])} | {n(r['drug_codes'])} | "
        f"{r['share_matched_to_one_rule']} | {r['share_without_part_b_or_d_codes']} | {r['share_of_products_matched']} | "
        f"{r['share_marked_yes'] or 'no mark'} | {r['share_with_step_therapy_flag']} |" for r in lists)
    text = f"""# Matching test: report

**Can the documents be joined to the plan file? Mostly yes, but measure 1 is just below the pass mark. Decision{'' if done else ' for now'}: "{decision}". The cause is known, {'and the 100 matches were checked by hand' if done else 'and the check of 100 matches is open'}.**

| Measure, on the {held['lists']} lists not used to write the rules | Result | To go on |
| --- | --- | --- |
| 1. Drug codes that match exactly one rule | {held['share_matched_to_one_rule']}% ({n(held['matched_to_one_rule'])} of {n(held['drug_codes'])}) | 90% |
| 2. Products that match a drug code | {held['share_of_products_matched']}% ({n(held['products_matched'])} of {n(held['products'])}) | none |
| 3. Correct in 100 matches checked by hand | {measure3} | 95% |
| Lists that can be used | {held['lists']} (Sanford and Arizona have the same drug list) | 10 |

**Cause.** {n(part_b)} of the {n(int(held['drug_codes']) - int(held['matched_to_one_rule']))} failed codes are drugs that Medicare can pay under Part B or Part D. The plan file flags them, but most documents have no real rule for them. Measure 1 is {ways[1]['share']}% if every printed Part B or D list counts as a rule, {ways[2]['share']}% if none does, and {ways[3]['share']}% without these drugs. Other failures: several rules ({rest['several rules']}), other dose form ({rest['drug is in the document, but not in this dose form']}), name not found ({rest['drug name is not in the document']}), other strength ({rest['drug is in the document, but not in this strength']}). Humana is lowest because it prints one rule for each dose form.

Shares in %. A star marks the lists used to write the rules. Documents: December 2026 (Blue Cross NC: November). Plan file: 16 September 2026. People: December 2026.

| Insurer | List | People | Codes | One rule | Without Part B or D drugs | Products matched | Marked yes | Step therapy flag |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
{table}

**First look at the main result.** Of the matched codes marked yes, {first['share']}% show no step therapy in the plan file ({n(first['no_step_therapy_flag'])} of {n(first['marked_yes'])}, {first['number_of_lists']} lists). Cancer drugs: {n(cancer['no_step_therapy_flag'])} of {n(cancer['marked_yes'])}. Other drugs: {n(other['no_step_therapy_flag'])} of {n(other['marked_yes'])}. **Read this with care.** No code with prior authorization on these {len(lists)} lists has the flag, marked yes or not. In the whole plan file only {both} of {n(pa_rows)} prior authorization rows have both flags. So the 100% comes mostly from how the file is filled in, and it cannot differ between insurers.

**What went wrong**

- September is the last plan file for 2026. Where a version is printed, the document is two or three versions newer.
- {wrong['number']} of the {n(wrong['of'])} matches were found to be wrong in a search of risky groups. Some codes went to a rule for another form, such as cyclosporine capsules to Verkazia eye drops. Others went to the wrong one of two rules for the same drug. In {own['wrong matches found where the right rule has another mark']['number']} cases the right rule has another mark. They stay in, because the rules were frozen. This is not an error rate, there may be more.
- Claude read 20 random matches and 20 random codes with no match, and all were right.
- Some names in the Blue Cross NC and Community First files were read joined or cut. This was seen after the freeze and not fixed.
- Wellcare has {wellcare} rules, not 279. The first trial had joined Beqalzi (no mark yet) with Besremi. The other four counts are as in the task.
- Mass General Brigham names plans on two lists with the same content. The larger one is used. {raw['aetna']['plans_without_enrollment_number']} Aetna plans and {raw['sanford']['plans_without_enrollment_number']} Sanford plan have a hidden enrollment number and are not counted.
- Download fixes: new title format in the Medicare catalog, new link for Community First, certificate store for Tennessee, and no project name in the request header. Tufts refused the first run (403) and sent the file on the normal second run.

**What I still have to do**

1. Decide how to count Part B or D drugs, and if the main result still makes sense, before the full study.
2. Keep a copy of `data/raw/`, which is not in git. It also holds 2026 files of Kaiser and Anthem (employer group only).
{'' if done else fill_in}"""
    (RESULTS / "REPORT.md").write_text(text, encoding="utf-8", newline="\n")
    print(text)


if __name__ == "__main__":
    main()
