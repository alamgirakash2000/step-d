"""Step 5. The share matched on each list and the main count of PROTOCOL.md, by list, insurer, kind of drug and kind of plan.

The main number for all lists together is the average of the lists weighted by enrolled people. Its 95% interval comes from drawing the
parent companies again with replacement, each with all its lists. The sum of the codes of all lists is the second number.
"""
import random
from collections import defaultdict
from common import RAW, RESULTS, ROOT, read_csv, read_table_in_zip, write_csv
from matching_rules import NO_RULE_B_OR_D
from step4_match import PART_B_OR_D

TEST = ROOT / "experiments" / "02_matching_test" / "results"
SEED, DRAWS = 20261225, 10000
LARGEST = 10  # companies shown one by one in the report


def share(part, whole):
    return round(100 * part / whole, 1) if whole else ""


def save(name, rows):
    write_csv(RESULTS / name, rows, list(rows[0]))


def average(parts):
    """The weighted shares from one row (people, people x share 1, people x share 2) for each company or list."""
    w, one, two = (sum(p[i] for p in parts) for i in range(3))
    return 100 * one / w, 100 * two / w


def interval(companies):
    """95% intervals of share 1, share 2 and their difference from drawing the companies again. Needs at least two companies."""
    if len(companies) < 2:
        return [("", "")] * 3
    rnd = random.Random(SEED)
    draws = [average(rnd.choices(companies, k=len(companies))) for _ in range(DRAWS)]
    out = []
    for values in ([d[0] for d in draws], [d[1] for d in draws], [d[1] - d[0] for d in draws]):
        values.sort()
        out.append((round(values[int(0.025 * DRAWS)], 1), round(values[int(0.975 * DRAWS) - 1], 1)))
    return out


