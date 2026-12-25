"""Step 1. Look in every saved document for what ties it to a drug list: printed formulary ID, version, date, plan year.

The search for the documents is written down in results/document_search. This check does not trust it, it reads the PDF again.
"""
import re, sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import pypdfium2 as pdfium
from common import RAW, RESULTS, read_csv, write_csv

FOLDER = RAW / "insurer_documents"


def look(name):
    pdf = pdfium.PdfDocument(FOLDER / name)
    pages = [re.sub(r"\s+", " ", pdf[i].get_textpage().get_text_range()) for i in range(len(pdf))]
    text = " ".join(pages)
    title = pdf.get_metadata_dict().get("Title", "")
    ids = Counter(re.findall(r"(?:Formulary|FID|Form\.?)\s*(?:ID|#|Number)?\s*:?\s*(?:000)?(26\d{3})\b", text, re.I)) + Counter(re.findall(r"\b000(2[67]\d{3})\b", text))
    marks = len(re.findall(r"Prerequisite\s+Therapy\s+Required|DOES\s+(?:NOT\s+)?require\s+use\s+of\s+a\s+prerequisite", text, re.I))
    dates = Counter(re.findall(r"(?:Last\s+Updated?|Updated|Effective(?:\s+Date)?|Revised|Revision Date|Current as of)\s*:?\s*(?:on\s+)?((?:\d{1,2}/)?\d{1,2}/\d{2,4}|[A-Z][a-z]+ (?:\d{1,2}, )?20\d\d)", text, re.I))
    return {"file": name, "pages": len(pdf), "empty_pages": sum(len(p) < 20 for p in pages), "printed_ids": " ".join(f"{i}({n})" for i, n in ids.most_common(4)),
            "ids_in_title": " ".join(re.findall(r"2[67]\d{3}", title)), "title": title[:80],
            "versions": " ".join(dict(Counter(re.findall(r"Version:?\s*(\d{1,3})\b", text)).most_common(3))),
            "dates": " ".join(f"{d}({n})" for d, n in dates.most_common(3)),
            "years": " ".join(f"{y}({n})" for y, n in Counter(re.findall(r"\b(202[5-8])\b", text)).most_common(4)),
            "marks": marks, "criteria_tables": len(re.findall(r"Age Restrictions?", text)), "first_words": pages[0][:160]}


if __name__ == "__main__":
    names = sorted(p.name for p in FOLDER.glob("*.pdf"))
    with ProcessPoolExecutor(8) as pool:
        rows = list(pool.map(look, names))
    write_csv(RESULTS / "document_check.csv", rows, list(rows[0]))
    sys.stdout.reconfigure(encoding="utf-8")
    for r in rows:
        print(r["file"], "|", r["pages"], "p | printed", r["printed_ids"], "| title", r["ids_in_title"], "| v", r["versions"], "|", r["dates"], "|", r["years"], "| marks", r["marks"], "of", r["criteria_tables"], "|", r["first_words"][:70])
