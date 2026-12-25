"""Step 1, second check. Which of all drug lists in the plan file fits each document best?

Every drug code with prior authorization or step therapy on any list is matched to each document. For each list the fit is
2 x (codes with prior authorization that match) / (codes with prior authorization + covered codes that match), in percent.
A right tie has the best fit, or close to the best when an insurer uses nearly the same rules on several lists.
"""
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from common import HERE, RAW, RESULTS, read_csv, read_table_in_zip, write_csv
from matching_rules import Names, Product, load_drugs, match_document


def matched_codes(document):
    drugs = load_drugs()
    names = Names(drugs)
    products, b_or_d = [], []
    for r in read_csv(RESULTS / "rules.csv"):
        if r["document"] == document:
            for text in r["products"].split(" | "):
                (products if r["rule_type"] == "prior authorization" else b_or_d).append(Product(text, r["rule_id"], names, r["rule_name"]))
    return document, {c for c, d in drugs.items() if match_document(d, products, b_or_d, names)[0]}


def main():
    ties = read_csv(HERE / "code" / "document_ties.csv")
    pa, covered = defaultdict(set), defaultdict(set)
    folder = RAW / "plan_file" / "20260916"
    for r in read_table_in_zip(next(folder.glob("basic*.zip")), "|"):
        covered[r["FORMULARY_ID"]].add(r["RXCUI"])
        if r["PRIOR_AUTHORIZATION_YN"] == "Y":
            pa[r["FORMULARY_ID"]].add(r["RXCUI"])
    plan = {}
    for r in read_table_in_zip(next(folder.glob("plan_information*.zip")), "|"):
        plan.setdefault(r["FORMULARY_ID"], r["PLAN_NAME"])
    with ProcessPoolExecutor(10) as pool:
        found = dict(pool.map(matched_codes, sorted({t["document"] for t in ties})))
    rows = []
    for t in ties:
        m = found[t["document"]]
        fit = {f: round(200 * len(m & pa[f]) / (len(pa[f]) + len(m & covered[f])), 1) for f in pa}
        best = sorted(fit, key=lambda f: -fit[f])
        rows.append({"slug": t["slug"], "formulary_id": t["formulary_id"], "tie_from": t["tie_from"], "fit": fit[t["formulary_id"]],
                     "place_among_all_lists": 1 + sum(v > fit[t["formulary_id"]] for v in fit.values()), "lists": len(fit),
                     **{k: v for i in range(3) for k, v in ((f"best_{i + 1}", f"{best[i]} {plan[best[i]]}"), (f"fit_{i + 1}", fit[best[i]]))}})
    write_csv(RESULTS / "tie_check.csv", rows, list(rows[0]))
    for r in sorted(rows, key=lambda r: -r["place_among_all_lists"]):
        print(r["slug"], r["fit"], "place", r["place_among_all_lists"], "|", " | ".join(f"{r[f'best_{i}'][3:40]} {r[f'fit_{i}']}" for i in (1, 2, 3)))


if __name__ == "__main__":
    main()
