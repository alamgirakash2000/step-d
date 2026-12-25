"""Step 2. Read each PDF into one row for each rule. The mark is taken from the text as printed."""
import re
import pypdfium2 as pdfium
from common import RAW, RESULTS, ROOT, one_line, read_csv, write_csv

FIELDS = ["insurer", "slug", "rule_id", "rule_name", "products", "prerequisite_mark", "rule_text", "page",
          "formulary_id", "version", "document_date", "rule_type"]
MARK = re.compile(r"Prerequisite\s+Therapy\s+Required\s*:?\s*(?:(Yes|No)\b|Criteria\s+DOES\s+(NOT\s+)?require\s+use\s+of\s+a\s+"
                  r"prerequisite\s+Part\s+D\s+drug\.?)")
BULLET = "\u2022"
# Lines that are printed at the top or bottom of the pages, not part of a rule.
PAGE_LINE = re.compile(
    r"^(Page \d+ of \d+|\d{1,3}|\d{2}/\d{2}/\d{4}(\s+\d{1,3})?|Formulary ID:? .*|Last Updated:?.*|Effective( Date)?:? \S+.*|"
    r"H5119_PA01_2026_C.*|Y0040_ ?GHHJPMNES_C.*|Prior Authorization Criteria|Step Therapy Criteria|PA Criteria|"
    r"Updated (\d\d/)?\d\d/\d{4}( MAPD CLASSIC 2026)? \d+|\d{4} Prior Authorization Criteria|"
    r"Y0001_NR_\S+|.{0,3}2026 Aetna Inc\.\s*\d*|2026 MCORE)$")


def page_lines(path):
    """All lines of a PDF as (page number, line), without the page headers and footers."""
    pdf, out, step_pages = pdfium.PdfDocument(path), [], 0
    for number in range(len(pdf)):
        text = pdf[number].get_textpage().get_text_range()
        text = re.sub("[\ufffe\u00ad\x02]\\s*", "-", text).replace("\t", " ").replace("\u00a0", " ")
        lines = [re.sub(r" +", " ", x).strip() for x in text.split("\n")]
        lines = [x for x in lines if x]
        if any(x == "Step Therapy Criteria" for x in lines[:4]):  # a separate step therapy part, not prior authorization
            step_pages += 1
            continue
        edge = 6
        for i, x in enumerate(lines):
            if (i < edge or i >= len(lines) - edge) and PAGE_LINE.match(x):
                continue
            out.append((number + 1, x))
    return pdf, out, step_pages


def make_rule(name, products, lines):
    text = "\n".join(x for _, x in lines)
    m = MARK.search(text)
    mark = "missing" if not m else (m[1].lower() if m[1] else ("no" if m[2] else "yes"))
    return {"rule_name": one_line(name), "products": products, "prerequisite_mark": mark, "rule_text": one_line(text),
            "page": lines[0][0]}


def split_bullets(lines):
    text = " ".join(lines)
    if BULLET in text:
        return " | ".join(one_line(x) for x in text.split(BULLET) if x.strip())
    return " | ".join(x for x in lines)


def read_products_affected(lines):
    """Layout with `Products Affected`, then `PA Criteria`. The rule name is printed above the products."""
    heads = [i for i, (_, x) in enumerate(lines) if x.startswith("Products Affected")]
    # Some files end with a list of drugs that may be paid by Part B or Part D. It has `Details` and no criteria table.
    lists = []
    for n, i in enumerate(heads):
        near = [x for _, x in lines[i:heads[n + 1] if n + 1 < len(heads) else len(lines)]]
        if "Details" in near and not any(x.startswith("PA Criteria") for x in near):
            k = near.index("Details")
            rule = make_rule(lines[i - 1][1], split_bullets([x for x in [near[0][17:].strip()] + near[1:k] if x]), lines[i:i + k + 6])
            lists.append({**rule, "rule_type": "Part B or D list"})
    heads = [i for n, i in enumerate(heads)
             if any(re.match(r"(PA Criteria )?Criteria Details|PA Criteria", x)
                    for _, x in lines[i:(heads[n + 1] if n + 1 < len(heads) else i + 400)])]
    starts, names = [], []
    for n, i in enumerate(heads):
        low = heads[n - 1] + 1 if n else 0
        body = "\n".join(x for _, x in lines[low:i])
        ends = [m.end() for m in MARK.finditer(body)]
        after = [x for x in (body[ends[-1]:] if ends else "").split("\n") if x.strip()]
        name = " ".join(after) if n and after else (lines[i - 1][1] if i else "")
        starts.append(i - (len(after) if n and after else (1 if i else 0)))
        names.append(name)
    rules = []
    for n, i in enumerate(heads):
        end = starts[n + 1] if n + 1 < len(heads) else len(lines)
        part = lines[i:end]
        cut = next(k for k, (_, x) in enumerate(part) if re.match(r"(PA Criteria )?Criteria Details|PA Criteria", x))
        products = [part[0][1][len("Products Affected"):].strip()] + [x for _, x in part[1:cut]]
        if n + 1 == len(heads):  # stop the last rule at its mark, before the index
            text = ""
            for k, (_, x) in enumerate(part):
                text += x + "\n"
                if MARK.search(text + " "):
                    if not re.search(r"DOES", text) or text.rstrip().endswith("drug."):
                        part = part[:k + 1]
                        break
        rules.append(make_rule(names[n], split_bullets([x for x in products if x]), part))
    return rules + lists