def main():
    lists = {x["slug"]: x for x in read_csv(RESULTS / "lists.csv")}
    matches, rules = read_csv(RESULTS / "matches.csv"), read_csv(RESULTS / "rules.csv")
    by = defaultdict(list)
    for m in matches:
        by[m["slug"]].append(m)
    slug_of = {x["formulary_id"]: s for s, x in lists.items()}
    covered, flag = defaultdict(set), defaultdict(set)
    folder = RAW / "plan_file" / next(iter(lists.values()))["plan_file_date"]
    for r in read_table_in_zip(next(folder.glob("basic*.zip")), "|"):
        s = slug_of.get(r["FORMULARY_ID"])
        if s:
            covered[s].add(r["RXCUI"])
            if r["STEP_THERAPY_YN"] == "Y":
                flag[s].add(r["RXCUI"])

    # Part B or D drugs, with the same definition as in the matching test
    group = {r["rule_id"] for r in rules if r["rule_type"] == "prior authorization" and PART_B_OR_D.search(r["rule_text"])}
    printed = {m["rxcui"] for m in matches if m["reason"] == NO_RULE_B_OR_D}
    left_out = {s: {m["rxcui"] for m in by[s] if (m["outcome"] == "one rule" and m["rule_id"] in group) or m["reason"] == NO_RULE_B_OR_D
                    or (m["outcome"] == "no rule" and m["rxcui"] in printed)} for s in lists}
    anywhere = set().union(*left_out.values())
    needs = {s: {m["rxcui"] for m in by[s] if m["outcome"] == "one rule" and m["prerequisite_mark"] == "yes"} for s in lists}
    with_mark = {r["document"] for r in rules if r["rule_type"] == "prior authorization" and r["prerequisite_mark"] in ("yes", "no")}
    marked = [s for s in lists if lists[s]["document"] in with_mark]
    use = [s for s in marked if not lists[s]["same_drug_list_as"]]
    old = {r["formulary_id"].zfill(8) for r in read_csv(TEST / "lists.csv")}

    # 1. How many codes match exactly one rule
    rows = []
    for s, x in lists.items():
        rest = [m for m in by[s] if m["rxcui"] not in left_out[s]]
        one = sum(m["outcome"] == "one rule" for m in rest)
        exact = 100 * one / len(rest)  # not rounded, for the 90% line
        rows.append({"insurer": x["insurer"], "formulary_id": x["formulary_id"], "new_list": "no" if x["formulary_id"] in old else "yes",
                     "enrollment": x["enrollment"], "codes_with_pa": len(by[s]),
                     "matched_to_one_rule": sum(m["outcome"] == "one rule" for m in by[s]),
                     "share_matched": share(sum(m["outcome"] == "one rule" for m in by[s]), len(by[s])),
                     "part_b_or_d_left_out": len(left_out[s]), "codes_without_part_b_or_d": len(rest), "matched_without_part_b_or_d": one,
                     "share_matched_without_part_b_or_d": round(exact, 1), "below_90": "yes" if exact < 90 else "no",
                     "several_rules": sum(m["outcome"] == "several rules" for m in rest), "no_rule": sum(m["outcome"] == "no rule" for m in rest)})
    save("match_by_list.csv", rows)

    # 2. The main count
    def count(slugs, out=lambda s: left_out[s], part=None):
        """Covered codes, codes with the flag, and codes with the flag or a matched rule marked yes. `part` keeps some codes only."""
        c = f = both = gone = 0
        for s in slugs:
            keep = covered[s] - out(s)
            gone += len(covered[s] & out(s) & part if part is not None else covered[s] & out(s))
            if part is not None:
                keep &= part
            c, f, both = c + len(keep), f + len(keep & flag[s]), both + len(keep & (flag[s] | needs[s]))
        return {"left_out": gone, "covered_codes": c, "flag_alone": f, "flag_or_insurer_rule": both,
                "share_flag_alone": share(f, c), "share_flag_or_insurer_rule": share(both, c)}

    names = {s: {k: lists[s][k] for k in ("insurer", "parent_company", "formulary_id", "plan_kind", "enrollment")} for s in lists}
    drugs = defaultdict(set)
    for r in read_csv(RESULTS / "drug_classes.csv"):
        drugs[{"yes": "cancer drugs", "no": "other drugs", "unknown": "not decided"}[r["cancer_drug"]]].add(r["rxcui"])
    drugs["not decided"] |= set().union(*covered.values()) - set().union(*drugs.values())
    keep = ("covered_codes", "flag_alone", "flag_or_insurer_rule", "share_flag_alone", "share_flag_or_insurer_rule")
    save("main_count_by_list.csv", [{**names[s], **count([s]), **{f"{kind}_{k}": v for kind in ("cancer", "other") for k, v in
                                     count([s], part=drugs[f"{kind} drugs"]).items() if k in keep}} for s in use])
    owners, kinds = defaultdict(list), defaultdict(list)
    for s in use:
        owners[lists[s]["parent_company"]].append(s)
        kinds[lists[s]["plan_kind"]].append(s)

    def people(slugs):
        return sum(int(lists[s]["enrollment"]) for s in slugs)

    def weighted(slugs, part=None):
        """For each company: people, and people x share for both shares, over its lists."""
        rows = defaultdict(lambda: [0, 0, 0])
        for s in slugs:
            r, w = count([s], part=part), int(lists[s]["enrollment"])
            row = rows[lists[s]["parent_company"]]
            row[0] += w
            row[1] += w * r["flag_alone"] / r["covered_codes"]
            row[2] += w * r["flag_or_insurer_rule"] / r["covered_codes"]
        return list(rows.values())

    main_rows = []
    for name, slugs, part in [("all lists", use, None), ("cancer drugs", use, drugs["cancer drugs"]), ("other drugs", use, drugs["other drugs"])] + [
            (k, g, None) for k, g in sorted(kinds.items(), key=lambda x: -people(x[1]))]:
        companies = weighted(slugs, part)
        (one, two), (i1, i2, i3), total = average(companies), interval(companies), count(slugs, part=part)
        main_rows.append({
            "group": name, "lists": len(slugs), "parent_companies": len(companies), "enrollment": people(slugs),
            "weighted_flag_alone": round(one, 1), "flag_alone_low": i1[0], "flag_alone_high": i1[1],
            "weighted_flag_or_insurer_rule": round(two, 1), "flag_or_insurer_rule_low": i2[0], "flag_or_insurer_rule_high": i2[1],
            "difference": round(two - one, 1), "difference_low": i3[0], "difference_high": i3[1],
            "covered_codes": total["covered_codes"], "sum_flag_alone": total["flag_alone"], "sum_flag_or_insurer_rule": total["flag_or_insurer_rule"],
            "sum_share_flag_alone": total["share_flag_alone"], "sum_share_flag_or_insurer_rule": total["share_flag_or_insurer_rule"]})
    save("main_result.csv", main_rows)

    rows = [{"group": "all", "value": "all lists with a mark", "lists": len(use), "enrollment": people(use), **count(use)}]
    rows += [{"group": "drug", "value": k, "lists": len(use), "enrollment": people(use), **count(use, part=drugs[k])}
             for k in ("cancer drugs", "other drugs", "not decided")]
    rows += [{"group": "plan", "value": k, "lists": len(g), "enrollment": people(g), **count(g)} for k, g in sorted(kinds.items(), key=lambda x: -people(x[1]))]
    rows += [{"group": "insurer", "value": k, "lists": len(g), "enrollment": people(g), **count(g)}
             for k, g in sorted(owners.items(), key=lambda x: -people(x[1]))]
    small = [s for k, g in sorted(owners.items(), key=lambda x: -people(x[1]))[LARGEST:] for s in g]
    rows += [{"group": "smaller insurers", "value": f"{len(owners) - LARGEST} other companies", "lists": len(small), "enrollment": people(small), **count(small)}]
    members = {"all": lambda v: (use, None), "drug": lambda v: (use, drugs[v]), "plan": lambda v: (kinds[v], None),
               "insurer": lambda v: (owners[v], None), "smaller insurers": lambda v: (small, None)}
    for r in rows:
        one, two = average(weighted(*members[r["group"]](r["value"])))
        r.update(weighted_flag_alone=round(one, 1), weighted_flag_or_insurer_rule=round(two, 1))
    save("main_count_by_group.csv", rows)

    # 3. The first 13 lists with the corrected rules, next to the numbers of the matching test
    first = [s for s in use if lists[s]["formulary_id"] in old]
    before = read_csv(RESULTS / "check_part_b_or_d.csv")
    keep = ("left_out", "covered_codes", "flag_alone", "flag_or_insurer_rule", "share_flag_or_insurer_rule")
    rows = [{"part_b_or_d_drugs": name, "matching_rules": which, "lists": n, **{k: r[k] for k in keep}}
            for name, row, out in (("counted", before[0], lambda s: set()), ("left out", before[1], lambda s: left_out[s]))
            for which, n, r in (("matching test", row["lists"], row), ("corrected", len(first), count(first, out)))]
    save("first_13_lists.csv", rows)
    save("check_left_out_everywhere.csv", [{"part_b_or_d_drugs": k, "lists": len(use), **count(use, out)} for k, out in (
        ("nothing left out", lambda s: set()), ("main count", lambda s: left_out[s]), ("left out on every list if any document names it", lambda s: anywhere))])

    # 4. Lists that are not in the main count, and the people covered
    rows = [{**names[s], "why": "the document has no yes or no mark" if s not in marked else f"same drug list as {lists[s]['same_drug_list_as']}",
             **{k: v for k, v in count([s]).items() if k in ("covered_codes", "flag_alone", "share_flag_alone")}} for s in lists if s not in use]
    save("lists_not_in_main_count.csv", rows)
    everyone = int(read_csv(RESULTS / "people.csv")[0]["people"])
    no_mark = [s for s in lists if s not in marked]
    rows = [{"group": "all plans in the plan file", "lists": "", "people": everyone}]
    rows += [{"group": k, "lists": len(g), "people": people(g)} for k, g in (
        ("with a document", list(lists)), ("in the main count", use), ("document without a mark", no_mark),
        ("document without a mark, Humana", [s for s in no_mark if lists[s]["parent_company"] == "Humana Inc."]),
        ("same drug list as another list", [s for s in marked if s not in use]))]
    save("people_covered.csv", [{**r, "percent": share(r["people"], everyone)} for r in rows])
    print("results saved,", len(use), "lists in the main count")


if __name__ == "__main__":
    main()
