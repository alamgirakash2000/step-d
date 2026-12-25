"""The check of 20 random matches and 20 random codes without a match, and the wrong matches found among risky ones.

The findings were written after reading each row. The wrong matches come from two searches by AI and were checked against the rule texts. They are not used by any other step, and they do not replace the hand check.
"""
import random
from common import RESULTS, read_csv, write_csv

# (document, rule name, words that the drug name must contain or None, why it is wrong)
WRONG = [
    ("excellus", "verkazia", ("Oral",), "eye drops, the code is an oral form"),
    ("excellus", "hyftor", ("Oral",), "skin gel, the code is an oral form"),
    ("mass_general_brigham", "EOHILIA", ("Inhalation",), "oral suspension, the code is an inhaled form"),
    ("mass_general_brigham", "TOBI INHALER", ("Inhalation Solution",), "inhalation powder, the code is a solution"),
    ("bcbs_north_carolina", "Atopic Dermatitis PA \u2013 Tacrolimus", ("Oral",), "rule for the skin ointment, the code is an oral form"),
    ("bcbs_north_carolina", "Acyclovir Topical PA", ("Injection", "Injectable"), "rule for the skin form, the code is an injection"),
    ("bcbs_michigan", "BUDESONIDE", ("Inhalation",), "tablets, the code is an inhaled form"),
    ("martins_point", "UCERIS", ("Inhalation",), "tablets, the code is an inhaled form"),
    ("humana", "ipratropium bromide - HFA AEROSOL WITH ADAPTER (GRAM)", ("Inhalation Solution",), "inhaler, the code is a solution"),
    *[(s, r, ("0.25 MG", "0.5 MG", "0.75 MG", "everolimus 1 MG"), "cancer rule, the code is a transplant strength")
      for s, r in (("healthspring", "EVEROLIMUS"), ("humana", "everolimus (antineoplastic) - TABLET"), ("wellcare", "EVEROLIMUS"),
                   ("bcbs_north_carolina", "Self - Administered Oncology PA"))]]

# Two rules for the same drug, and the wrong one was chosen: (matched rule, better rule, drug codes, why it is wrong)
WRONG_OF_TWO = [
    ("unitedhealthcare-179", "unitedhealthcare-178", "1655934 1812470", "rule for the granules, the code is a tablet"),
    ("unitedhealthcare-143", "unitedhealthcare-142", "1115464 1115473", "rule for early puberty, the code is the adult product"),
    ("bcbs_tennessee-021", "bcbs_tennessee-238", "313189 314266", "Part B or D group, the code is a skin ointment with its own rule"),
    ("martins_point-026", "martins_point-315", "313189 314266", "Part B or D group, the code is a skin ointment with its own rule"),
    ("humana-267", "humana-268", "2123194", "rule for the prostate, the code is for pulmonary hypertension"),
    ("excellus-115", "excellus-135", "2044966 2044968 2044970 2274813 2274815 2719335 2719337", "rule for low sodium, the code is the kidney product"),
    ("wellcare-113", "wellcare-230", "849827 849833", "rule for the kidney product, the code is for low sodium"),
    ("martins_point-314", "martins_point-185", "1745091", "rule for other skin forms, the code is a patch with its own rule"),
    *[(f"{s}-{a}", f"{s}-{b}", "835809", "rule for another testosterone salt") for s, a, b in (
        ("bcbs_arizona", "271", "272"), ("sanford", "271", "272"), ("quartz", "255", "256"), ("mass_general_brigham", "321", "322"))],
    *[(f"{s}-{a}", f"{s}-{b}", "1873991 1873993 1873995", "rule for the pack with letrozole, the code is Kisqali alone") for s, a, b in (
        ("bcbs_arizona", "130", "129"), ("sanford", "130", "129"), ("quartz", "125", "124"))]]


def main():
    marks = {r["rule_id"]: r["prerequisite_mark"] for r in read_csv(RESULTS / "rules.csv")}
    matches, checked = read_csv(RESULTS / "matches.csv"), {(r["formulary_id"].zfill(8), r["rxcui"]) for r in read_csv(RESULTS / "hand_check_100.csv")}
    rnd = random.Random(20)
    one = [m for m in matches if m["outcome"] == "one rule" and (m["formulary_id"], m["rxcui"]) not in checked]
    none = [m for m in matches if m["outcome"] == "no rule"]
    rows = [("20 random matches", m, "right") for m in rnd.sample(one, 20)]
    rows += [("20 random codes without a match", m, "reason is right") for m in rnd.sample(none, 20)]
    for slug, rule, needed, why in WRONG:
        rows += [("risky matches", m, "wrong: " + why) for m in matches if m["outcome"] == "one rule" and m["slug"] == slug
                 and m["rule_name"] == rule and (needed is None or any(w in m["drug_name"] for w in needed))
                 and (rule not in ("Self - Administered Oncology PA",) or m["ingredients"] == "everolimus")]
    changed = 0
    for rule, better, codes, why in WRONG_OF_TWO:
        for m in matches:
            if m["rule_id"] == rule and m["rxcui"] in codes.split():
                changed += marks[rule] != marks[better]
                rows.append(("risky matches", m, f"wrong: {why}. Better rule: {better}, marked {marks[better]}"))
    keep = ("slug", "wrote_rules", "rxcui", "drug_name", "outcome", "reason", "rule_name", "matched_products", "prerequisite_mark")
    write_csv(RESULTS / "own_check.csv", [{"part": p, **{k: m[k] for k in keep}, "finding": f} for p, m, f in rows], ["part", *keep, "finding"])
    wrong = [m for p, m, _ in rows if p == "risky matches"]
    held = [m for m in wrong if m["wrote_rules"] == "no"]
    write_csv(RESULTS / "own_check_summary.csv", [
        {"check": "random matches that are right", "number": 20, "of": 20},
        {"check": "random codes without a match with the right reason", "number": 20, "of": 20},
        {"check": "wrong matches found on lists not used to write the rules", "number": len(held),
         "of": sum(m["outcome"] == "one rule" and m["wrote_rules"] == "no" for m in matches)},
        {"check": "wrong matches found on lists used to write the rules", "number": len(wrong) - len(held),
         "of": sum(m["outcome"] == "one rule" and m["wrote_rules"] == "yes" for m in matches)},
        {"check": "wrong matches found that the insurer marks yes", "number": sum(m["prerequisite_mark"] == "yes" for m in wrong),
         "of": len(wrong)},
        {"check": "wrong matches found where the right rule has another mark", "number": changed, "of": len(wrong)}], ["check", "number", "of"])


if __name__ == "__main__":
    main()
