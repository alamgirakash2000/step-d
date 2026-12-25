# Matching test: report

**Can the documents be joined to the plan file? Mostly yes, but measure 1 is just below the pass mark. Decision: "between". The cause is known, and the 100 matches were checked by hand.**

| Measure, on the 14 lists not used to write the rules | Result | To go on |
| --- | --- | --- |
| 1. Drug codes that match exactly one rule | 88.8% (11,804 of 13,289) | 90% |
| 2. Products that match a drug code | 89.5% (6,068 of 6,778) | none |
| 3. Correct in 100 matches checked by hand | 100.0% (100 of 100, 95% interval from 96.4%) | 95% |
| Lists that can be used | 14 (Sanford and Arizona have the same drug list) | 10 |

**Cause.** 1,047 of the 1,485 failed codes are drugs that Medicare can pay under Part B or Part D. The plan file flags them, but most documents have no real rule for them. Measure 1 is 93.3% if every printed Part B or D list counts as a rule, 86.4% if none does, and 96.3% without these drugs. Other failures: several rules (223), other dose form (105), name not found (100), other strength (10). Humana is lowest because it prints one rule for each dose form.

Shares in %. A star marks the lists used to write the rules. Documents: December 2026 (Blue Cross NC: November). Plan file: 16 September 2026. People: December 2026.

| Insurer | List | People | Codes | One rule | Without Part B or D drugs | Products matched | Marked yes | Step therapy flag |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| UnitedHealthcare | 26002 | 6,479,811 | 996 | 87.9 | 98.3 | 96.4 | 44.3 | 0.0 |
| Wellcare | 26191 | 2,738,152 | 766 | 89.9 | 99.1 | 89.0 | 57.2 | 0.0 |
| HealthSpring * | 26089 | 1,216,678 | 906 | 90.0 | 99.9 | 69.2 | 50.1 | 0.0 |
| Aetna * | 26010 | 2,673,780 | 1,123 | 90.1 | 99.8 | 89.7 | 43.5 | 0.0 |
| Blue Cross Blue Shield of Michigan * | 26449 | 187,470 | 857 | 90.8 | 99.7 | 89.9 | 49.1 | 0.0 |
| Humana | 26399 | 1,335,371 | 840 | 72.1 | 80.5 | 84.5 | no mark | 0.0 |
| Sanford Health Plan | 26213 | 13,506 | 880 | 89.1 | 98.1 | 88.5 | 41.1 | 0.0 |
| Blue Cross Blue Shield of Arizona | 26225 | 38,522 | 880 | 89.1 | 98.1 | 88.5 | 41.1 | 0.0 |
| Quartz | 26450 | 19,202 | 846 | 89.1 | 98.2 | 90.0 | 40.7 | 0.0 |
| Martin's Point | 26110 | 3,603 | 1,149 | 95.0 | 94.8 | 82.2 | 37.9 | 0.0 |
| BlueCross BlueShield of Tennessee | 26162 | 31,750 | 981 | 94.2 | 93.6 | 89.4 | 30.8 | 0.0 |
| Tufts Medicare Preferred | 26452 | 116,063 | 731 | 86.2 | 100.0 | 94.2 | 49.8 | 0.0 |
| Mass General Brigham Health Plan | 26445 | 18,376 | 1,135 | 88.6 | 99.5 | 85.8 | 37.3 | 0.0 |
| Contra Costa Health Plan | 26315 | 874 | 1,242 | 89.8 | 98.5 | 93.1 | 42.2 | 0.0 |
| Excellus BlueCross BlueShield | 26059 | 235,714 | 915 | 85.1 | 96.3 | 89.5 | 41.6 | 0.0 |
| Blue Cross NC | 26205 | 174,620 | 1,063 | 90.1 | 95.9 | 88.7 | no mark | 0.0 |
| Community First Health Plans | 26173 | 974 | 865 | 93.4 | 96.6 | 93.3 | no mark | 0.0 |

**First look at the main result.** Of the matched codes marked yes, 100.0% show no step therapy in the plan file (5,145 of 5,145, 14 lists). Cancer drugs: 1,802 of 1,802. Other drugs: 3,343 of 3,343. **Read this with care.** No code with prior authorization on these 17 lists has the flag, marked yes or not. In the whole plan file only 347 of 322,556 prior authorization rows have both flags. So the 100% comes mostly from how the file is filled in, and it cannot differ between insurers.

**What went wrong**

- September is the last plan file for 2026. Where a version is printed, the document is two or three versions newer.
- 71 of the 11,804 matches were found to be wrong in a search of risky groups. Some codes went to a rule for another form, such as cyclosporine capsules to Verkazia eye drops. Others went to the wrong one of two rules for the same drug. In 8 cases the right rule has another mark. They stay in, because the rules were frozen. This is not an error rate, there may be more.
- Claude read 20 random matches and 20 random codes with no match, and all were right.
- Some names in the Blue Cross NC and Community First files were read joined or cut. This was seen after the freeze and not fixed.
- Wellcare has 280 rules, not 279. The first trial had joined Beqalzi (no mark yet) with Besremi. The other four counts are as in the task.
- Mass General Brigham names plans on two lists with the same content. The larger one is used. 9 Aetna plans and 1 Sanford plan have a hidden enrollment number and are not counted.
- Download fixes: new title format in the Medicare catalog, new link for Community First, certificate store for Tennessee, and no project name in the request header. Tufts refused the first run (403) and sent the file on the normal second run.

**What I still have to do**

1. Decide how to count Part B or D drugs, and if the main result still makes sense, before the full study.
2. Keep a copy of `data/raw/`, which is not in git. It also holds 2026 files of Kaiser and Anthem (employer group only).
