"""Step 2. Read each PDF into one row for each rule. The mark is taken from the text as printed."""
import re
from concurrent.futures import ProcessPoolExecutor
import pypdfium2 as pdfium
from common import HERE, RAW, RESULTS, one_line, read_csv, write_csv

FIELDS = ["insurer", "document", "rule_id", "rule_name", "products", "prerequisite_mark", "rule_text", "page",
          "formulary_id", "version", "document_date", "rule_type"]
MARK = re.compile(r"Prerequisite\s+Therapy\s+Required\s*:?\s*(?:(Yes|No)\b|Criteria\s+DOES\s+(NOT\s+)?require\s+use\s+of\s+a\s+"
                  r"prerequisite\s+Part\s+D\s+drug\.?)")
BULLET = "\u2022"
# Lines that are printed at the top or bottom of the pages, not part of a rule.
PAGE_LINE = re.compile(
    r"^(Page \d+ of \d+|\d{1,3}|\d{2}/\d{2}/\d{4}(\s+\d{1,3})?|Formulary ID:? .*|Last Updated:?.*|Effective( Date)?:? \S+.*|"
    r"H5119_PA01_2026_C.*|Y0040_ ?GHHJPMNES_C.*|Prior Authorization Criteria|Step Therapy Criteria|PA Criteria|"
    r"Updated (\d\d/)?\d\d/\d{4}( MAPD CLASSIC 2026)? \d+|\d{4} Prior Authorization Criteria|"
    r"Y0001_NR_\S+|.{0,3}2026 Aetna Inc\.\s*\d*|2026 (MCORE|MCSNP|PPREF|PSAVE)|"
    r"Health Alliance Plan 2026|Date Effective: \S+|Health Alliance Plan 2026 Date Effective: \S+|MCS Classicare Formulary \d - Formulary ID: \d+|Y0114_\S+ EFFECTIVE DATE \S+|\d+MUMENMUB.*|Updated \d\d/\d{4})$")


def text_by_position(page):
    """Text of a page with the line breaks taken from the position of the letters. Some files cut or join names otherwise."""
    text, out, before = page.get_textpage(), [], None
    whole = text.get_text_range()
    if text.count_chars() != len(whole):  # the letters and the positions do not line up, so keep the text as it is
        return whole
    for i, c in enumerate(whole):
        if c in "\r\n":
            continue
        left, bottom, right, top = text.get_charbox(i, loose=True)
        if before and right > left:
            new_line = abs(bottom - before[1]) > 4
            if new_line:
                while out and out[-1] == " ":
                    out.pop()
                out.append("\n")
            elif left - before[2] > 1.5 and out[-1] != " ":
                out.append(" ")
        out.append(c)
        if right > left and c != " ":
            before = (left, bottom, right)
    return "".join(out)


def page_lines(path, by_position=False):
    """All lines of a PDF as (page number, line), without the page headers and footers."""
    pdf, out, step_pages = pdfium.PdfDocument(path), [], 0
    for number in range(len(pdf)):
        text = text_by_position(pdf[number]) if by_position else pdf[number].get_textpage().get_text_range()
        text = re.sub(r"Y0114_\S+\s+EFFECTIVE DATE\s+\S+\s+\d+MUMENMUB[^\n]*", "", text)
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
    """Community First prints the products in two columns. Read the left column, then the right column.
    A long list can run over several pages, so the part on this page can start at the top or end at the bottom of the page.
    """
    text = page.get_textpage()
    boxes = [text.get_rect(i) for i in range(text.count_rects())]
    words = [(one_line(text.get_text_bounded(*x)), x) for x in boxes]
    top = next((x[1] for w, x in words if w.endswith("roducts Affected")), page.get_height())
    bottom = next((x[3] for w, x in words if w == "PA Criteria"), 0)
    products = []
    for left, right in ((0, 400), (400, page.get_width())):
        column = text.get_text_bounded(left, bottom + 1, right, top - 1)
        products += [one_line(x) for x in column.split("\n") if x.strip() and not PAGE_LINE.match(one_line(x))]
    joined = []
    for x in products:  # a note such as (New Starts Only) can run over to the next line
        tail = re.match(r"(Only\)|Starts Only\))\s*", x)
        if tail and joined:
            joined[-1] += " " + tail[1]
            x = x[tail.end():]
        if x:
            joined.append(x)
    return joined


def read_community_first(lines, pdf):
    """`Products Affected` without a rule name and without a mark. Each rule starts on a new page."""
    heads = [i for i, (_, x) in enumerate(lines) if x == "Products Affected"]
    rules = []
    for n, i in enumerate(heads):
        part = lines[i:heads[n + 1] if n + 1 < len(heads) else len(lines)]
        cut = next(k for k, (_, x) in enumerate(part) if x.startswith("PA Criteria"))
        pages = range(part[0][0], part[cut][0] + 1)
        products = " | ".join(x for p in pages for x in two_columns(pdf[p - 1]))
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
    # The note on the first page starts with the name of the drug list, one line above the formulary ID.
    first = next(i for i, (_, x) in enumerate(lines) if re.match(r"Formulary ID \d+ Version", x)) - 1
    last = next(i for i, (_, x) in enumerate(lines) if i >= first and "Humana.com" in x)
    lines = lines[:first] + lines[last + 1:]
    heads = [i for i, (_, x) in enumerate(lines) if x.startswith("PA Criteria Criteria Details")]
    starts = []
    for n, i in enumerate(heads):
        k = i - 1
        while k > 0 and k > (heads[n - 1] if n else 0) and not re.match(r"Prerequisite( Therapy)?$|Part B|Therapy$|Required$|[01]$|Pending CMS Review$", lines[k - 1][1]):
            k -= 1
        starts.append(k)
    rules = []
    for n, i in enumerate(heads):
        name = " ".join(x for _, x in lines[starts[n]:i])
        part = lines[starts[n]:starts[n + 1] if n + 1 < len(heads) else len(lines)]
        rules.append(make_rule(name, one_line(name), part))
    return rules


