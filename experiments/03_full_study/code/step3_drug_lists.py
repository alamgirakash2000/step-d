"""Step 3. For each drug list with a document: people enrolled, kind of plan, parent company, covered codes and codes with prior authorization.

Two lists count as the same drug list when all codes, tiers and flags are the same.
"""
import hashlib
from collections import Counter, defaultdict
from common import RAW, RESULTS, HERE, read_csv, read_table_in_zip, write_csv

PLAN_DATE, ENROLL_MONTH = "20260916", "2026-12"
COLUMNS = ("RXCUI", "TIER_LEVEL_VALUE", "PRIOR_AUTHORIZATION_YN", "STEP_THERAPY_YN")


def main():
    folder = RAW / "plan_file" / PLAN_DATE
    ties = read_csv(HERE / "code" / "document_ties.csv")
    plans = defaultdict(dict)
    for r in read_table_in_zip(next(folder.glob("plan_information*.zip")), "|"):
        plans[r["FORMULARY_ID"]][(r["CONTRACT_ID"], r["PLAN_ID"].zfill(3))] = r["PLAN_NAME"]
    people, parent = {}, {}
    for r in read_table_in_zip(RAW / "enrollment" / f"{ENROLL_MONTH}.zip", ","):
        k = (r["Contract Number"], r["Plan ID"].zfill(3))
        people[k], parent[k] = r["Enrollment"], r["Parent Organization"]

    def count(f):
        return sum(int(people[k]) for k in plans[f] if people.get(k, "").isdigit())

    everyone = sum(count(f) for f in plans)
    wanted = {t["formulary_id"] for t in ties}
    covered, content = defaultdict(dict), defaultdict(set)
    for r in read_table_in_zip(next(folder.glob("basic*.zip")), "|"):
        f = r["FORMULARY_ID"]
        if f in wanted:
            # One code can have several rows. A flag counts if any row has it.
            old = covered[f].get(r["RXCUI"], ("N", "N"))
            covered[f][r["RXCUI"]] = (max(old[0], r["PRIOR_AUTHORIZATION_YN"]), max(old[1], r["STEP_THERAPY_YN"]))
            content[f].add(tuple(r.get(c, "") for c in COLUMNS))
    first, lists, pa, flagged = {}, [], [], []
    for t in sorted(ties, key=lambda t: -count(t["formulary_id"])):
        f, codes = t["formulary_id"], covered[t["formulary_id"]]
        mark = hashlib.sha256(repr(sorted(content[f])).encode()).hexdigest()
        kinds = {"stand-alone" if c.startswith("S") else "Medicare Advantage" for c, _ in plans[f]}
        owner = Counter()
        for k in plans[f]:
            owner[parent.get(k, "")] += int(people[k]) if people.get(k, "").isdigit() else 0
        lists.append({"slug": t["slug"], "document": t["document"], "insurer": t["insurer"], "parent_company": owner.most_common(1)[0][0],
                      "formulary_id": f, "plan_kind": kinds.pop() if len(kinds) == 1 else "both",
                      "enrollment": count(f), "enrollment_month": ENROLL_MONTH, "plans": len(plans[f]),
                      "plans_without_enrollment_number": sum(not people.get(k, "").isdigit() for k in plans[f]),
                      "percent_of_people": round(100 * count(f) / everyone, 2),
                      "covered_codes": len(codes), "codes_with_pa": sum(a == "Y" for a, _ in codes.values()),
                      "codes_with_step_therapy": sum(s == "Y" for _, s in codes.values()), "same_drug_list_as": first.get(mark, ""),
                      "plan_file_date": PLAN_DATE, "document_date": t["document_date"], "document_version": t["version"], "tie_from": t["tie_from"]})
        first.setdefault(mark, t["slug"])
        pa += [{"slug": t["slug"], "formulary_id": f, "rxcui": c, "step_therapy_flag": s} for c, (a, s) in sorted(codes.items()) if a == "Y"]
        flagged += [{"slug": t["slug"], "formulary_id": f, "rxcui": c, "prior_authorization_flag": a} for c, (a, s) in sorted(codes.items()) if s == "Y"]
    write_csv(RESULTS / "lists.csv", lists, list(lists[0]))
    write_csv(RESULTS / "pa_codes.csv", pa, list(pa[0]))
    write_csv(RESULTS / "step_therapy_codes.csv", flagged, list(flagged[0]))
    write_csv(RESULTS / "people.csv", [{"group": "people in all plans of the plan file", "people": everyone, "percent": 100.0},
                                       {"group": "people in plans with a saved document", "people": sum(x["enrollment"] for x in lists),
                                        "percent": round(100 * sum(x["enrollment"] for x in lists) / everyone, 1)}], ["group", "people", "percent"])
    for x in lists:
        print(x["slug"], x["formulary_id"], x["plan_kind"], x["enrollment"], "PA", x["codes_with_pa"], "same as", x["same_drug_list_as"] or "-")


if __name__ == "__main__":
    main()
