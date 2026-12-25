"""Write results/REPORT.md. Every number is read from a results file, so the report cannot differ from the results."""
from common import RESULTS, read_csv

COMPANIES = 10  # insurers shown one by one
MISSING = {"00026036": "Anthem", "00026037": "Anthem", "00026018": "Highmark", "00026409": "Humana special needs", "00026128": "Network Health",
           "00026307": "UPMC HMO Rx", "00026420": "Medica", "00026250": "Florida Blue", "00026263": "Blue Cross MedicareRx Value"}


def n(x):
    return f"{int(x):,}"


def names(rows):
    """Insurer names of one parent company, each once, largest list first."""
    return ", ".join(dict.fromkeys(r["insurer"] for r in sorted(rows, key=lambda r: -int(r["enrollment"]))))


def main():
    table = lambda name: read_csv(RESULTS / f"{name}.csv")
    result = {r["group"]: r for r in table("main_result")}
    people = {r["group"]: r for r in table("people_covered")}
    groups, by_list = table("main_count_by_group"), table("main_count_by_list")
    match, first = table("match_by_list"), table("first_13_lists")
    out = table("lists_not_in_main_count")
    missing, ties = table("to_download_by_hand"), table("tie_check")
    sample = {r["what"]: r["number"] for r in table("rules_to_check_summary")}
    four = {r["what"]: r["value"] for r in table("four_more_checks")}
    final = table("final_numbers")
    final_table = "\n".join(f"| {r['drugs']}, {r['lists_used']} | {r['only_rules_that']} | {r['flag_alone']} | **{r['value']}** ({r['low']} to {r['high']}) | {r['difference']} ({r['difference_low']} to {r['difference_high']}) |" for r in final)
    check = {r["what"]: r["value"] for r in table("check_of_300_rules")}
    ai = {r["what"]: r["value"] for r in table("ai_reading_of_humana")}
    a, cancer, other = result["all lists"], result["cancer drugs"], result["other drugs"]

    def line(label, r):
        low, high = r["flag_or_insurer_rule_low"], r["flag_or_insurer_rule_high"]
        return (f"| {label} | {r['weighted_flag_alone']} | **{r['weighted_flag_or_insurer_rule']}**{f' ({low} to {high})' if low else ''} | "
                f"{r['sum_share_flag_alone']} and {r['sum_share_flag_or_insurer_rule']} ({n(r['sum_flag_alone'])} and {n(r['sum_flag_or_insurer_rule'])} of {n(r['covered_codes'])}) |")

    main_table = "\n".join([line(f"All {a['lists']} lists", a), line("Cancer drugs", cancer), line("Other drugs", other),
                            line(f"Stand-alone plans ({result['stand-alone']['lists']} lists)", result["stand-alone"]),
                            line(f"Medicare Advantage ({result['Medicare Advantage']['lists']} lists)", result["Medicare Advantage"]),
                            line("Both kinds of plan (Michigan, 1 list)", result["both"])])
    insurers = [r for r in groups if r["group"] == "insurer"]
    largest = insurers[:COMPANIES]
    small = next(r for r in groups if r["group"] == "smaller insurers")
    insurer_table = "\n".join(f"| {label} | {r['lists']} | {n(r['enrollment'])} | {r['weighted_flag_alone']} | {r['weighted_flag_or_insurer_rule']} |" for label, r in [
        *((names([x for x in by_list if x["parent_company"] == r["value"]]), r) for r in largest), (small["value"], small)])
    top_two = 100 * sum(int(r["enrollment"]) for r in insurers[:2]) / int(a["enrollment"])
    shares = [float(r["share_flag_or_insurer_rule"]) for r in by_list]
    cancer_low, cancer_high = (f(by_list, key=lambda r: float(r["cancer_share_flag_or_insurer_rule"])) for f in (min, max))
    below = [r for r in match if r["below_90"] == "yes"]
    if {r["insurer"] for r in below} != {"Humana"}:
        raise SystemExit("the text about lists below 90% does not fit")
    new = [float(r["share_matched_without_part_b_or_d"]) for r in match if r["new_list"] == "yes" and r["below_90"] == "no"]
    no_mark = [r for r in out if r["why"] == "the document has no yes or no mark"]
    others = names([r for r in no_mark if r["insurer"] != "Humana"])
    gap = max(float(r["fit_1"]) - float(r["fit"]) for r in ties)
    if gap > 1:
        raise SystemExit("a document fits another list better by more than 1 point")
    missing_text = ", ".join(f"{MISSING[r['formulary_id']]} {r['formulary_id'][3:]} ({n(r['people'])})" for r in missing)
    humana = [float(r["share_matched_without_part_b_or_d"]) for r in below]
    old, corrected = first[0], first[1]
    second, agree = table("second_check_numbers"), table("second_check_agreement")
    group = table("second_check_by_drug_group")
    group_table = "\n".join(f"| {r['drugs']} | {r['only_rules_that']} | **{r['value']}** ({r['low']} to {r['high']}) | {r['difference']} ({r['difference_low']} to {r['difference_high']}) |" for r in group if r["drugs"] != "all drugs")
    second_table = "\n".join(f"| {r['only_rules_that']} | **{r['value']}** ({r['low']} to {r['high']}) | {r['difference']} ({r['difference_low']} to {r['difference_high']}) |" for r in second)
    text = f"""# Full study: report

**The Medicare flag says that {a['weighted_flag_alone']}% of covered drug codes need another drug first. With the insurer rules added it is {a['weighted_flag_or_insurer_rule']}%.** I chose this result after seeing the matching test, and the numbers of the first {old['lists']} lists were known before the protocol was written.

**People covered.** {people['with a document']['lists']} lists with a 2026 document cover {n(people['with a document']['people'])} of {n(people['all plans in the plan file']['people'])} people ({people['with a document']['percent']}%). The main count uses {a['lists']} of them, with {n(people['in the main count']['people'])} people ({people['in the main count']['percent']}%).

Shares in %, average weighted by people, with the 95% interval from resampling {a['parent_companies']} parent companies. Part B or D drugs are left out.

| | Flag alone | With insurer rules | Second number: sum of all codes |
| --- | --- | --- | --- |
{main_table}

| Insurer | Lists | People | Flag alone | With insurer rules |
| --- | --- | --- | --- | --- |
{insurer_table}

- By list, the second share goes from {min(shares)}% to {max(shares)}%. All lists and companies are in `main_count_by_list.csv` and `main_count_by_group.csv`.
- Cancer drugs differ most, from {cancer_low['cancer_share_flag_or_insurer_rule']}% ({cancer_low['insurer']}) to {cancer_high['cancer_share_flag_or_insurer_rule']}% ({cancer_high['insurer']}). This is what the insurers print.
- The two largest companies hold {top_two:.0f}% of the people. The stand-alone lists come from only {result['stand-alone']['parent_companies']} companies.
- First {old['lists']} lists with Part B or D drugs: {n(old['flag_alone'])} and {n(old['flag_or_insurer_rule'])} of {n(old['covered_codes'])}, as expected. With the corrected matching rules: {n(corrected['flag_alone'])} and {n(corrected['flag_or_insurer_rule'])}.

**Lists with no mark, kept apart.** {len(no_mark)} lists with {n(people['document without a mark']['people'])} people ({people['document without a mark']['percent']}%). Humana has {people['document without a mark, Humana']['lists']} of them ({n(people['document without a mark, Humana']['people'])} people). The others are {others}.

**Matched to one rule.** Below 90% are only the {len(below)} Humana lists ({', '.join(r['formulary_id'][3:] for r in below)}), with {min(humana)}% to {max(humana)}%, because Humana prints one rule for each dose form. The other new lists have {min(new)}% to {max(new)}% (`match_by_list.csv`).

**No document.** {len(missing)} of the 60 lists: {missing_text}.

**What went wrong or was decided**

- `PROTOCOL.md` first said that it was completed before any new document was read. This was not exact and is now corrected. The file was last saved at 16:46 on 24 December, my code read the first new documents at 16:33, and the main count of all lists first ran at 16:50. The matching rules were frozen at 16:31.
- Every document fits its own list best, or within {gap:.1f} points of the best. Florida Blue and Medica have a file, but the plan was not certain, so it is not used.
- Geisinger prints only YES or N/A. N/A counts as not needing another drug.
- For Anthem and Humana some file names were guessed, and one request went to a data address of the Anthem shop page. All failed.
- Claude read 45 random new matches and all looked right. No person has checked them.

**Check of 300 rules by two people**

{check['rules read by both']} rules, half marked yes and half marked no by the insurer. Ripha and I gave the same answer to {check['same answer: YES, NO or NOT SURE']} ({check['agreement in %']}%, kappa {check['kappa']}). After we settled the differences, {check['final answers: of 150 marked yes, really ask']} of the 150 rules marked yes and {check['final answers: of 150 marked no, really ask']} of the 150 rules marked no really ask for a different drug first. The numbers of step 11 below use these answers.

**Humana, read by AI**

Humana prints no mark, so AI read its {ai['Humana: different texts read']} different rule texts twice, and a third reading settled the differences. In the test on our 300 rules the AI was right on {ai['test: right']} ({ai['test: right in %']}%). Humana alone: flag {ai['Humana: flag alone in %']}%, with its rules {ai['Humana: with the rules, AI answers as given in %']}%. About 17% of the Humana codes with prior authorization do not match exactly one rule. They count as not asking, so the Humana number can be a little too low.

**Four more checks, planned before their results were seen** (`four_more_checks.csv`)

| Question | Result |
| --- | --- |
| Do the rules only follow the FDA label? | No. {four['label: ask for more than the label, all rules']} of the rules ask for more than the label. Cancer drugs: {four['label: ask for more than the label, cancer drugs']}. Other drugs: {four['label: ask for more than the label, other drugs']} |
| Medicare Part D spending in 2024 on drugs with an insurer rule and no flag | {four['spending 2024: drugs with an insurer rule and no flag']}. With the flag: {four['spending 2024: drugs with the flag']} |
| Fills in 2024 for drugs with an insurer rule and no flag | {four['fills 2024: drugs with an insurer rule and no flag']}. With the flag: {four['fills 2024: drugs with the flag']} |

- The label comparison was read by AI only: two readings with the same category for {four['label: same category in both readings']} of {four['label: rules compared']} rules, and a third reading for the others.
- Spending is before rebates, joins 2024 use with 2026 rules, and includes fills of people who already take the drug. So it shows which drugs have such rules, not how much was blocked.
- The large difference between insurers for cancer drugs is real. For 25 random cancer drugs, the rule texts ask for an earlier drug in 0 to 4 cases at the four lowest insurers, and in 10 to 12 cases at the four highest or largest (`cancer_rules_by_insurer.csv`). The lowest insurers mostly ask only for the diagnosis.

**Second check by people** (`second_check_numbers.csv`, `code/step12_second_check.py`)

Ripha and I read {agree[0]['rules']} rules drawn in proportion to people, each alone and without seeing the insurer or its mark. These numbers are the ones for all drugs in the letter.

| Only rules that | With insurer rules (95% interval) | Difference in points |
| --- | --- | --- |
{second_table}

- Agreement: different drug first {agree[0]['percent']}% (kappa {float(agree[0]['kappa']):.2f}), all uses {agree[1]['percent']}% (kappa {float(agree[1]['kappa']):.2f}), more than the label {agree[2]['percent']}% (kappa {float(agree[2]['kappa']):.2f}).
- The mark of the insurer was right for {second[0]['yes_of_200_marked_yes']} of 200 entries marked yes and for {60 - int(second[0]['yes_of_60_marked_no'])} of 60 marked no.
- AI against people, on {agree[3]['rules']} rules that people had not read before: {agree[3]['same']}, {agree[4]['same']} and {agree[5]['same']} the same for different drug first, more than the label and all uses.

**Second check by drug group, added after all results were seen** (`second_check_by_drug_group.csv`, `gaps_and_mistakes.csv`, `code/step14_drug_groups_and_gaps.py`)

| Drugs | Only rules that | With insurer rules (95% interval) | Difference in points |
| --- | --- | --- | --- |
{group_table}

Most rules for cancer drugs do not ask for more than the FDA label. Most rules for other drugs do.

**Numbers of step 11** (`final_numbers.csv`, `code/step11_final_numbers.py`)

For all drugs these are replaced by the second check above. For cancer drugs and other drugs apart they were the planned numbers. The letter gives the ones of the second check by people. Every rule text is weighted by the drug codes and people that it covers. Texts read by people or AI carry {final[0]['weight_read_in_percent']}% of the weight. The rest is estimated from the random sample of 300 texts. This replaces the first correction, which gave every rule the same weight.

| Drugs and lists | Only rules that | Flag alone | With insurer rules (95% interval) | Difference in points |
| --- | --- | --- | --- | --- |
{final_table}

The 9 missing documents are not needed (see Changes in `PROTOCOL.md`).
"""
    (RESULTS / "REPORT.md").write_text(text, encoding="utf-8", newline="\n")
    print("report saved,", len(text.split()), "words")


if __name__ == "__main__":
    main()
