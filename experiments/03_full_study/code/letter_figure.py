"""Draws the figure of the letter: covered drug-formulary combinations that require a prerequisite drug, by insurer.
Reads results/main_count_by_group.csv and results/humana_by_list.csv, writes results/letter_figure.png and results/letter_figure.pdf (the file for the journal)."""
import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D

RESULTS = Path(__file__).resolve().parents[1] / "results"
NAMES = {'Centene Corporation': 'Wellcare',
         'UnitedHealth Group, Inc.': 'UnitedHealthcare',
         'CVS Health Corporation': 'Aetna and SilverScript',
         'Health Care Service Corporation': 'HealthSpring',
         'Devoted Health, Inc.': 'Devoted Health',
         'Elevance Health, Inc.': 'Elevance Health (3 insurers)',
         'MHH Healthcare, L.P.': 'MCS Classicare',
         'Corewell Health': 'Priority Health',
         'Lifetime Healthcare, Inc.': 'Excellus BlueCross BlueShield',
         'Healthfirst, Inc.': 'Healthfirst',
         'Molina Healthcare, Inc.': 'Molina Healthcare',
         'Blue Cross Blue Shield of Michigan Mutual Ins. Co.': 'Blue Cross Blue Shield of Michigan',
         'Elevance Health, Inc. & BCBSMA & BCBSRI & BCBSVT': 'Blue MedicareRx',
         'Clover Health Holdings, Inc.': 'Clover Health',
         'Point32Health, Inc.': 'Tufts Medicare Preferred',
         'Henry Ford Health System': 'HAP',
         'Trinity Health Corporation': 'Trinity Health',
         'Risant Health, Inc.': 'Geisinger',
         'Independence Health Group, Inc.': 'Independence Blue Cross',
         'UPMC Health System': 'UPMC',
         'University of Wisconsin Hospitals and Clincs Autho': 'Quartz',
         'Mass General Brigham Incorporated': 'Mass General Brigham Health Plan',
         "Martin's Point Health Care, Inc.": "Martin's Point Health Care",
         'Contra Costa Health Services': 'Contra Costa Health Plan'}
BLUE = "#1F4E8C"


def read_csv(path):
    with open(path, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def rows():
    out = [(NAMES.get(r["value"], r["value"]), int(r["enrollment"]), float(r["weighted_flag_alone"]), float(r["weighted_flag_or_insurer_rule"]), False)
           for r in read_csv(RESULTS / "main_count_by_group.csv") if r["group"] == "insurer"]
    h = read_csv(RESULTS / "humana_by_list.csv")
    people = sum(int(r["enrollment"]) for r in h)
    flag = 100 * sum(int(r["enrollment"]) * int(r["flag_alone"]) / int(r["covered_codes"]) for r in h) / people
    both = 100 * sum(int(r["enrollment"]) * (int(r["flag_alone"]) + int(r["ai_yes"])) / int(r["covered_codes"]) for r in h) / people
    out.append(("Humana", people, round(flag, 1), round(both, 1), True))
    return sorted(out, key=lambda r: -r[1])


def main():
    plt.rcParams.update({"font.family": "sans-serif", "font.sans-serif": ["Arial", "Helvetica", "DejaVu Sans"], "font.size": 9, "axes.labelsize": 9,
                         "xtick.labelsize": 8, "axes.spines.top": False, "axes.spines.right": False, "axes.spines.left": False, "legend.frameon": False, "pdf.fonttype": 42})
    data = rows()
    fig, ax = plt.subplots(figsize=(6.9, 5.6), layout="constrained")
    ys = list(range(len(data)))[::-1]
    side = ax.get_yaxis_transform()
    for y, (name, people, flag, both, read_by_ai) in zip(ys, data):
        ax.plot([flag, both], [y, y], color="#B9C3D0", lw=1.6, zorder=1)
        ax.plot(flag, y, "o", ms=5.2, mfc="white", mec=BLUE, mew=1.2, zorder=3)
        ax.plot(both, y, "D" if read_by_ai else "o", ms=5.0 if read_by_ai else 5.8, color=BLUE, zorder=3)
        ax.text(1.13, y, f"{people:,}".replace(",", "\u2009") if people >= 10000 else str(people), transform=side, ha="right", va="center", fontsize=8.5)
    ax.text(1.13, len(data) + 0.05, "Enrollees, No.", transform=side, ha="right", va="bottom", fontsize=8.5)
    ax.set_yticks(ys)
    ax.set_yticklabels([r[0] for r in data])
    ax.tick_params(axis="y", length=0, labelsize=8.5)
    ax.set_ylim(-0.7, len(data) - 0.3)
    ax.set_xlim(-0.6, 16)
    ax.set_xticks([0, 4, 8, 12, 16])
    ax.set_xlabel("Drug-formulary combinations requiring a prerequisite drug, %")
    ax.grid(axis="x", color="#E3E6EA", lw=0.7)
    ax.set_axisbelow(True)
    fig.legend(handles=[Line2D([], [], ls="", marker="o", ms=5.2, mfc="white", mec=BLUE, mew=1.2, label="CMS step therapy indicator"),
                        Line2D([], [], ls="", marker="o", ms=5.8, color=BLUE, label="CMS indicator or prior authorization criteria")],
               loc="outside upper center", ncols=2, fontsize=9, handletextpad=0.3, columnspacing=2)
    for kind in ("png", "pdf"):
        fig.savefig(RESULTS / f"letter_figure.{kind}", dpi=300, bbox_inches="tight")


if __name__ == "__main__":
    main()