def read_blocks(lines, head, stop, name_above):
    """Layouts of SCAN, MMM and Kaiser: a line `head` with the products behind it, up to the line `stop`.
    The rule name is the line above. Kaiser prints one name above several blocks, so the name is kept until the next one.
    """
    heads = [i for i, (_, x) in enumerate(lines) if re.match(head, x)]
    rules, name = [], ""
    for n, i in enumerate(heads):
        end = heads[n + 1] - 1 if n + 1 < len(heads) else len(lines)
        above = lines[i - 1][1] if i else ""
        if name_above or re.fullmatch(r"[A-Z0-9 ,/&()'\-]+", above):
            name = above
        part = lines[i:end]
        cut = next(k for k, (_, x) in enumerate(part) if re.match(stop, x))
        products = []
        for x in [re.sub(head, "", part[0][1]).strip()] + [x for _, x in part[1:cut]]:
            # A line that starts with a number, a small unit or a comma belongs to the line before.
            if products and (re.match(r"[\d,(]|(mg|mcg|ml|gm|unit)\b", x, re.I) or products[-1].endswith((",", "-", "/"))):
                products[-1] += " " + x
            elif x:
                products.append(x)
        rules.append(make_rule(name, " | ".join(products), part))
    return rules


def read_scan(lines):
    return read_blocks(lines, r"Affected Drugs$", r"Covered Uses", True)


def read_mmm(lines):
    return read_blocks(lines, r"Drugs$", r"Exclusion Criteria", True)


def read_kaiser(lines):
    rules = read_blocks(lines, r"Drug Products Affected:\s*", r"Covered Uses", False)
    for r in rules:
        r["products"] = " | ".join(x.strip() for x in r["products"].replace(" | ", " ").split(",") if x.strip())
    return rules


def read_geisinger(lines):
    """`MEDICATION(S)` with drugs in capital letters. The mark is printed as YES, NO or N/A. N/A is not a yes and not a no, so it is missing."""
    lines = [(p, x) for p, x in lines if not re.match(r"PAGE \d+ LAST UPDATED", x)]
    rules = read_blocks(lines, r"MEDICATION\(S\)$", r"PA INDICATION INDICATOR|DETAILS", True)
    for r in rules:
        r["rule_name"] = re.sub(r"\s*\(GHP\s?2026\)", "", r["rule_name"])
        r["products"] = " | ".join(x.strip() for x in r["products"].replace(" | ", " ").split(",") if x.strip())
        m = re.search(r"PREREQUISITE THERAPY REQUIRED (YES|NO|N/A)", r["rule_text"])
        r["prerequisite_mark"] = m[1].lower() if m and m[1] != "N/A" else "missing"
        if "PA INDICATION INDICATOR" not in r["rule_text"]:
            r["rule_type"] = "Part B or D list"
    return rules


READERS = {"geisinger": read_geisinger, "groups": read_groups, "humana": read_humana, "community_first": read_community_first, "scan": read_scan, "mmm": read_mmm,
           "kaiser": read_kaiser, "products_affected": read_products_affected}


def read_document(tie):
    """Rules of one document. `tie` is a row of document_ties.csv."""
    pdf, lines, step_pages = page_lines(RAW / "insurer_documents" / f"{tie['document']}.pdf", tie["layout"] == "groups")
    reader = READERS[tie["layout"]]
    rules = reader(lines, pdf) if tie["layout"] == "community_first" else reader(lines)
    for n, r in enumerate(rules, 1):
        r.update(insurer=tie["insurer"], document=tie["document"], rule_id=f"{tie['document']}-{n:03d}",
                 formulary_id=tie["printed_formulary_id"], version=tie["version"], document_date=tie["document_date"])
        r.setdefault("rule_type", "prior authorization")
    return rules, step_pages


def main():
    ties = {r["document"]: r for r in reversed(read_csv(HERE / "code" / "document_ties.csv"))}  # one document can serve several lists
    every, counts = [], []
    with ProcessPoolExecutor(8) as pool:
        for tie, (rules, step_pages) in zip(ties.values(), pool.map(read_document, ties.values())):
            every += rules
            pa = [r for r in rules if r["rule_type"] == "prior authorization"]
            counts.append({"document": tie["document"], "layout": tie["layout"], "rules": len(pa),
                           **{k: sum(r["prerequisite_mark"] == k for r in pa) for k in ("yes", "no", "missing")},
                           "part_b_or_d_lists": len(rules) - len(pa), "step_therapy_pages_left_out": step_pages})
    every.sort(key=lambda r: r["rule_id"])
    counts.sort(key=lambda r: r["document"])
    write_csv(RESULTS / "rules.csv", every, FIELDS)
    write_csv(RESULTS / "rule_counts.csv", counts, list(counts[0]))
    for c in counts:
        print(*c.values())


if __name__ == "__main__":
    main()
