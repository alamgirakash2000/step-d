"""Shared paths and small helpers."""
import csv, io, re, zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
ROOT = HERE.parents[1]
RAW = ROOT / "data" / "raw"
RESULTS = HERE / "results"
RESULTS.mkdir(exist_ok=True)


def write_csv(path, rows, fields):
    with open(path, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fields)
        w.writeheader()
        w.writerows(rows)


def read_csv(path):
    with open(path, newline="", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def read_table_in_zip(path, delimiter):
    """Rows of the one data table inside a zip."""
    with zipfile.ZipFile(path) as z:
        name = [n for n in z.namelist() if n.lower().endswith((".txt", ".csv")) and "read_me" not in n.lower()][0]
        with z.open(name) as f:
            yield from csv.DictReader(io.TextIOWrapper(f, encoding="latin-1"), delimiter=delimiter)


def one_line(text):
    return re.sub(r"\s+", " ", text).strip()
