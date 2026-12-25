"""Step 10. Four checks for the questions of reviewers, as fixed in PROTOCOL.md before their results were seen.

1. Do the rules ask for more than the FDA label (reading/label/label_answers.csv)?  A follows the label, B stricter than the label,
   C label asks for no earlier drug, D same drug, E no earlier drug really asked, F cannot tell. More than the label = B or C.
2. Strict count: only rules that ask for an earlier drug in all uses named in the rule.
3. People and spending: Medicare Part D Spending by Drug, 2024, joined to the 43 lists by brand and generic name.
4. Cancer drugs: 25 random drugs in 8 companies, read without the insurer and the mark (reading/cancer/).
The main number with fewer rules uses the formula and the interval of step 8.
"""
import csv
import random
import re
from collections import Counter, defaultdict
from common import RAW, RESULTS, read_csv, read_table_in_zip, write_csv
from matching_rules import NO_RULE_B_OR_D
from step4_match import PART_B_OR_D
from step8_check_of_rules import DRAWS, READING, SEED, answers, codes_by_list, main_number

SPENDING = RAW / "spending" / "DSD_PTD_RY26_P04_V10_DY24_BGM.csv"
SALTS = set("""hcl hydrochloride hydrobromide hbr sulfate sulf sodium sod potassium calcium magnesium mesylate maleate tartrate bitartrate
succinate succ fumarate fum phosphate phos acetate besylate citrate bisulfate medoxomil propionate propion furoate er xr sr dr ir hfa xl cr
bromide monohydrate dihydrate hydrate hemihydrate trihydrate nitrate gluconate carbonate axetil proxetil dipropionate diprop valerate valer
acetonide acet tromethamine hyclate anhydrous extended release kwikpen u 100 la etexilate propanediol disoproxil alafenamide pamoate
decanoate lactate chloride tosylate malate olamine mofetil""".split())


def settled(a, b, c):
    return a if a == b else c


def share_with_interval(hits, n):
    """Percent and its 95% interval (Wilson)."""
    p, z = hits / n, 1.959964
    mid, half = (p + z * z / (2 * n)) / (1 + z * z / n), z * ((p * (1 - p) + z * z / (4 * n)) / n) ** 0.5 / (1 + z * z / n)
    return f"{100 * p:.1f}% ({100 * (mid - half):.1f} to {100 * (mid + half):.1f})"


def corrected(asks, mark, rows):
    """The main number when only the rules in `asks` count, and its interval, as in step 8."""
    companies = defaultdict(list)
    for r in rows:
        companies[r[0]].append(r)
    companies = list(companies.values())
    yes, no = [asks[i] for i in mark if mark[i] == "yes"], [asks[i] for i in mark if mark[i] == "no"]
    rnd, draws = random.Random(SEED), []
    for _ in range(DRAWS):
        p, q = sum(rnd.choices(yes, k=len(yes))) / len(yes), sum(rnd.choices(no, k=len(no))) / len(no)
        draws.append(main_number([r for c in rnd.choices(companies, k=len(companies)) for r in c], p, q))
    draws.sort()
    value = main_number(rows, sum(yes) / len(yes), sum(no) / len(no))
    return f"{value:.1f} ({draws[int(0.025 * DRAWS)]:.1f} to {draws[int(0.975 * DRAWS) - 1]:.1f})"


def words(text):
    return re.findall(r"[a-z0-9]+", text.lower())


def bare(text):
    t = [w for w in words(text) if w not in SALTS]
    return tuple(t or words(text))


def name_parts(name):
    """Brand and ingredients of an RxNorm name such as '24 HR paliperidone 6 MG Extended Release Oral Tablet [Invega]'."""
    m = re.search(r"\[([^\]]+)\]\s*$", name)
    parts = []
    for part in re.sub(r"\s*\[[^\]]+\]\s*$", "", name).split(" / "):
        part = re.sub(r"^\d+(?:\.\d+)? (?:HR|ML|ACTUAT|MG)\s+", "", part.strip())
        q = re.match(r"(.+?)\s+\d[\d.,]*\s*(?:MG|MCG|UNT|ML|MEQ|GM|%|MMOL|BAU|IU|AMB|CELLS|PNU|ACTUAT|HR|\[)", part, re.I)
        parts.append(" ".join(bare(q.group(1) if q else re.split(r"\s+\d", part)[0])))
    return tuple(words(m.group(1))) if m else (), tuple(sorted(set(parts)))