def two_columns(page):
    """Community First prints the products in two columns. Read the left column, then the right column."""
    text = page.get_textpage()
    boxes = [text.get_rect(i) for i in range(text.count_rects())]
    words = [(one_line(text.get_text_bounded(*x)), x) for x in boxes]
    top = next(x[1] for w, x in words if w.endswith("roducts Affected"))
    bottom = next(x[3] for w, x in words if w == "PA Criteria")
    products = []
    for left, right in ((0, 400), (400, page.get_width())):
        column = text.get_text_bounded(left, bottom + 1, right, top - 1)
        products += [one_line(x) for x in column.split("\n") if x.strip()]
    return products


def read_community_first(lines, pdf):
    """`Products Affected` without a rule name and without a mark. Each rule starts on a new page."""
    heads = [i for i, (_, x) in enumerate(lines) if x == "Products Affected"]
    rules = []
    for n, i in enumerate(heads):
        part = lines[i:heads[n + 1] if n + 1 < len(heads) else len(lines)]
        cut = next(k for k, (_, x) in enumerate(part) if x.startswith("PA Criteria"))
        if len({p for p, _ in part[:cut + 1]}) == 1:
            products = " | ".join(two_columns(pdf[part[0][0] - 1]))
        else:
            products = " | ".join(x for _, x in part[1:cut])
        rules.append(make_rule(products.split(" | ")[0], products, part))
    return rules


def read_groups(lines):
    """Layout with `Prior Authorization Group` and `Drug Names`."""
    heads = [i for i, (_, x) in enumerate(lines) if x.startswith("Prior Authorization Group")]
    rules = []
    for n, i in enumerate(heads):
        part = lines[i:heads[n + 1] if n + 1 < len(heads) else len(lines)]
        text = "\n".join(x for _, x in part)
        m = re.search(r"Prior Authorization Group(?: Description:)?(.*?)Drug Names?(?:\(s\))?:?(.*?)"
                      r"(?:PA Indication Indicator|Indications:)", text, re.S)
        names = one_line(m[2])
        if "Description:" in part[0][1]:  # North Carolina prints one drug on each line, others use commas
            products = " | ".join(x.strip() for x in m[2].split("\n") if x.strip())
        else:
            products = " | ".join(x.strip() for x in names.split(",") if x.strip())
        rules.append(make_rule(m[1], products, part))
    return rules


def read_humana(lines):
    """Humana prints `drug - FORM` above the criteria table and no mark."""
    first = next(i for i, (_, x) in enumerate(lines) if x.startswith("2026 Basic PDP"))  # the note on the first page
    last = next(i for i, (_, x) in enumerate(lines) if i >= first and "Humana.com" in x)
    lines = lines[:first] + lines[last + 1:]
    heads = [i for i, (_, x) in enumerate(lines) if x.startswith("PA Criteria Criteria Details")]
    starts = []
    for n, i in enumerate(heads):
        k = i - 1
        while k > 0 and k > (heads[n - 1] if n else 0) and not re.match(r"Prerequisite( Therapy)?$|Part B|Therapy$|Required$", lines[k - 1][1]):
            k -= 1
        starts.append(k)
    rules = []
    for n, i in enumerate(heads):
        name = " ".join(x for _, x in lines[starts[n]:i])
        part = lines[starts[n]:starts[n + 1] if n + 1 < len(heads) else len(lines)]
        rules.append(make_rule(name, one_line(name), part))
    return rules


def read_document(source, info):
    path = RAW / "insurer_documents" / f"{source['slug']}.pdf"
    pdf, lines, step_pages = page_lines(path)
    reader = {"groups": read_groups, "humana": read_humana, "community_first": read_community_first}.get(info["layout"], read_products_affected)
    rules = reader(lines, pdf) if info["layout"] == "community_first" else reader(lines)
    for n, r in enumerate(rules, 1):
        r.update(insurer=source["insurer"], slug=source["slug"], rule_id=f"{source['slug']}-{n:03d}",
                 formulary_id=info["printed_formulary_id"], version=info["version"], document_date=info["document_date"])
        r.setdefault("rule_type", "prior authorization")
    return rules, step_pages


def main():
    info = {r["slug"]: r for r in read_csv(ROOT / "experiments/02_matching_test/code/document_ties.csv")}
    every = []
    for source in read_csv(ROOT / "data" / "sources.csv"):
        if source["slug"] not in info:  # documents added later for the full study
            continue
        if not (RAW / "insurer_documents" / f"{source['slug']}.pdf").exists():
            print("missing file", source["slug"])
            continue
        rules, step_pages = read_document(source, info[source["slug"]])
        every += rules
        rules = [r for r in rules if r["rule_type"] == "prior authorization"]
        count = {k: sum(r["prerequisite_mark"] == k for r in rules) for k in ("yes", "no", "missing")}
        print(f"{source['slug']:22} rules {len(rules):4}  {count}  step therapy pages left out {step_pages}")
    write_csv(RESULTS / "rules.csv", every, FIELDS)


if __name__ == "__main__":
    main()
