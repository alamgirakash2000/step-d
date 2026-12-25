"""Step 3. Tie each document to one drug list, count the people enrolled, and collect the drug codes with prior authorization."""
import re
from collections import Counter, defaultdict
from common import RAW, RESULTS, ROOT, read_csv, read_table_in_zip, write_csv

PLAN_DATE, ENROLL_MONTH = "20260916", "2026-12"


def main():
    folder = RAW / "plan_file" / PLAN_DATE
    plans = defaultdict(dict)
    for r in read_table_in_zip(next(folder.glob("plan_information*.zip")), "|"):
        plans[r["FORMULARY_ID"]][(r["CONTRACT_ID"], r["PLAN_ID"].zfill(3))] = r["PLAN_NAME"]
    people = {(r["Contract Number"], r["Plan ID"].zfill(3)): r["Enrollment"]
              for r in read_table_in_zip(RAW / "enrollment" / f"{ENROLL_MONTH}.zip", ",")}
    ties = [t for t in read_csv(ROOT / "experiments/02_matching_test/code/document_ties.csv")]
    wanted = {t["formulary_id"] for t in ties}
    codes, versions, total = defaultdict(dict), {}, defaultdict(set)
    flags, both = Counter(), set()
    for r in read_table_in_zip(next(folder.glob("basic*.zip")), "|"):
        f = r["FORMULARY_ID"]
        pair = (r["PRIOR_AUTHORIZATION_YN"], r["STEP_THERAPY_YN"])
        flags["all lists", pair] += 1
        flags["the 17 lists of this test", pair] += f in wanted
        if pair == ("Y", "Y"):
            both.add(f)
        if f in wanted:
            versions[f] = r["FORMULARY_VERSION"]
            total[f].add(r["RXCUI"])
            if r["PRIOR_AUTHORIZATION_YN"] == "Y":
                # One code can have several rows. It counts as step therapy if any row has the flag.
                codes[f][r["RXCUI"]] = max(codes[f].get(r["RXCUI"], "N"), r["STEP_THERAPY_YN"])
    lists, rows = [], []
    names = {s["slug"]: s["insurer"] for s in read_csv(ROOT / "data" / "sources.csv")}
    for t in ties:
        f = t["formulary_id"]
        numbers = [people.get(k, "") for k in plans[f]]
        lists.append({"slug": t["slug"], "insurer": names[t["slug"]], "formulary_id": f, "document_date": t["document_date"],
                      "document_version": t["version"], "plan_file_date": PLAN_DATE, "plan_file_version": versions[f],
                      "enrollment_month": ENROLL_MONTH, "plans": len(numbers),
                      "plans_without_enrollment_number": sum(not n.isdigit() for n in numbers),
                      "enrollment": sum(int(n) for n in numbers if n.isdigit()), "codes_on_list": len(total[f]),
                      "codes_with_pa": len(codes[f]), "wrote_rules": t["wrote_rules"], "tie_from": t["tie_from"]})
        rows += [{"slug": t["slug"], "formulary_id": f, "rxcui": c, "step_therapy_flag": s} for c, s in sorted(codes[f].items())]
    write_csv(RESULTS / "flags_in_plan_file.csv", [
        {"lists": g, "prior_authorization_flag": p, "step_therapy_flag": s, "rows": flags[g, (p, s)]}
        for g in ("all lists", "the 17 lists of this test") for p in "YN" for s in "YN"]
        + [{"lists": "number of lists with a row that has both flags", "prior_authorization_flag": "Y", "step_therapy_flag": "Y",
            "rows": len(both)}], ["lists", "prior_authorization_flag", "step_therapy_flag", "rows"])
    write_csv(RESULTS / "lists.csv", lists, list(lists[0]))
    write_csv(RESULTS / "pa_codes.csv", rows, list(rows[0]))
    for x in lists:
        print(x["slug"], x["formulary_id"], "doc v", x["document_version"], "file v", x["plan_file_version"], "plans", x["plans"],
              "people", x["enrollment"], "no number", x["plans_without_enrollment_number"], "PA codes", x["codes_with_pa"])


if __name__ == "__main__":
    main()
