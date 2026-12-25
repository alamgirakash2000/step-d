## The task

Each item is one insurer's prior authorization rule for one drug, named on the first line. Answer two questions from the words of the rule alone. Do not judge if the rule is good medicine. You may use what you know only to see if a name is a drug, and if it is the same drug as the one on the first line.

FIRST: must the patient use a DIFFERENT drug first?
YES when, for at least one use, the patient must have tried a different drug, failed it, not tolerated it, or be unable to take it.
YES also when the disease got worse on, or after, earlier drug treatment (for example chemotherapy or "prior systemic therapy").
YES also when some patients are excused (severe disease, a reason not to take the drug).
NO when no earlier drug is asked for. These are also NO: the earlier drug is the same drug (generic, brand, biosimilar, another form or strength); another drug is only taken at the same time; the rule speaks only about renewal, or about patients who already take this drug; only a test, diagnosis, specialist, diet, device, surgery or radiation is asked for; the rule only says that use must follow the FDA label.
NOT SURE when the text does not let you decide, for example "prior therapy" with no word that shows it is a drug.
NOT SURE also when the text only says "relapsed", "refractory" or "recurrent" and names no earlier drug or drug treatment.
Words that often mean YES: tried, trial of, failed, inadequate response, intolerance, contraindication, previously treated, progressed on.

USES: only when FIRST is YES, in all uses or only in some? When FIRST is NO or NOT SURE, answer NONE.
ALL when every use named in the rule asks for an earlier drug. If the rule has only one use, that is ALL.
SOME when at least one use, or one group of patients (for example under age 65), gets the drug without an earlier drug.

Made-up examples:
"Psoriasis: inadequate response to methotrexate or cyclosporine." YES, ALL
"Crohn disease: failed a steroid. Uveitis: diagnosis only." YES, SOME
"Metastatic colon cancer: progressed after oxaliplatin-based chemotherapy." YES, ALL
"Patient must have tried generic imatinib before Gleevec." NO (same drug)
"Used together with metformin." NO
"Symptoms not controlled while taking metformin." YES, ALL
"Diagnosis of cystic fibrosis confirmed by a genetic test. Age 2 or older." NO

## The fields

- "first": one of "YES", "NO", "NOT SURE"
- "uses": one of "ALL", "SOME", "NONE"
- "quote": four to ten words in a row, copied from the item, on which the answer rests; null where it rests on something that the item leaves out