class Names:
    """Finds the drug codes for a brand name and a generic name of the spending file."""

    def __init__(self, names):
        self.brands, self.generics, self.first = defaultdict(set), defaultdict(set), defaultdict(list)
        for code, name in names.items():
            brand, parts = name_parts(name)
            (self.brands[brand] if brand else self.generics[parts]).add(code)
        for x in sorted({x for g in self.generics for x in g}):
            self.first[x.split()[0]].append(x)

    def brand(self, name):
        t = tuple(words(name))
        for k in range(len(t), 0, -1):
            if t[:k] in self.brands:
                return self.brands[t[:k]]
            longer = [b for b in self.brands if b[:k] == t[:k]] if k == len(t) else []
            if longer:
                return set().union(*[self.brands[b] for b in longer])
        return set()

    def generic(self, name):
        found = []
        for part in re.split(r"/| and |(?<=[a-z])-(?=[A-Z])", name):
            t = bare(part)
            fits = [x for x in self.first.get(t[0] if t else "", []) if t[:len(x.split())] == tuple(x.split())]
            if not fits:
                return set()
            found.append(max(fits, key=len))
        return self.generics.get(tuple(sorted(set(found))), set())

    def find(self, brand, generic):
        brand, generic = brand.replace("*", ""), generic.replace("*", "")
        if brand.lower().strip() != generic.lower().strip():
            codes = self.brand(brand)
            if codes:
                return codes, "brand"
            a, g = bare(brand), bare(generic.split("/")[0])
            if not self.generic(brand) and a[0][:5] != g[0][:5]:
                return set(), "brand on no list"
            codes = self.generic(brand)
            if codes:
                return codes, "generic"
        codes = self.generic(generic)
        return codes, "generic" if codes else "generic not joined"


def code_sets():
    """For each list of the main count: covered codes without Part B or D drugs, codes with the flag, codes marked yes without the flag."""
    lists = {r["formulary_id"].zfill(8): int(r["enrollment"]) for r in read_csv(RESULTS / "main_count_by_list.csv")}
    covered, flag, out, yes = (defaultdict(set) for _ in range(4))
    folder = RAW / "plan_file" / read_csv(RESULTS / "lists.csv")[0]["plan_file_date"]
    for r in read_table_in_zip(next(folder.glob("basic*.zip")), "|"):
        f = r["FORMULARY_ID"].zfill(8)
        if f in lists:
            covered[f].add(r["RXCUI"])
            if r["STEP_THERAPY_YN"] == "Y":
                flag[f].add(r["RXCUI"])
    group = {r["rule_id"] for r in read_csv(RESULTS / "rules.csv") if r["rule_type"] == "prior authorization" and PART_B_OR_D.search(r["rule_text"])}
    matches = read_csv(RESULTS / "matches.csv")
    printed = {m["rxcui"] for m in matches if m["reason"] == NO_RULE_B_OR_D}
    for m in matches:
        f = m["formulary_id"].zfill(8)
        if f not in lists:
            continue
        if (m["outcome"] == "one rule" and m["rule_id"] in group) or m["reason"] == NO_RULE_B_OR_D or (m["outcome"] == "no rule" and m["rxcui"] in printed):
            out[f].add(m["rxcui"])
        elif m["outcome"] == "one rule" and m["prerequisite_mark"] == "yes" and m["rxcui"] not in flag[f]:
            yes[f].add(m["rxcui"])
    return lists, {f: covered[f] - out[f] for f in lists}, {f: flag[f] - out[f] for f in lists}, yes


