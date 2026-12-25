"""Step 7. The drug lists of lists_to_collect.csv that have no document, for the download by hand, largest first."""
from common import HERE, RESULTS, read_csv, write_csv

ANTHEM = ("The page shows the documents of one plan only after the plan is chosen in the browser. No public link was found for plans of single "
          "people, only the file for employer groups.")
# formulary ID: why there is no document, and the page to start from
WHY = {
    "00026036": (ANTHEM, "https://shop.anthem.com/medicare"),
    "00026018": ("The page links no 2026 criteria, only an old file of 2013 and monthly notices.",
                 "https://medicare.highmark.com/resources/medicare-toolbox/find-a-prescription-drug"),
    "00026409": ("Only the drug guide of this list was found. The criteria of the other Humana lists are saved.", "https://www.humana.com/pharmacy/medicare-drug-list"),
    "00026037": (ANTHEM, "https://shop.anthem.com/medicare"),
    "00026128": ("The page links no 2026 criteria. The only file found is a test file of 2018.", "https://networkhealth.com/look-up-medications"),
    "00026307": ("The drug list was found, but no page links its 2026 criteria.", "https://www.upmchealthplan.com/find-a-medication/default.aspx"),
    "00026420": ("The only file found (insurer_documents_extra/medica_26420.docx) is linked for another plan, Advantage Solution PartnerCare. Not used.",
                 "https://partner.medica.com/shared-content/modals/provider/pharmacy/medicare-part-d-resources-3"),
    "00026250": ("The page links one file (insurer_documents_extra/florida_blue_26250.pdf) but names no plan, and the file fits the lists 26250 and 26422 "
                 "equally well. Not used. Ask the insurer which plans it is for.",
                 "https://www.myprime.com/v/BCBSFL/MEDICARE_D/en/forms/coverage-determination/prior-authorization.html"),
    "00026263": ("The page of the insurer leads to this page, which says that no results were found.",
                 "https://www.myprime.com/v/BCBSTX/MEDICARE_D/en/forms/coverage-determination/prior-authorization.html"),
}


def main():
    have = {x["formulary_id"] for x in read_csv(RESULTS / "lists.csv")}
    missing = [x for x in read_csv(HERE / "lists_to_collect.csv") if x["formulary_id"] not in have]
    missing.sort(key=lambda x: -int(x["people"]))
    if {x["formulary_id"] for x in missing} != set(WHY):
        raise SystemExit("the reasons do not fit the missing lists")
    write_csv(RESULTS / "to_download_by_hand.csv", [
        {"formulary_id": x["formulary_id"], "people": x["people"], "parent_company": x["parent_company"], "largest_plan": x["largest_plan"],
         "contract": x["contract"], "plan_id": x["plan_id"], "reason": WHY[x["formulary_id"]][0], "page_link": WHY[x["formulary_id"]][1]} for x in missing],
        ["formulary_id", "people", "parent_company", "largest_plan", "contract", "plan_id", "reason", "page_link"])
    print(len(missing), "lists to download by hand,", sum(int(x["people"]) for x in missing), "people")


if __name__ == "__main__":
    main()
