"""Main result by list: share of covered drug codes that need another drug first, by the Medicare flag alone and with the insurer rules added.
It uses the saved results of the matching test and the plan file. No new document is read."""
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "02_matching_test" / "code"))
from common import RAW, RESULTS as TEST, read_csv, read_table_in_zip, write_csv
from matching_rules import NO_RULE_B_OR_D
from step5_results import PART_B_OR_D

RESULTS = Path(__file__).resolve().parents[1] / "results"
SAME_LIST = "sanford"  # same drug list as Arizona


def main():
    lists = {x["slug"]: x for x in read_csv(TEST / "lists.csv")}
    matches = read_csv(TEST / "matches.csv")
    slug_of = {x["formulary_id"]: s for s, x in lists.items()}
    covered, flag = defaultdict(set), defaultdict(set)
    folder = RAW / "plan_file" / lists["aetna"]["plan_file_date"]
    for r in read_table_in_zip(next(folder.glob("basic*.zip")), "|"):
        s = slug_of.get(r["FORMULARY_ID"])
        if s:
            covered[s].add(r["RXCUI"])
            if r["STEP_THERAPY_YN"] == "Y":
                flag[s].add(r["RXCUI"])

    # Codes where the insurer marks an earlier drug as required, only when the code matches exactly one rule
    rule, marked = defaultdict(set), set()
    for m in matches:
        if m["prerequisite_mark"] in ("yes", "no"):
            marked.add(m["slug"])
        if m["outcome"] == "one rule" and m["prerequisite_mark"] == "yes":
            rule[m["slug"]].add(m["rxcui"])
    use = [s for s in lists if s in marked and s != SAME_LIST]

    # Part B or D drugs: printed in a separate list or in a rule group for such drugs
    groups = {r["rule_id"] for r in read_csv(TEST / "rules.csv")
              if r["rule_type"] == "prior authorization" and PART_B_OR_D.search(r["rule_text"])}
    printed = {m["rxcui"] for m in matches if m["reason"] == NO_RULE_B_OR_D}
    in_group = {(m["slug"], m["rxcui"]) for m in matches if m["outcome"] == "one rule" and m["rule_id"] in groups}
    anywhere = printed | {c for _, c in in_group}
    as_in_test = in_group | {(m["slug"], m["rxcui"]) for m in matches if m["outcome"] == "no rule" and m["rxcui"] in printed}

    def count(slugs, out):
        """out(s) gives the codes left out on list s."""
        c = sum(len(covered[s] - out(s)) for s in slugs)
        f = sum(len(flag[s] - out(s)) for s in slugs)
        both = sum(len((flag[s] | rule[s]) - out(s)) for s in slugs)
        return {"left_out": sum(len(covered[s] & out(s)) for s in slugs), "covered_codes": c, "flag_alone": f, "flag_or_insurer_rule": both,
                "share_flag_alone": round(100 * f / c, 1), "share_flag_or_insurer_rule": round(100 * both / c, 1)}

    ways = {"nothing left out": lambda s: set(),
            "main result: same definition as in the matching test": lambda s: {c for x, c in as_in_test if x == s},
            "left out on every list if any document names it": lambda s: anywhere}
    check = [{"part_b_or_d_drugs": name, "lists": len(use), **count(use, out)} for name, out in ways.items()]
    first = check[0]
    assert (len(use), first["flag_alone"], first["flag_or_insurer_rule"], first["covered_codes"]) == (13, 416, 5239, 46132), first
    test = {r["formulary_id"]: int(r["part_b_or_d_codes"]) for r in read_csv(TEST / "by_list.csv")}
    assert all(sum(x == s for x, _ in as_in_test) == test[lists[s]["formulary_id"]] for s in lists)

    out = ways["main result: same definition as in the matching test"]
    rows = [{"insurer": lists[s]["insurer"], "formulary_id": lists[s]["formulary_id"], "enrollment": lists[s]["enrollment"], **count([s], out)}
            for s in use]
    rows.append({"insurer": f"all {len(use)} lists", "formulary_id": "", "enrollment": sum(int(lists[s]["enrollment"]) for s in use), **count(use, out)})
    write_csv(RESULTS / "main_result_by_list.csv", rows, list(rows[0]))
    write_csv(RESULTS / "check_part_b_or_d.csv", check, list(check[0]))


if __name__ == "__main__":
    main()