def main():
    ripha, alamgir, done = (answers(f) for f in ("answers_ripha_as_given.csv", "answers_alamgir_as_given.csv", "settled.csv"))
    mark = {int(r["no"]): r["insurer_mark"] for r in read_csv(RESULTS / "rules_to_check_key.csv")}
    final = {i: ripha[i] if ripha[i] == alamgir[i] else done[i] for i in mark}
    rows, out = codes_by_list(), []
    add = lambda what, value: out.append({"what": what, "value": value})

    # 1. FDA label
    label = {int(r["no"]): settled(r["reading_a"], r["reading_b"], r["reading_c"]) for r in read_csv(READING / "label" / "label_answers.csv")}
    given = read_csv(READING / "label" / "label_answers.csv")
    cancer_code = {r["rxcui"]: r["cancer_drug"] == "yes" for r in read_csv(RESULTS / "drug_classes.csv")}
    of_rule = defaultdict(list)
    for m in read_csv(RESULTS / "matches.csv"):
        if m["outcome"] == "one rule":
            of_rule[m["rule_id"]].append(cancer_code.get(m["rxcui"], False))
    rule_id = {int(r["no"]): r["rule_id"] for r in read_csv(RESULTS / "rules_to_check_key.csv")}
    cancer = {i: sum(of_rule[rule_id[i]]) * 2 > len(of_rule[rule_id[i]]) or i == 35 for i in label}  # 35 is Jideytro, for lung cancer
    more = {i: label.get(i) in ("B", "C") for i in mark}
    kinds = Counter(label.values())
    add("label: rules compared", len(label))
    add("label: same category in both readings", sum(r["reading_a"] == r["reading_b"] for r in given))
    for k, text in (("C", "label asks for no earlier drug"), ("B", "stricter than the label"), ("A", "follows the label"), ("E", "no earlier drug really asked"), ("D", "same drug"), ("F", "cannot tell")):
        add(f"label: {text}", kinds[k])
    for name, use in (("all rules", list(label)), ("cancer drugs", [i for i in label if cancer[i]]), ("other drugs", [i for i in label if not cancer[i]])):
        add(f"label: ask for more than the label, {name}", f"{sum(more[i] for i in use)} of {len(use)}, {share_with_interval(sum(more[i] for i in use), len(use))}")
    add("main number, only rules that ask for more than the label", corrected(more, mark, rows))

    # 2. Strict count
    add("main number, only rules for all uses of the drug", corrected({i: final[i] == ("YES", "ALL") for i in mark}, mark, rows))
    add("main number, rules for all uses that also ask for more than the label", corrected({i: final[i] == ("YES", "ALL") and more[i] for i in mark}, mark, rows))

    # 3. People and spending
    lists, covered, flag, yes = code_sets()
    names = {r["rxcui"]: r["drug_name"] for r in read_csv(RESULTS / "drug_classes.csv")}
    finder = Names({c: names[c] for c in set().union(*covered.values()) if c in names})
    everyone, seen, drugs = sum(lists.values()), {}, []

    def shares(codes):
        key = frozenset(codes)
        if key not in seen:
            y = f = 0
            for x, people in lists.items():
                here = covered[x] & key
                if here:
                    y, f = y + people * len(here & yes[x]) / len(here), f + people * len(here & flag[x]) / len(here)
            seen[key] = (y / everyone, f / everyone)
        return seen[key]

    with open(SPENDING, encoding="utf-8-sig", newline="") as h:
        for r in csv.DictReader(h):
            if r["Mftr_Name"] != "Overall" or not float(r["Tot_Spndng_2024"] or 0):
                continue
            codes, how = finder.find(r["Brnd_Name"], r["Gnrc_Name"])
            y, f = shares(codes)
            drugs.append({"brand": r["Brnd_Name"], "generic": r["Gnrc_Name"], "joined_by": how, "spending_2024": float(r["Tot_Spndng_2024"]), "fills_2024": int(float(r["Tot_Clms_2024"] or 0)),
                          "people_2024": r["Tot_Benes_2024"], "share_of_enrolled_people_with_insurer_rule": round(y, 4), "share_with_flag": round(f, 4),
                          "cancer_drug": "yes" if codes and 2 * sum(cancer_code.get(c, False) for c in codes) > len(codes) else "no"})
    for name, col in (("spending", "spending_2024"), ("fills", "fills_2024")):
        total = sum(d[col] for d in drugs)
        rule, flagged = sum(d[col] * d["share_of_enrolled_people_with_insurer_rule"] for d in drugs), sum(d[col] * d["share_with_flag"] for d in drugs)
        lost = sum(d[col] for d in drugs if d["joined_by"] == "generic not joined")
        unit, per = ("billion dollars", 1e9) if name == "spending" else ("million fills", 1e6)
        add(f"{name} 2024: total", f"{total / per:.1f} {unit}")
        add(f"{name} 2024: drugs with the flag", f"{100 * flagged / total:.2f}%, {flagged / per:.1f} {unit}")
        add(f"{name} 2024: drugs with an insurer rule and no flag", f"{100 * rule / total:.1f}%, {rule / per:.1f} {unit}")
        add(f"{name} 2024: not joined", f"{100 * lost / total:.1f}%")
    write_csv(RESULTS / "spending_by_drug.csv", sorted(drugs, key=lambda d: -d["spending_2024"] * d["share_of_enrolled_people_with_insurer_rule"]), list(drugs[0]))

    # 4. Cancer drugs by insurer
    text = {r["text_id"]: settled(r["reading_a"], r["reading_b"], r["reading_c"]) for r in read_csv(READING / "cancer" / "cancer_answers.csv")}
    by = defaultdict(list)
    for r in read_csv(READING / "cancer" / "drawn_rules.csv"):
        by[r["company"]].append((r["mark"] == "yes", text[r["text_id"]] == "YES"))
    table = [{"company": k, "drugs": len(v), "marked_yes": sum(a for a, _ in v), "text_asks": sum(b for _, b in v), "same": sum(a == b for a, b in v)} for k, v in by.items()]
    write_csv(RESULTS / "cancer_rules_by_insurer.csv", table, list(table[0]))
    for r in table:
        add(f"cancer, 25 drugs, {r['company']}", f"marked yes {r['marked_yes']}, text asks {r['text_asks']}, mark and text agree {r['same']}")
    write_csv(RESULTS / "four_more_checks.csv", out, ["what", "value"])
    for r in out:
        print(r["what"], "|", r["value"])


if __name__ == "__main__":
    main()
