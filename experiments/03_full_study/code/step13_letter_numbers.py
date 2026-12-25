"""Step 13. The numbers of the research letter in one table, each with the results file that it comes from."""
from common import RESULTS, read_csv, write_csv


def main():
    result = {r["group"]: r for r in read_csv(RESULTS / "main_result.csv")}
    people = {r["group"]: r for r in read_csv(RESULTS / "people_covered.csv")}
    second = read_csv(RESULTS / "second_check_numbers.csv")
    agree = read_csv(RESULTS / "second_check_agreement.csv")
    group = {(r["drugs"], r["only_rules_that"]): r for r in read_csv(RESULTS / "second_check_by_drug_group.csv") if r["entry_drawn_twice"] == "counts twice"}
    gap = {r["what"]: r["value"] for r in read_csv(RESULTS / "gaps_and_mistakes.csv")}
    ai = {r["what"]: r["value"] for r in read_csv(RESULTS / "ai_reading_of_humana.csv")}
    company = [r for r in read_csv(RESULTS / "main_count_by_group.csv") if r["group"] == "insurer"]
    use = {r["formulary_id"].zfill(8) for r in read_csv(RESULTS / "main_count_by_list.csv")}
    adalimumab = [m for m in read_csv(RESULTS / "matches.csv") if m["formulary_id"].zfill(8) in use and "adalimumab" in m["ingredients"].lower()]
    flagged = {(r["formulary_id"].zfill(8), r["rxcui"]) for r in read_csv(RESULTS / "step_therapy_codes.csv")}
    share = lambda r: f"{r['weighted_flag_alone']} and {r['weighted_flag_or_insurer_rule']}"
    everything, last = result["all lists"], [float(r["weighted_flag_or_insurer_rule"]) for r in company]
    out = [
        ("Combinations, with the CMS indicator, with the criteria", f"{everything['covered_codes']}, {everything['sum_flag_alone']}, {everything['sum_flag_or_insurer_rule']}", "main_result.csv"),
        ("Weighted % with the indicator and with the criteria, all drugs", share(everything), "main_result.csv"),
        ("Difference in percentage points (95% CI)", f"{everything['difference']} ({everything['difference_low']} to {everything['difference_high']})", "main_result.csv"),
        ("Weighted %, cancer drugs", share(result["cancer drugs"]), "main_result.csv"),
        ("Weighted %, other drugs", share(result["other drugs"]), "main_result.csv"),
        ("Weighted %, stand-alone plans", share(result["stand-alone"]), "main_result.csv"),
        ("Weighted %, Medicare Advantage plans", share(result["Medicare Advantage"]), "main_result.csv"),
        ("Lowest and highest company with the criteria, %", f"{min(last)} and {max(last)}", "main_count_by_group.csv"),
        ("Smallest difference of a company, percentage points", f"{min(float(r['weighted_flag_or_insurer_rule']) - float(r['weighted_flag_alone']) for r in company):.1f}", "main_count_by_group.csv"),
        ("Humana: indicator and criteria, %", f"{ai['Humana: flag alone in %']} and {ai['Humana: with the rules, AI answers as given in %']}", "ai_reading_of_humana.csv"),
        ("Language model: right answers in the test of 300 criteria", f"{ai['test: right']} ({ai['test: right in %']}%)", "ai_reading_of_humana.csv"),
        ("Adalimumab: combinations, with the indicator, with the criteria", f"{len(adalimumab)}, {sum((m['formulary_id'].zfill(8), m['rxcui']) in flagged for m in adalimumab)}, {sum(m['prerequisite_mark'] == 'yes' for m in adalimumab)}", "matches.csv"),
        *[(f"After verification, criteria that {r['only_rules_that']}, %", f"{r['value']} ({r['low']} to {r['high']})", "second_check_numbers.csv") for r in second],
        *[(f"After verification, {d}, criteria that ask for more than the FDA label, %", f"{r['value']} ({r['low']} to {r['high']})", "second_check_by_drug_group.csv") for d in ("cancer drugs", "other drugs") for r in [group[d, "ask for more than the FDA label"]]],
        *[(f"After verification, {d}, criteria that ask for a different drug first, %", f"{r['value']} ({r['low']} to {r['high']})", "second_check_by_drug_group.csv") for d in ("cancer drugs", "other drugs") for r in [group[d, "ask for a different drug first"]]],
        ("Prerequisite found by the authors: of 200 with, of 60 without a stated prerequisite", f"{second[0]['yes_of_200_marked_yes']} and {second[0]['yes_of_60_marked_no']}", "second_check_numbers.csv"),
        *[(f"Agreement, {r['what']}", f"{r['percent']}% (kappa {r['kappa']})", "second_check_agreement.csv") for r in agree if r["what"].startswith("two people")],
        ("Combinations with prior authorization and no unique matching criterion, %", gap["43 lists: no single rule found in %"], "gaps_and_mistakes.csv"),
        ("Weighted % if all of these had required a prerequisite", gap["43 lists: main number in % if all of them asked for a different drug first"], "gaps_and_mistakes.csv"),
        ("Humana: combinations with prior authorization and no unique matching criterion, %", gap["Humana: the same in %, weighted by people"], "gaps_and_mistakes.csv"),
        ("Enrollees of formularies with criteria and in the main count, %", f"{people['with a document']['percent']} and {people['in the main count']['percent']}", "people_covered.csv"),
        ("Enrollees not included, %", f"{100 - float(people['in the main count']['percent']) - float(people['document without a mark, Humana']['percent']):.1f}", "people_covered.csv"),
    ]
    write_csv(RESULTS / "letter_numbers.csv", [dict(zip(("number", "value", "file"), r)) for r in out], ["number", "value", "file"])
    for r in out:
        print(" | ".join(map(str, r)))


if __name__ == "__main__":
    main()
